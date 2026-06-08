from __future__ import annotations

import logging
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("orbital_sentinel.api.satellite_imagery")

# NASA GIBS / Worldview Snapshots — imagens de satélite REAIS, domínio público, SEM chave.
# Doc: https://wvs.earthdata.nasa.gov/  |  https://nasa-gibs.github.io/gibs-api-docs/
SNAPSHOT_URL = "https://wvs.earthdata.nasa.gov/api/v1/snapshot"

# Camadas reais utilizadas conforme o tipo de alerta
LAYER_TRUECOLOR = "MODIS_Terra_CorrectedReflectance_TrueColor"
# Para fogo: cor real + sobreposição de anomalias térmicas (focos de calor) reais
LAYER_FIRES = ("MODIS_Terra_CorrectedReflectance_TrueColor,"
               "MODIS_Fires_All")


class SatelliteImageryClient:
    """Obtém recortes de satélite REAIS para um ponto/data via NASA GIBS (Worldview Snapshots).

    Substitui as imagens estáticas em `data/satellite_images/`: para cada alerta, baixa a
    cena MODIS real da região (bbox ao redor do lat/lon) na data da detecção. Em caso de
    indisponibilidade de rede, recai para a imagem estática correspondente (offline).
    """

    def __init__(self, cache_dir: Path, fallback_dir: Path):
        self.cache_dir = cache_dir
        self.fallback_dir = fallback_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    def _normalize_date(self, date_str: str | None) -> str:
        """Normaliza para YYYY-MM-DD. GIBS pode não ter a cena de hoje -> usa D-2 por padrão."""
        default = (datetime.utcnow() - timedelta(days=2)).strftime("%Y-%m-%d")
        if not date_str:
            return default
        try:
            dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
            # Evita pedir uma data futura ou muito recente sem cobertura
            limit = datetime.utcnow() - timedelta(days=1)
            if dt.replace(tzinfo=None) > limit:
                return default
            return dt.strftime("%Y-%m-%d")
        except Exception:
            return default

    def _is_fire(self, event_type: str) -> bool:
        e = (event_type or "").lower()
        return "incend" in e or "fogo" in e or "queim" in e or "fire" in e

    def fetch_scene(self, lat: float, lon: float, date_str: str | None,
                    event_type: str, alert_id: str,
                    bbox_deg: float = 1.0, size: int = 1024) -> Tuple[Path, str]:
        """Baixa a cena de satélite real para o ponto/data. Retorna (caminho, fonte)."""
        date = self._normalize_date(date_str)
        layers = LAYER_FIRES if self._is_fire(event_type) else LAYER_TRUECOLOR

        # BBOX (lat_min, lon_min, lat_max, lon_max) — CRS EPSG:4326 espera lat,lon
        half = bbox_deg / 2.0
        bbox = f"{lat - half},{lon - half},{lat + half},{lon + half}"

        params = {
            "REQUEST": "GetSnapshot",
            "LAYERS": layers,
            "CRS": "EPSG:4326",
            "TIME": date,
            "BBOX": bbox,
            "WRAP": "DAY",
            "FORMAT": "image/jpeg",
            "WIDTH": size,
            "HEIGHT": size,
            "AUTOSCALE": "TRUE",
        }
        dest = self.cache_dir / f"scene_{alert_id.replace('/', '_').replace('-', '_')}.jpg"

        try:
            logger.info(f"Baixando cena NASA GIBS real para ({lat:.3f},{lon:.3f}) em {date}...")
            resp = requests.get(SNAPSHOT_URL, params=params, timeout=30)
            ctype = resp.headers.get("content-type", "")
            if resp.status_code == 200 and "image" in ctype and len(resp.content) > 5000:
                dest.write_bytes(resp.content)
                logger.info(f"Cena real salva: {dest.name} ({len(resp.content)} bytes)")
                return dest, f"NASA GIBS MODIS ({date})"
            logger.warning(f"GIBS retornou status={resp.status_code} type={ctype} "
                           f"size={len(resp.content)}; usando fallback estático.")
        except Exception as e:
            logger.error(f"Falha ao baixar cena NASA GIBS: {e}; usando fallback estático.")

        # Fallback offline: imagem estática correspondente ao tipo de evento
        fb_name = "fire_satellite_1.jpg" if self._is_fire(event_type) else "deforestation_satellite_1.jpg"
        fb_path = self.fallback_dir / fb_name
        if not fb_path.exists():
            candidates = list(self.fallback_dir.glob("*.jpg"))
            if candidates:
                fb_path = candidates[0]
        return fb_path, "Imagem de referência (offline)"
