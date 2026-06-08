from __future__ import annotations

import json
import logging
import requests
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from src.config import PROJECT_ROOT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("orbital_sentinel.api.deter_client")

# Diretório de cache para os últimos pulls reais (resiliência offline / banca)
CACHE_DIR = PROJECT_ROOT / "data" / "cache"

# Sigla de UF -> Nome do estado (usado para popular dim_estado de forma fiel)
UF_TO_ESTADO = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia",
    "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
    "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul",
    "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo",
    "SE": "Sergipe", "TO": "Tocantins",
}

# Confiabilidade do sensor (proxy determinístico, NÃO aleatório). Os alertas DETER são
# validados por analistas do INPE; este índice reflete a resolução/qualidade do sensor
# que originou a detecção e substitui o antigo `random.uniform` por um valor rastreável.
SENSOR_RELIABILITY = {
    "SENTINEL-2": 0.97, "SENTINEL": 0.97,
    "LANDSAT-9": 0.95, "LANDSAT-8": 0.95, "LANDSAT": 0.95,
    "AMAZONIA-1": 0.93, "AMAZONIA": 0.93,
    "CBERS-4A": 0.92, "CBERS-4": 0.92, "CBERS": 0.92,
}

# Operador responsável por cada plataforma (para a sub-dimensão dim_operador)
SATELLITE_OPERATOR = {
    "SENTINEL": "ESA",
    "LANDSAT": "NASA/USGS",
    "AMAZONIA": "INPE",
    "CBERS": "INPE",
}

# Mapeamento da classe oficial do DETER -> categoria analítica do Data Warehouse
def _map_categoria(classname: str) -> str:
    c = (classname or "").upper()
    if "QUEIM" in c or "CICATRIZ" in c:
        return "Incêndio Florestal"
    if "MINERA" in c:
        return "Mineração"
    if "DEGRADACAO" in c or "DEGRADAÇÃO" in c or c.startswith("CS_"):
        return "Degradação Florestal"
    # DESMATAMENTO_CR, DESMATAMENTO_VEG e demais cortes
    return "Desmatamento"


def _operator_for(satellite: str) -> str:
    s = (satellite or "").upper()
    for key, op in SATELLITE_OPERATOR.items():
        if key in s:
            return op
    return "INPE"


def _reliability_for(satellite: str) -> float:
    s = (satellite or "").upper()
    for key, val in SENSOR_RELIABILITY.items():
        if key in s:
            return val
    return 0.90


def _centroid(geometry: Dict[str, Any]) -> tuple[float, float] | None:
    """Centroide simples (média dos vértices) de um Polygon/MultiPolygon GeoJSON."""
    if not geometry:
        return None
    coords = geometry.get("coordinates")
    if not coords:
        return None

    pts: List[List[float]] = []

    def _collect(node):
        # Desce na estrutura aninhada até encontrar pares [lon, lat]
        if (isinstance(node, list) and len(node) == 2
                and all(isinstance(v, (int, float)) for v in node)):
            pts.append(node)
        elif isinstance(node, list):
            for child in node:
                _collect(child)

    _collect(coords)
    if not pts:
        return None
    lon = sum(p[0] for p in pts) / len(pts)
    lat = sum(p[1] for p in pts) / len(pts)
    return lat, lon


