from __future__ import annotations

import sqlite3
import logging
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List

logger = logging.getLogger("orbital_sentinel.database.dw_manager")


def _operator_country(operador: str) -> str:
    """País de origem do operador de satélite (para a sub-dimensão dim_operador)."""
    mapping = {
        "INPE": "Brasil",
        "ESA": "União Europeia",
        "NASA/USGS": "Estados Unidos",
        "NASA": "Estados Unidos",
    }
    return mapping.get((operador or "").upper(), "Internacional")

class DWManager:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(exist_ok=True)

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_schema(self) -> None:
        """Cria as tabelas do Data Warehouse seguindo a modelagem dimensional Snowflake."""
        logger.info(f"Criando esquema de banco de dados Snowflake em: {self.db_path}")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Habilita chaves estrangeiras
            cursor.execute("PRAGMA foreign_keys = ON;")
            
            # --- DIMENSÃO TEMPO ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_tempo (
                id_tempo INTEGER PRIMARY KEY AUTOINCREMENT,
                data TEXT UNIQUE,
                dia INTEGER,
                mes INTEGER,
                ano INTEGER,
                dia_semana TEXT,
                trimestre INTEGER
            );
            """)

            # --- SUB-DIMENSÃO PAIS ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_pais (
                id_pais INTEGER PRIMARY KEY AUTOINCREMENT,
                pais_nome TEXT UNIQUE,
                codigo_iso TEXT
            );
            """)

            # --- SUB-DIMENSÃO ESTADO (Snowflake: normalizando localização) ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_estado (
                id_estado INTEGER PRIMARY KEY AUTOINCREMENT,
                estado_nome TEXT UNIQUE,
                estado_sigla TEXT,
                id_pais INTEGER,
                FOREIGN KEY (id_pais) REFERENCES dim_pais (id_pais)
            );
            """)

            # --- DIMENSÃO LOCALIZAÇÃO ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_localizacao (
                id_localizacao INTEGER PRIMARY KEY AUTOINCREMENT,
                regiao_monitorada TEXT,
                bioma TEXT,
                id_estado INTEGER,
                FOREIGN KEY (id_estado) REFERENCES dim_estado (id_estado)
            );
            """)

            # --- SUB-DIMENSÃO OPERADOR ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_operador (
                id_operador INTEGER PRIMARY KEY AUTOINCREMENT,
                operador_nome TEXT UNIQUE,
                pais_operador TEXT
            );
            """)

            # --- DIMENSÃO SATÉLITE ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_satelite (
                id_satelite INTEGER PRIMARY KEY AUTOINCREMENT,
                satelite_nome TEXT UNIQUE,
                resolucao_metros REAL,
                tipo_sensor TEXT,
                id_operador INTEGER,
                FOREIGN KEY (id_operador) REFERENCES dim_operador (id_operador)
            );
            """)

            # --- SUB-DIMENSÃO CATEGORIA ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_categoria (
                id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
                categoria_nome TEXT UNIQUE,
                descricao TEXT
            );
            """)

            # --- DIMENSÃO TIPO EVENTO ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_tipo_evento (
                id_tipo_evento INTEGER PRIMARY KEY AUTOINCREMENT,
                evento_nome TEXT UNIQUE,
                nivel_alerta TEXT,
                id_categoria INTEGER,
                FOREIGN KEY (id_categoria) REFERENCES dim_categoria (id_categoria)
            );
            """)

            # --- DIMENSÃO IMAGEM FONTE ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_imagem_fonte (
                id_imagem_fonte INTEGER PRIMARY KEY AUTOINCREMENT,
                url_imagem TEXT UNIQUE,
                cobertura_nuvens_pct REAL,
                data_captura TEXT
            );
            """)

            # --- TABELA FATO: ALERTAS AMBIENTAIS ---
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS fato_alertas_ambientais (
                id_fato INTEGER PRIMARY KEY AUTOINCREMENT,
                id_tempo INTEGER,
                id_localizacao INTEGER,
                id_satelite INTEGER,
                id_tipo_evento INTEGER,
                id_imagem_fonte INTEGER,
                confianca_deteccao REAL,
                area_estimada_ha REAL,
                latitude REAL,
                longitude REAL,
                FOREIGN KEY (id_tempo) REFERENCES dim_tempo (id_tempo),
                FOREIGN KEY (id_localizacao) REFERENCES dim_localizacao (id_localizacao),
                FOREIGN KEY (id_satelite) REFERENCES dim_satelite (id_satelite),
                FOREIGN KEY (id_tipo_evento) REFERENCES dim_tipo_evento (id_tipo_evento),
                FOREIGN KEY (id_imagem_fonte) REFERENCES dim_imagem_fonte (id_imagem_fonte)
            );
            """)
            
            # --- INICIALIZAR DADOS CADASTRAIS PADRÃO ---
            self._insert_metadata(cursor)
            
            conn.commit()
            logger.info("Banco de dados dimensional Snowflake inicializado com sucesso!")

    def _insert_metadata(self, cursor: sqlite3.Cursor) -> None:
        """Insere dados de dimensão prévios (operadores, países, categorias, satélites)."""
        # 1. Paises
        cursor.execute("INSERT OR IGNORE INTO dim_pais (pais_nome, codigo_iso) VALUES ('Brasil', 'BRA')")
        cursor.execute("INSERT OR IGNORE INTO dim_pais (pais_nome, codigo_iso) VALUES ('União Europeia', 'EU')")
        cursor.execute("INSERT OR IGNORE INTO dim_pais (pais_nome, codigo_iso) VALUES ('Estados Unidos', 'USA')")

        # 2. Operadores
        cursor.execute("INSERT OR IGNORE INTO dim_operador (operador_nome, pais_operador) VALUES ('INPE', 'Brasil')")
        cursor.execute("INSERT OR IGNORE INTO dim_operador (operador_nome, pais_operador) VALUES ('ESA', 'União Europeia')")
        cursor.execute("INSERT OR IGNORE INTO dim_operador (operador_nome, pais_operador) VALUES ('NASA/USGS', 'Estados Unidos')")

        # 3. Categorias
        cursor.execute("INSERT OR IGNORE INTO dim_categoria (categoria_nome, descricao) VALUES ('Desmatamento', 'Alertas de perda de cobertura vegetal e desmatamento corte raso.')")
        cursor.execute("INSERT OR IGNORE INTO dim_categoria (categoria_nome, descricao) VALUES ('Incêndio Florestal', 'Alertas térmicos de focos de calor ativos detectados por sensores infravermelhos.')")
        cursor.execute("INSERT OR IGNORE INTO dim_categoria (categoria_nome, descricao) VALUES ('Degradação Florestal', 'Degradação e exploração seletiva da floresta detectadas pelo INPE DETER.')")
        cursor.execute("INSERT OR IGNORE INTO dim_categoria (categoria_nome, descricao) VALUES ('Mineração', 'Áreas de mineração e garimpo identificadas em alertas oficiais do DETER.')")

        # 4. Estados brasileiros
        estados = [
            ("Acre", "AC"), ("Amazonas", "AM"), ("Pará", "PA"), ("Rondônia", "RO"), ("Amapá", "AP"),
            ("Mato Grosso", "MT"), ("Mato Grosso do Sul", "MS"), ("Goiás", "GO"), ("Tocantins", "TO"),
            ("Maranhão", "MA"), ("Bahia", "BA"), ("Minas Gerais", "MG"), ("Roraima", "RR")
        ]
        cursor.execute("SELECT id_pais FROM dim_pais WHERE pais_nome = 'Brasil'")
        id_brasil = cursor.fetchone()[0]
        for est, sigla in estados:
            cursor.execute("INSERT OR IGNORE INTO dim_estado (estado_nome, estado_sigla, id_pais) VALUES (?, ?, ?)", (est, sigla, id_brasil))

        # 5. Satélites
        sat_data = [
            ("Sentinel-2A", 10.0, "Multispectral (Optical/NIR)", "ESA"),
            ("Sentinel-1B", 20.0, "SAR (Radar C-Band)", "ESA"),
            ("Landsat-9", 30.0, "OLI-2 (Optical) / TIRS-2 (Thermal)", "NASA/USGS"),
            ("Amazonia-1", 64.0, "WFI (Optical/Wide Field)", "INPE")
        ]
        for name, res, stype, op in sat_data:
            cursor.execute("SELECT id_operador FROM dim_operador WHERE operador_nome = ?", (op,))
            id_op = cursor.fetchone()[0]
            cursor.execute("INSERT OR IGNORE INTO dim_satelite (satelite_nome, resolucao_metros, tipo_sensor, id_operador) VALUES (?, ?, ?, ?)", (name, res, stype, id_op))

    def reset_facts(self) -> None:
        """Limpa a fato e as dimensões de alta cardinalidade para uma recarga idempotente.

        As dimensões cadastrais (país, estado, operador, categoria, satélites-semente)
        são preservadas; apenas o que é derivado dos alertas é zerado, evitando duplicação
        a cada nova execução do ETL sobre os dados públicos reais.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for table in ("fato_alertas_ambientais", "dim_imagem_fonte",
                          "dim_tempo", "dim_localizacao", "dim_tipo_evento"):
                cursor.execute(f"DELETE FROM {table}")
            conn.commit()
        logger.info("Fato e dimensões derivadas zeradas para recarga idempotente.")

    def _get_or_create_satellite(self, cursor: sqlite3.Cursor, alert: Dict[str, Any]) -> int:
        """Resolve o id do satélite real; cadastra-o (com sensor/operador) se for novo.

        Substitui o antigo comportamento de cair para 'Sentinel-2A' por padrão — agora o
        satélite/sensor que realmente originou o alerta DETER é preservado fielmente.
        """
        sat_name = (alert.get("satellite") or "Não Informado").strip()
        cursor.execute("SELECT id_satelite FROM dim_satelite WHERE UPPER(satelite_nome) = UPPER(?)", (sat_name,))
        row = cursor.fetchone()
        if row:
            return row[0]

        operador = alert.get("operator", "INPE")
        cursor.execute("INSERT OR IGNORE INTO dim_operador (operador_nome, pais_operador) VALUES (?, ?)",
                       (operador, _operator_country(operador)))
        cursor.execute("SELECT id_operador FROM dim_operador WHERE operador_nome = ?", (operador,))
        id_op = cursor.fetchone()[0]

        cursor.execute(
            "INSERT INTO dim_satelite (satelite_nome, resolucao_metros, tipo_sensor, id_operador) VALUES (?, ?, ?, ?)",
            (sat_name, None, alert.get("sensor_type", "Não Informado"), id_op))
        return cursor.lastrowid

    def _get_or_create_categoria(self, cursor: sqlite3.Cursor, cat_name: str) -> int:
        """Resolve (ou cadastra) a categoria analítica derivada da classe oficial do DETER."""
        cursor.execute("INSERT OR IGNORE INTO dim_categoria (categoria_nome, descricao) VALUES (?, ?)",
                       (cat_name, f"Categoria de alerta ambiental: {cat_name}."))
        cursor.execute("SELECT id_categoria FROM dim_categoria WHERE categoria_nome = ?", (cat_name,))
        return cursor.fetchone()[0]

    def run_etl(self, alerts: List[Dict[str, Any]]) -> int:
        """Executa a carga (ETL) de alertas ambientais para o Data Warehouse Snowflake."""
        inserted_count = 0
        if not alerts:
            return 0

        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for alert in alerts:
                try:
                    # --- ETL 1: Tratar Dimensão Tempo ---
                    ts_str = alert.get("timestamp", alert.get("date", ""))
                    if not ts_str:
                        continue
                    
                    # Normaliza timestamp (EONET usa Z no final, INPE usa ISO)
                    ts_str = ts_str.replace("Z", "+00:00")
                    dt = datetime.fromisoformat(ts_str)
                    date_key = dt.strftime("%Y-%m-%d")
                    
                    cursor.execute("""
                    INSERT OR IGNORE INTO dim_tempo (data, dia, mes, ano, dia_semana, trimestre)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """, (date_key, dt.day, dt.month, dt.year, dt.strftime("%A"), (dt.month - 1) // 3 + 1))
                    
                    cursor.execute("SELECT id_tempo FROM dim_tempo WHERE data = ?", (date_key,))
                    id_tempo = cursor.fetchone()[0]

                    # --- ETL 2: Tratar Dimensão Localização ---
                    estado_nome = alert.get("estado", "Não Informado")
                    estado_sigla = alert.get("estado_sigla", "")
                    biome = alert.get("biome", "Geral")
                    
                    # Garante que o estado existe na subdimensão estado
                    cursor.execute("SELECT id_estado FROM dim_estado WHERE estado_nome = ? OR estado_sigla = ?", (estado_nome, estado_sigla))
                    state_row = cursor.fetchone()
                    if state_row:
                        id_estado = state_row[0]
                    else:
                        # Se for um alerta da NASA global fora dos estados cadastrados
                        id_estado = None
                    
                    # Insere ou busca localização (usa o município real do DETER quando disponível)
                    regiao = alert.get("municipio") or ("Região Norte" if biome == "Amazônia" else "Geral")
                    cursor.execute("""
                    SELECT id_localizacao FROM dim_localizacao 
                    WHERE regiao_monitorada = ? AND bioma = ? AND (id_estado = ? OR (id_estado IS NULL AND ? IS NULL))
                    """, (regiao, biome, id_estado, id_estado))
                    loc_row = cursor.fetchone()
                    if loc_row:
                        id_localizacao = loc_row[0]
                    else:
                        cursor.execute("""
                        INSERT INTO dim_localizacao (regiao_monitorada, bioma, id_estado)
                        VALUES (?, ?, ?)
                        """, (regiao, biome, id_estado))
                        id_localizacao = cursor.lastrowid

                    # --- ETL 3: Tratar Dimensão Satélite (preserva o satélite/sensor real) ---
                    id_satelite = self._get_or_create_satellite(cursor, alert)

                    # --- ETL 4: Tratar Dimensão Tipo de Evento ---
                    # Usa a categoria já derivada da classe oficial do DETER quando disponível;
                    # senão, infere a partir da fonte/título (ex.: focos da NASA EONET).
                    cat_name = alert.get("categoria")
                    if not cat_name:
                        event_src = alert.get("source", "INPE DETER")
                        cat_name = ("Desmatamento" if "DETER" in event_src or "Desmatamento" in alert.get("title", "")
                                    else "Incêndio Florestal")
                    id_cat = self._get_or_create_categoria(cursor, cat_name)

                    alert_level = alert.get("alert_level", "HIGH")
                    evt_name = f"{cat_name} - {alert_level}"
                    
                    cursor.execute("INSERT OR IGNORE INTO dim_tipo_evento (evento_nome, nivel_alerta, id_categoria) VALUES (?, ?, ?)", (evt_name, alert_level, id_cat))
                    cursor.execute("SELECT id_tipo_evento FROM dim_tipo_evento WHERE evento_nome = ?", (evt_name,))
                    id_tipo_evento = cursor.fetchone()[0]

                    # --- ETL 5: Tratar Dimensão Imagem Fonte ---
                    url_img = alert.get("link", f"https://orbital-sentinel.net/imaging/{alert.get('id')}")
                    cloud_pct = alert.get("cloud_cover", 0.0)
                    
                    cursor.execute("""
                    INSERT OR IGNORE INTO dim_imagem_fonte (url_imagem, cobertura_nuvens_pct, data_captura)
                    VALUES (?, ?, ?)
                    """, (url_img, cloud_pct, date_key))
                    cursor.execute("SELECT id_imagem_fonte FROM dim_imagem_fonte WHERE url_imagem = ?", (url_img,))
                    id_imagem_fonte = cursor.fetchone()[0]

                    # --- ETL 6: Inserir Fato ---
                    conf = float(alert.get("confidence", alert.get("confidence_deteccao", 0.85)))
                    area = float(alert.get("area_ha", alert.get("area_estimada_ha", 0.0)))
                    lat = float(alert.get("latitude"))
                    lon = float(alert.get("longitude"))
                    
                    cursor.execute("""
                    INSERT INTO fato_alertas_ambientais 
                    (id_tempo, id_localizacao, id_satelite, id_tipo_evento, id_imagem_fonte, confianca_deteccao, area_estimada_ha, latitude, longitude)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (id_tempo, id_localizacao, id_satelite, id_tipo_evento, id_imagem_fonte, conf, area, lat, lon))
                    
                    inserted_count += 1
                except Exception as ex:
                    logger.error(f"Erro ao processar linha no ETL: {ex}")
                    continue
            
            conn.commit()
        return inserted_count
