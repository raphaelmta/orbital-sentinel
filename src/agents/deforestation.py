from __future__ import annotations

import os
import sqlite3
import pandas as pd
from pathlib import Path
from google import genai
from google.genai import types

class DeforestationAnalyst:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.sys_instruction = (
            "Você é o Analista de Desmatamento do Orbital Sentinel, um especialista em "
            "ciência de dados ambientais, sensoriamento remoto e silvicultura. Seu foco é "
            "identificar e analisar desmatamento ilegal nos biomas brasileiros (Amazônia, Cerrado, Pantanal). "
            "Você recebe dados consolidados de um Data Warehouse Snowflake. Analise as tendências, "
            "destaque os estados mais críticos e estime a severidade do desmatamento (área em hectares). "
            "Sua resposta deve ser técnica, objetiva, estruturada em Markdown e em português. "
            "Use tom de CHAT direto e conciso — NUNCA use linguagem de e-mail formal (Prezado, Atenciosamente, etc). "
            "Foque nos DADOS e INSIGHTS, não em formalidades."
        )

    def _get_deforestation_data(self) -> str:
        """Busca dados consolidados do DW sobre desmatamento."""
        if not self.db_path.exists():
            return "Nenhum dado disponível no Data Warehouse."
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Total por Bioma e Estado
                query_biome = """
                SELECT 
                    dl.bioma, 
                    de.estado_nome as estado,
                    COUNT(fa.id_fato) as total_alertas,
                    SUM(fa.area_estimada_ha) as area_total_ha,
                    AVG(fa.confianca_deteccao) * 100 as confianca_media
                FROM fato_alertas_ambientais fa
                JOIN dim_localizacao dl ON fa.id_localizacao = dl.id_localizacao
                JOIN dim_estado de ON dl.id_estado = de.id_estado
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                WHERE dc.categoria_nome = 'Desmatamento'
                GROUP BY dl.bioma, de.estado_nome
                ORDER BY area_total_ha DESC;
                """
                df_biome = pd.read_sql_query(query_biome, conn)
                
                # Histórico Mensal
                query_monthly = """
                SELECT 
                    dt.ano,
                    dt.mes,
                    SUM(fa.area_estimada_ha) as area_total_ha
                FROM fato_alertas_ambientais fa
                JOIN dim_tempo dt ON fa.id_tempo = dt.id_tempo
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                WHERE dc.categoria_nome = 'Desmatamento'
                GROUP BY dt.ano, dt.mes
                ORDER BY dt.ano DESC, dt.mes DESC
                LIMIT 6;
                """
                df_monthly = pd.read_sql_query(query_monthly, conn)
                
                # Converte para strings Markdown para a LLM ler
                markdown_biome = df_biome.to_markdown(index=False)
                markdown_monthly = df_monthly.to_markdown(index=False)
                
                return (
                    "### Dados de Desmatamento por Bioma/Estado:\n"
                    f"{markdown_biome}\n\n"
                    "### Histórico de Desmatamento Recente (Últimos Meses):\n"
                    f"{markdown_monthly}"
                )
        except Exception as e:
            return f"Erro ao acessar dados do Data Warehouse: {e}"

    def analyze(self, query: str) -> str:
        """Executa a análise com Gemini baseado nos dados do DW e na pergunta do usuário."""
        dw_data = self._get_deforestation_data()
        prompt = (
            f"Pergunta do Usuário: {query}\n\n"
            f"Dados disponíveis no Data Warehouse:\n{dw_data}\n\n"
            "Com base nos dados acima e na pergunta do usuário, redija um relatório analítico "
            "com conclusões claras e gráficos recomendados para serem expostos no dashboard."
        )
        
        try:
            client = genai.Client(
                vertexai=True,
                project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
                location=os.environ.get("GOOGLE_CLOUD_LOCATION"),
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.sys_instruction,
                    temperature=0.2
                )
            )
            return response.text if response.text else "Erro ao gerar análise do especialista."
        except Exception as e:
            return f"❌ Erro de comunicação com o modelo Gemini Vertex AI: {e}\n\n**Dados do DW:**\n{dw_data}"
