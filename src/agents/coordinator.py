from __future__ import annotations

import os
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Generator, Tuple

from google import genai
from google.genai import types

from .deforestation import DeforestationAnalyst
from .wildfire import WildfireAnalyst
from .satellite_ops import SatelliteOpsAnalyst
from src.config import get_project_id, get_location

logger = logging.getLogger("orbital_sentinel.agents.coordinator")

class AgentCoordinator:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.deforestation_analyst = DeforestationAnalyst(db_path)
        self.wildfire_analyst = WildfireAnalyst(db_path)
        self.satellite_analyst = SatelliteOpsAnalyst(db_path)
        
        self.sys_instruction = (
            "Você é o Coordenador Geral do Portal Orbital Sentinel. "
            "Seu papel é receber a pergunta do usuário, analisar os relatórios dos analistas especialistas "
            "que você acionou, e responder de forma consolidada, útil e profissional.\n\n"
            "REGRAS DE TOM E FORMATO (OBRIGATÓRIAS):\n"
            "- Responda SEMPRE em tom de CHAT PROFISSIONAL — como um colega especialista numa conversa ao vivo.\n"
            "- NUNCA use linguagem de e-mail formal: PROIBIDO 'Prezado(a)', 'Atenciosamente', 'Cordialmente', "
            "'Agradecemos', assinaturas, saudações protocolares ou despedidas formais.\n"
            "- Seja DIRETO: vá direto ao ponto, sem rodeios, sem introduções longas.\n"
            "- Use Markdown para estruturar: negrito, tópicos, tabelas e headers quando necessário.\n"
            "- Não invente dados. Use APENAS os relatórios dos especialistas que foram anexados.\n"
            "- Se houver erro técnico nos dados, informe de forma objetiva e curta — sem dramatizar.\n"
            "- Mantenha as respostas CONCISAS: foque nos dados e insights, não em formalidades.\n"
            "- Sempre em português brasileiro.\n\n"
            "EXEMPLO DE TOM CORRETO:\n"
            "'Aqui está o panorama do desmatamento no Pará este mês:\\n"
            "- **Alertas registrados:** 142\\n"
            "- **Área total:** 1.230 ha\\n"
            "O bioma mais pressionado continua sendo a Amazônia, com pico de atividade entre os dias 10 e 18.'\n\n"
            "EXEMPLO DE TOM PROIBIDO:\n"
            "'Prezado(a) Usuário(a), agradecemos sua pergunta...'"
        )

    def route_query(self, query: str) -> List[str]:
        """Pergunta ao Gemini quais analistas acionar com base no input do usuário."""
        prompt = (
            "Analise a seguinte pergunta do usuário sobre monitoramento orbital e decida quais analistas "
            "especialistas devem ser acionados para respondê-la.\n\n"
            f"Pergunta: '{query}'\n\n"
            "Os analistas disponíveis são:\n"
            "1. 'desmatamento': Especialista em desmatamento florestal, cortes e degradação de áreas verdes.\n"
            "2. 'queimadas': Especialista em focos de calor, incêndios e riscos climáticos.\n"
            "3. 'satelites': Especialista em constelações orbital, cobertura de nuvens, sensores e recobrimento.\n\n"
            "Responda APENAS com uma lista JSON das chaves de analistas que você precisa acionar. "
            "Exemplos:\n"
            "['desmatamento']\n"
            "['queimadas', 'satelites']\n"
            "Se for uma pergunta geral ou de saudação que você mesmo possa responder diretamente sem dados específicos, "
            "responda com uma lista vazia: []"
        )
        
        try:
            client = genai.Client(
                vertexai=True,
                project=get_project_id(),
                location=get_location(),
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1
                )
            )
            
            text = response.text.strip()
            # Remove blocos de código se houver (ex: ```json ... ```)
            if text.startswith("```"):
                lines = text.splitlines()
                text = "".join(lines[1:-1]) if len(lines) > 2 else text
            
            text = text.replace("`", "").strip()
            
            analysts = json.loads(text)
            if isinstance(analysts, list):
                return [a for a in analysts if a in ("desmatamento", "queimadas", "satelites")]
        except Exception as e:
            logger.error(f"Erro ao rotear pergunta pelo Gemini: {e}")
            
        # Fallback inteligente baseado em palavras-chave se o LLM falhar ou der erro de rede
        keywords = {
            "desmatamento": ["desmatamento", "desmatar", "floresta", "prodes", "deter", "árvore", "vegetal", "verde"],
            "queimadas": ["queimada", "fogo", "incêndio", "calor", "queimar", "eonet", "temperatura"],
            "satelites": ["satélite", "sensor", "órbita", "nuvem", "sentinel", "landsat", "amazonia", "radar", "camera"]
        }
        
        selected = []
        query_lower = query.lower()
        for key, words in keywords.items():
            if any(w in query_lower for w in words):
                selected.append(key)
        return selected

    def execute_chat(self, query: str) -> Generator[Tuple[str, str], None, None]:
        """Executa a orquestração Multi-Agente gerando atualizações de status em tempo real."""
        yield "routing", "Analisando pergunta para selecionar analistas especialistas..."
        
        selected_analysts = self.route_query(query)
        
        reports = {}
        if not selected_analysts:
            yield "status", "Nenhum especialista adicional é necessário. Respondendo diretamente..."
        else:
            names_pt = {
                "desmatamento": "Analista de Desmatamento",
                "queimadas": "Analista de Queimadas",
                "satelites": "Operações de Satélites"
            }
            selected_names = [names_pt[a] for a in selected_analysts]
            yield "status", f"Acionando especialistas: **{', '.join(selected_names)}**."
            
            for analyst in selected_analysts:
                if analyst == "desmatamento":
                    yield "status", "Consultando **Analista de Desmatamento** no Data Warehouse..."
                    reports["desmatamento"] = self.deforestation_analyst.analyze(query)
                elif analyst == "queimadas":
                    yield "status", "Consultando **Analista de Queimadas** no Data Warehouse..."
                    reports["queimadas"] = self.wildfire_analyst.analyze(query)
                elif analyst == "satelites":
                    yield "status", "Consultando **Engenheiro de Satélites** no Data Warehouse..."
                    reports["satelites"] = self.satellite_analyst.analyze(query)

        yield "status", "Consolidando relatórios técnicos e preparando resposta final..."
        
        # Consolida tudo e envia para o Coordenador Geral redigir a resposta final
        context_prompt = f"Pergunta do Usuário: {query}\n\n"
        if reports:
            context_prompt += "Relatórios dos Especialistas Acionados:\n\n"
            for name, rep in reports.items():
                context_prompt += f"=== RELATÓRIO DO ANALISTA DE {name.upper()} ===\n{rep}\n\n"
        else:
            context_prompt += "Nenhum relatório foi anexado. Responda diretamente ao usuário usando seus conhecimentos gerais sobre o Orbital Sentinel."
            
        try:
            client = genai.Client(
                vertexai=True,
                project=get_project_id(),
                location=get_location(),
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=context_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.sys_instruction,
                    temperature=0.3
                )
            )
            final_text = response.text if response.text else "Erro ao gerar resposta consolidada."
        except Exception as e:
            # Fallback em caso de erro na consolidação
            final_text = f"Erro ao contatar o Coordenador Geral: {e}\n\n"
            if reports:
                final_text += "Aqui estão as análises dos especialistas que consegui recuperar diretamente:\n\n"
                for name, rep in reports.items():
                    final_text += f"### {name.capitalize()}\n{rep}\n\n"
        
        yield "done", final_text
