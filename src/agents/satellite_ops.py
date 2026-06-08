from __future__ import annotations

import os
import sqlite3
import pandas as pd
from pathlib import Path
from google import genai
from google.genai import types

class SatelliteOpsAnalyst:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.sys_instruction = (
            "Você é o Engenheiro de Operações de Satélites do Orbital Sentinel. "
            "Sua especialidade é o controle orbital, calibração de sensores (óticos, termais e radar SAR) "
            "e planejamento de recobrimento geográfico. Analise o status dos satélites cadastrados, "
            "avalie a interferência de cobertura de nuvens nas imagens óticas e recomende quando utilizar "
            "satélites de Radar (como o Sentinel-1B) em vez de satélites óticos. Sugira planos de captura "
            "de imagem baseados nas coordenadas solicitadas pelo usuário. "
            "Sua resposta deve ser técnica, precisa, estruturada em Markdown e em português. "
            "Use tom de CHAT direto e conciso — NUNCA use linguagem de e-mail formal (Prezado, Atenciosamente, etc). "
            "Foque nos DADOS e INSIGHTS, não em formalidades."
        )

    def _get_satellite_status(self) -> str:
        """Busca dados de satélites no DW."""
        if not self.db_path.exists():
            return "Nenhum dado de satélites no DW."
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = """
                SELECT 
                    ds.satelite_nome as satelite,
                    ds.resolucao_metros,
                    ds.tipo_sensor,
                    do.operador_nome as operador,
                    do.pais_operador,
                    COUNT(fa.id_fato) as total_capturas,
                    AVG(dif.cobertura_nuvens_pct) as cobertura_nuvens_media_pct
                FROM dim_satelite ds
                JOIN dim_operador do ON ds.id_operador = do.id_operador
                LEFT JOIN fato_alertas_ambientais fa ON ds.id_satelite = fa.id_satelite
                LEFT JOIN dim_imagem_fonte dif ON fa.id_imagem_fonte = dif.id_imagem_fonte
                GROUP BY ds.satelite_nome
                ORDER BY total_capturas DESC;
                """
                df = pd.read_sql_query(query, conn)
                return df.to_markdown(index=False)
        except Exception as e:
            return f"Erro ao acessar dados de satélites no DW: {e}"

    def analyze(self, query: str) -> str:
        """Executa a análise com Gemini baseado nos dados do DW e na pergunta do usuário."""
        dw_data = self._get_satellite_status()
        prompt = (
            f"Pergunta do Usuário: {query}\n\n"
            f"Dados operacionais de satélites no DW:\n{dw_data}\n\n"
            "Com base nas informações acima e na pergunta do usuário, redija um plano operacional "
            "de planejamento de imagem (schedule), sugerindo satélites ideais, resoluções espaciais e "
            "estratégias para desviar de nuvens espessas."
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
