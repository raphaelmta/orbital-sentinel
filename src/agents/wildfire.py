from __future__ import annotations

import os
import sqlite3
import pandas as pd
from pathlib import Path
from google import genai
from google.genai import types

class WildfireAnalyst:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.sys_instruction = (
            "Você é o Analista de Incêndios e Focos de Calor do Orbital Sentinel. "
            "Sua especialidade é o monitoramento térmico por satélite, sensoriamento infravermelho de calor "
            "e meteorologia ambiental. Analise dados de focos de queimadas ativas obtidos por satélites "
            "(NASA EONET e INPE BDQueimadas), identifique picos sazonais (especialmente em estações secas), "
            "avalie o risco para a biodiversidade regional e recomende estratégias de brigadas contra fogo. "
            "Sua resposta deve ser técnica, objetiva, estruturada em Markdown e em português. "
            "Use tom de CHAT direto e conciso — NUNCA use linguagem de e-mail formal (Prezado, Atenciosamente, etc). "
            "Foque nos DADOS e INSIGHTS, não em formalidades."
        )

    def _get_wildfire_data(self) -> str:
        """Busca dados consolidados do DW sobre queimadas."""
        if not self.db_path.exists():
            return "Nenhum dado disponível no Data Warehouse."
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Total por Bioma e Estado
                query_biome = """
                SELECT 
                    dl.bioma, 
                    de.estado_nome as estado,
                    COUNT(fa.id_fato) as total_focos_calor,
                    AVG(fa.confianca_deteccao) * 100 as confianca_media
                FROM fato_alertas_ambientais fa
                JOIN dim_localizacao dl ON fa.id_localizacao = dl.id_localizacao
                JOIN dim_estado de ON dl.id_estado = de.id_estado
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                WHERE dc.categoria_nome = 'Incêndio Florestal'
                GROUP BY dl.bioma, de.estado_nome
                ORDER BY total_focos_calor DESC;
                """
                df_biome = pd.read_sql_query(query_biome, conn)
                
                # Focos por Satélite de Detecção
                query_satellite = """
                SELECT 
                    ds.satelite_nome as satelite,
                    COUNT(fa.id_fato) as focos_detectados,
                    AVG(dif.cobertura_nuvens_pct) as cobertura_nuvens_media_pct
                FROM fato_alertas_ambientais fa
                JOIN dim_satelite ds ON fa.id_satelite = ds.id_satelite
                JOIN dim_imagem_fonte dif ON fa.id_imagem_fonte = dif.id_imagem_fonte
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                WHERE dc.categoria_nome = 'Incêndio Florestal'
                GROUP BY ds.satelite_nome
                ORDER BY focos_detectados DESC;
                """
                df_satellite = pd.read_sql_query(query_satellite, conn)
                
                markdown_biome = df_biome.to_markdown(index=False)
                markdown_satellite = df_satellite.to_markdown(index=False)
                
                return (
                    "### Focos de Incêndio / Queimadas por Bioma/Estado:\n"
                    f"{markdown_biome}\n\n"
                    "### Eficiência de Detecção por Satélite e Cobertura de Nuvens:\n"
                    f"{markdown_satellite}"
                )
        except Exception as e:
            return f"Erro ao acessar dados do Data Warehouse: {e}"

    def analyze(self, query: str) -> str:
        """Executa a análise com Gemini baseado nos dados do DW e na pergunta do usuário."""
        dw_data = self._get_wildfire_data()
        prompt = (
            f"Pergunta do Usuário: {query}\n\n"
            f"Dados disponíveis no Data Warehouse:\n{dw_data}\n\n"
            "Com base nos dados acima e na pergunta do usuário, redija um relatório analítico "
            "com conclusões sobre focos de incêndio ativos, ameaças críticas à fauna e flora, e sugestões de contenção."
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