class DETERClient:
    """Cliente para ingestão de alertas REAIS do INPE DETER via TerraBrasilis WFS.

    Fonte pública (sem chave): http://terrabrasilis.dpi.inpe.br/geoserver
    Camadas:
      - deter-amz:deter_amz       (Amazônia Legal)
      - deter-cerrado-nb:deter_cerrado (Cerrado)
    """

    def __init__(self, config: dict | None = None):
        config = config or {}
        apis = config.get("apis", {})
        self.base = apis.get("inpe_geoserver_url",
                             "https://terrabrasilis.dpi.inpe.br/geoserver")
        # (workspace, typeName, bioma)
        self.layers = [
            ("deter-amz", "deter-amz:deter_amz", "Amazônia"),
            ("deter-cerrado-nb", "deter-cerrado-nb:deter_cerrado", "Cerrado"),
        ]
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    def _wfs_request(self, workspace: str, type_name: str, count: int) -> Dict[str, Any] | None:
        url = f"{self.base}/{workspace}/ows"
        params = {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeName": type_name,
            "outputFormat": "application/json",
            "sortBy": "view_date D",  # mais recentes primeiro (espaço; requests encoda + como %2B)
            "count": count,
        }
        try:
            logger.info(f"Consultando DETER real no WFS: {type_name} (count={count})")
            resp = requests.get(url, params=params, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            logger.warning(f"WFS {type_name} retornou status {resp.status_code}")
        except Exception as e:
            logger.error(f"Falha ao consultar WFS DETER {type_name}: {e}")
        return None

    def _cache_path(self, workspace: str) -> Path:
        return CACHE_DIR / f"deter_{workspace}.json"

    def _load_features(self, workspace: str, type_name: str, count: int) -> List[Dict[str, Any]]:
        """Busca features reais; em falha de rede, reutiliza o último cache em disco."""
        data = self._wfs_request(workspace, type_name, count)
        if data and data.get("features"):
            try:
                self._cache_path(workspace).write_text(
                    json.dumps(data, ensure_ascii=False), encoding="utf-8")
            except Exception as e:
                logger.warning(f"Não foi possível gravar cache DETER {workspace}: {e}")
            return data["features"]

        # Fallback: cache do último pull real bem-sucedido
        cache = self._cache_path(workspace)
        if cache.exists():
            logger.warning(f"Usando cache DETER em disco para {workspace} (rede indisponível).")
            try:
                cached = json.loads(cache.read_text(encoding="utf-8"))
                return cached.get("features", [])
            except Exception as e:
                logger.error(f"Cache DETER corrompido para {workspace}: {e}")
        return []

    # ------------------------------------------------------------------ #
    def _feature_to_alert(self, feature: Dict[str, Any], bioma_layer: str) -> Dict[str, Any] | None:
        props = feature.get("properties", {}) or {}
        centroid = _centroid(feature.get("geometry", {}))
        if not centroid:
            return None
        lat, lon = centroid

        view_date = props.get("view_date") or props.get("publish_month")
        if not view_date:
            return None
        # Normaliza para ISO (view_date já vem como YYYY-MM-DD)
        try:
            ts = datetime.fromisoformat(view_date).isoformat()
        except Exception:
            return None

        classname = props.get("classname", "DESMATAMENTO")
        categoria = _map_categoria(classname)
        satellite = (props.get("satellite") or "AMAZONIA-1").strip()
        sensor = (props.get("sensor") or "WFI").strip()
        uf = (props.get("uf") or "").strip()
        municipio = props.get("municipality") or "Não Informado"

        # Área real do polígono no município (km²) -> hectares
        area_km2 = props.get("areamunkm") or props.get("areauckm") or 0.0
        try:
            area_ha = round(float(area_km2) * 100.0, 2)
        except (TypeError, ValueError):
            area_ha = 0.0

        if categoria == "Incêndio Florestal":
            alert_level = "HIGH" if area_ha > 50 else "MEDIUM"
        else:
            alert_level = "CRITICAL" if area_ha > 60 else ("HIGH" if area_ha > 12 else "MEDIUM")

        gid = props.get("gid", "")
        return {
            "id": f"INPE-DETER-{bioma_layer[:3].upper()}-{gid}",
            "timestamp": ts,
            "biome": bioma_layer,
            "estado": UF_TO_ESTADO.get(uf, uf or "Não Informado"),
            "estado_sigla": uf,
            "municipio": municipio,
            "latitude": round(lat, 5),
            "longitude": round(lon, 5),
            "area_ha": area_ha,
            "confidence": _reliability_for(satellite),
            "satellite": satellite,
            "sensor_type": sensor,
            "operator": _operator_for(satellite),
            "categoria": categoria,
            "classname": classname,
            "alert_level": alert_level,
            "source": "INPE DETER",
            # DETER óptico só publica em cenas com baixa cobertura de nuvens; campo não
            # fornecido pela fonte -> 0.0 (preservado para o modelo dimensional).
            "cloud_cover": 0.0,
            "link": ("https://terrabrasilis.dpi.inpe.br/app/dashboard/"
                     "alerts/legal/amazon/aggregated/"),
        }

    # ------------------------------------------------------------------ #
    def fetch_alerts(self, per_layer: int = 600) -> List[Dict[str, Any]]:
        """Retorna todos os alertas DETER reais (Amazônia + Cerrado) normalizados para o ETL."""
        alerts: List[Dict[str, Any]] = []
        for workspace, type_name, bioma in self.layers:
            features = self._load_features(workspace, type_name, per_layer)
            for feat in features:
                alert = self._feature_to_alert(feat, bioma)
                if alert:
                    alerts.append(alert)
            logger.info(f"DETER {bioma}: {len(features)} features brutas processadas.")
        logger.info(f"Total de alertas DETER reais normalizados: {len(alerts)}")
        return alerts

    def get_latest_alerts(self, count: int = 25) -> List[Dict[str, Any]]:
        """Alertas DETER reais mais recentes para o mapa ao vivo (ordenados por data)."""
        # Busca um lote menor por camada e devolve os N mais recentes no total
        per_layer = max(count, 30)
        alerts = []
        for workspace, type_name, bioma in self.layers:
            features = self._load_features(workspace, type_name, per_layer)
            for feat in features:
                alert = self._feature_to_alert(feat, bioma)
                if alert:
                    alerts.append(alert)
        alerts.sort(key=lambda x: x["timestamp"], reverse=True)
        return alerts[:count]
