from __future__ import annotations

import os
import sqlite3
import logging
import cv2
import random
from pathlib import Path
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Configura logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("orbital_sentinel.backend")

# Resolve paths
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent.parent
STATIC_DIR = PROJECT_ROOT / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "css").mkdir(exist_ok=True)
(STATIC_DIR / "js").mkdir(exist_ok=True)
OUTPUT_DIR = STATIC_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

from src.config import load_yaml_config, setup_credentials, get_project_id, get_location, DB_PATH, IMAGES_DIR
from src.api.nasa_client import NASAClient
from src.api.inpe_client import INPEClient
from src.database.dw_manager import DWManager
from src.agents.coordinator import AgentCoordinator
from src.vision.yolo_detector import YOLOEnvironmentalDetector
from src.api.satellite_imagery import SatelliteImageryClient

# Carrega configurações e credenciais
config = load_yaml_config()
setup_credentials()

db_path = DB_PATH
dw_manager = DWManager(db_path)
nasa_client = NASAClient(config)
inpe_client = INPEClient(config)
coordinator = AgentCoordinator(db_path)
detector = YOLOEnvironmentalDetector()
imagery_client = SatelliteImageryClient(
    cache_dir=DB_PATH.parent / "cache" / "scenes",
    fallback_dir=IMAGES_DIR,
)

app = FastAPI(title="Orbital Sentinel API", version="1.0.0")

# CORS para desenvolvimento local livre
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Desabilita cache do browser para JS/CSS em desenvolvimento
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class NoCacheStaticMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.endswith(('.js', '.css', '.html')):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

app.add_middleware(NoCacheStaticMiddleware)

# Modelos Pydantic
class ChatRequest(BaseModel):
    query: str

class DetectionRequest(BaseModel):
    alert_id: str
    event_type: str
    latitude: float | None = None
    longitude: float | None = None
    date: str | None = None

class NASAChatRequest(BaseModel):
    query: str
    context: str = "" 

class NewsAnalysisRequest(BaseModel):
    news_ids: List[int]



# --- ENDPOINTS DE API ---

@app.get("/api/config")
def get_config():
    return {
        "project": config.get("project", {}),
        "satellites": config.get("satellites", [])
    }

def translate_and_enrich_apod(apod_data: Dict[str, Any]) -> Dict[str, Any]:
    title = apod_data.get("title", "")
    explanation = apod_data.get("explanation", "")
    
    if not explanation or not title:
        return apod_data
        
    prompt = (
        f"Traduza e enriqueça o seguinte título e explicação de monitoramento espacial/planetário para o português brasileiro. "
        f"Torne o texto fascinante, educativo e cientificamente correto. Se a tradução contiver siglas técnicas, explique-as brevemente.\n\n"
        f"Título Original: {title}\n"
        f"Explicação Original: {explanation}\n\n"
        f"Responda estritamente no seguinte formato JSON (sem markdown adicional, apenas o JSON válido):\n"
        f"{{\n"
        f"  \"title\": \"Título traduzido e impactante\",\n"
        f"  \"explanation\": \"Explicação detalhada em português\"\n"
        f"}}"
    )
    
    try:
        from google import genai
        from google.genai import types
        import json
        
        client = genai.Client(
            vertexai=True,
            project=get_project_id(),
            location=get_location(),
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2
            )
        )
        
        if response.text:
            cleaned_text = response.text.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text.replace("```json", "", 1)
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            
            translated = json.loads(cleaned_text)
            apod_data["title"] = translated.get("title", title)
            apod_data["explanation"] = translated.get("explanation", explanation)
    except Exception as e:
        logger.error(f"Erro ao traduzir/enriquecer APOD com Gemini: {e}")
    return apod_data

@app.get("/api/apod")
def get_apod(date: str = None):
    data = nasa_client.get_apod(date)
    if data:
        data = translate_and_enrich_apod(data)
    return data

@app.get("/api/nasa/travel-destinations")
def get_travel_destinations():
    """Retorna destinos de viagem espacial baseados nas imagens APOD mais recentes da NASA."""
    import random
    
    try:
        apod_list = nasa_client.get_apod_range(days=12)
    except Exception as e:
        logger.error(f"Erro ao buscar APOD range para travel: {e}")
        apod_list = []
    
    # Pega até 6 imagens mais recentes (já filtradas, sem vídeos)
    apod_list = apod_list[-6:] if len(apod_list) > 6 else apod_list
    apod_list.reverse()  # Mais recente primeiro
    
    if not apod_list:
        return []
    
    # Enriquece cada APOD com metadados de cockpit simulados
    sensors = ["Hubble Space Telescope", "James Webb (JWST)", "Spitzer Telescope", 
               "Chandra X-Ray", "TESS", "Cassini Orbiter", "Juno Spacecraft",
               "Perseverance Rover", "Event Horizon Telescope"]
    
    destinations = []
    for i, apod in enumerate(apod_list):
        # Gera metadados de viagem simulados baseados no título
        title = apod.get("title", "Destino Espacial")
        distance_val = random.randint(100, 55000)
        
        if distance_val > 10000:
            distance_str = f"{distance_val:,} Anos-Luz".replace(",", ".")
        elif distance_val > 500:
            distance_str = f"{distance_val:,}M KM".replace(",", ".")
        else:
            distance_str = f"{distance_val} KM"
        
        speed_val = round(random.uniform(5.0, 300000.0), 1)
        speed_str = f"{speed_val:,.1f} km/s".replace(",", ".")
        
        eta_options = ["Instantâneo", "15 Minutos (Dobra)", "40 Minutos (Dobra)", 
                       "1.2 Horas (Dobra)", "3 Dias (Dobra)", "12 Dias (Dobra)", 
                       "3 Meses (Dobra Máxima)"]
        
        # URL de alta definição: preferir hdurl se disponível
        image_url = apod.get("hdurl") or apod.get("url", "")
        
        destinations.append({
            "name": title.upper(),
            "image": image_url,
            "distance": distance_str,
            "speed": speed_str,
            "sensor": apod.get("copyright", random.choice(sensors)),
            "eta": eta_options[min(i, len(eta_options) - 1)],
            "details": apod.get("explanation", "Imagem astronômica publicada pela NASA."),
            "date": apod.get("date", ""),
            "copyright": apod.get("copyright", "NASA")
        })
    
    return destinations

@app.get("/api/nasa/asteroids")
def get_asteroids(date: str):
    if not date:
        raise HTTPException(status_code=400, detail="A data é obrigatória no formato YYYY-MM-DD")
    try:
        return nasa_client.get_near_earth_objects(date)
    except Exception as e:
        logger.error(f"Erro ao buscar asteroides: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/nasa/spaceweather")
def get_spaceweather():
    try:
        return nasa_client.get_space_weather()
    except Exception as e:
        logger.error(f"Erro ao buscar clima espacial: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/nasa/tle")
def get_tle():
    try:
        return nasa_client.get_tle_data()
    except Exception as e:
        logger.error(f"Erro ao buscar dados TLE: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/nasa/earth")
def get_nasa_earth():
    try:
        return nasa_client.get_earth_events()
    except Exception as e:
        logger.error(f"Erro ao buscar eventos terrestres DONKI/EONET: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/nasa/chat")
def run_nasa_chat(request: NASAChatRequest):
    """Executa chat com agente especialista da NASA sobre dados espaciais e terrestres."""
    query = request.query
    context = request.context
    
    if not query:
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")
        
    sys_instruction = (
        "Você é o Sentinela-AI (NASA Specialist Agent), um especialista em ciências espaciais, astronomia e monitoramento orbital. "
        "Seu objetivo é ajudar o usuário com explicações detalhadas sobre imagens da NASA, climatologia espacial, "
        "asteroides próximos da Terra (NeoWs), e desastres ambientais globais monitorados pela NASA (EONET). "
        "Se o usuário perguntar sobre a imagem/visualização atual ou o que ele está vendo, use as informações fornecidas no "
        "contexto da imagem atual para explicar o objeto ou destino espacial retratado. "
        "Responda de forma clara, fascinante, cativante e rigorosamente científica. Escreva sempre em português brasileiro."
    )
    
    prompt = f"Pergunta do Usuário: {query}\n\nContexto da Visualização Atual (Imagem/Viagem Espacial): {context}"
    
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(
            vertexai=True,
            project=get_project_id(),
            location=get_location(),
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=sys_instruction,
                temperature=0.4
            )
        )
        answer = response.text if response.text else "Não consegui obter uma resposta para essa pergunta científica."
        return {"answer": answer}
    except Exception as e:
        logger.error(f"Erro no chat do especialista NASA: {e}")
        query_lower = query.lower()
        if "marte" in query_lower or "jezero" in query_lower:
            fallback = "Você está observando a Cratera Jezero em Marte, capturada pela câmera do Perseverance Rover. Esta cratera foi escolhida porque abriga evidências de um antigo lago e delta de rio, sendo um local ideal para buscar sinais de vida microbiana antiga."
        elif "saturno" in query_lower:
            fallback = "Esta bela imagem mostra os anéis de Saturno em detalhes, capturados pela sonda Cassini. Os anéis são compostos de bilhões de partículas de gelo e rocha, variando em tamanho desde pequenos grãos de poeira até montanhas de gelo."
        elif "pilares" in query_lower or "criação" in query_lower:
            fallback = "Estes são os icônicos Pilares da Criação na Nebulosa da Águia, fotografados pelo Telescópio Hubble. São colunas gigantes de gás interestelar frio e poeira onde novas estrelas estão se formando ativamente."
        elif "órion" in query_lower:
            fallback = "Esta é a Nebulosa de Órion (M42), uma enorme maternidade estelar visível a olho nu na constelação de Órion. Ela contém centenas de estrelas jovens e discos protoplanetários se desenvolvendo a partir de nuvens densas de poeira e gás."
        elif "júpiter" in query_lower or "mancha" in query_lower:
            fallback = "Esta é a Grande Mancha Vermelha de Júpiter, uma tempestade anticiclônica gigante que assola o maior planeta do Sistema Solar há mais de 300 anos, capturada pela sonda Juno. Ela é grande o suficiente para conter a Terra inteira."
        elif "buraco" in query_lower or "negro" in query_lower or "m87" in query_lower:
            fallback = "Esta é a famosa imagem do buraco negro supermassivo no centro da galáxia M87, obtida pelo Event Horizon Telescope. O anel brilhante de luz é formado por gás superaquecido orbitando a velocidades relativísticas ao redor do horizonte de eventos."
        elif "apod" in query_lower or "monitoramento" in query_lower or "captura" in query_lower:
            fallback = "O Registro de Monitoramento Planetário exibe diariamente imagens de satélite e sensoriamento ambiental do nosso planeta e do espaço profundo para fins de vigilância ecológica inteligente."
        else:
            fallback = f"Olá! Sou o especialista de monitoramento da NASA. Atualmente estamos em órbita observando dados espaciais e terrestres. O Gemini está temporariamente offline ou a cota expirou (Erro: {str(e)}), mas posso responder perguntas básicas sobre as imagens da viagem espacial e sensoriamento. Pergunte-me sobre Saturno, Marte, Júpiter, os Pilares da Criação ou o Buraco Negro M87!"
        return {"answer": fallback}

@app.get("/api/alerts")
def get_alerts():
    """Unifica incêndios da NASA EONET e alertas de desmate do INPE."""
    try:
        nasa_fires = nasa_client.get_active_wildfires()
    except Exception as e:
        logger.warning(f"Erro ao buscar focos NASA: {e}")
        nasa_fires = []
        
    try:
        inpe_alerts = inpe_client.get_latest_alerts(25)
    except Exception as e:
        logger.warning(f"Erro ao gerar alertas INPE: {e}")
        inpe_alerts = []
        
    return {
        "nasa_fires": nasa_fires,
        "inpe_alerts": inpe_alerts
    }

# --- CENTRAL DE NOTÍCIAS CLIMÁTICAS (FASE 5 ESTENDIDA) ---

CLIMATE_NEWS = [
    {
        "id": 1,
        "title": "Nível do Rio Negro atinge mínima histórica em Manaus durante a pior seca da história",
        "description": "A severidade da estiagem extrema reduziu o Rio Negro ao menor nível em 122 anos de medições em Manaus, isolando comunidades ribeirinhas e interrompendo o escoamento de insumos e transporte de cargas na região.",
        "source": "G1 Amazonas",
        "date": "2024-10-04",
        "category": "Seca & Hidrologia",
        "impact_biome": "Amazônia",
        "link": "https://g1.globo.com/am/amazonas/noticia/2024/10/04/rio-negro-em-manaus-atinge-a-menor-marca-em-122-anos.ghtml"
    },
    {
        "id": 2,
        "title": "Pantanal registra maior número de incêndios para o mês de junho na história",
        "description": "Dados de monitoramento térmico por satélite do INPE apontam o pior início de temporada de queimadas no bioma pantaneiro, impulsionado pela seca extrema antecipada e ventos fortes na bacia do rio Paraguai.",
        "source": "CNN Brasil",
        "date": "2024-06-25",
        "category": "Queimadas",
        "impact_biome": "Pantanal",
        "link": "https://www.cnnbrasil.com.br/nacional/pantanal-registra-maior-numero-de-incendios-para-o-mes-de-junho-na-historia/"
    },
    {
        "id": 3,
        "title": "Seca extrema no Cerrado atrasa o início do plantio da safra de soja no Centro-Oeste",
        "description": "A escassez prolongada de precipitações no Centro-Oeste brasileiro reduziu drasticamente a umidade do solo, forçando produtores agrícolas a adiar a semeadura das safras de grãos sob risco climático elevado.",
        "source": "Globo Rural",
        "date": "2024-09-20",
        "category": "Agricultura & Clima",
        "impact_biome": "Cerrado",
        "link": "https://globorural.globo.com/agricultura/soja/noticia/2024/09/seca-atrasa-plantio-de-soja-no-cerrado.ghtml"
    },
    {
        "id": 4,
        "title": "Desmatamento na Amazônia cai 30,6% em um ano, menor taxa em nove anos, aponta INPE",
        "description": "O monitoramento anual por satélites do projeto PRODES/INPE confirma redução acentuada no desmate na Amazônia sob novas fiscalizações ambientais, embora o bioma Cerrado apresente alertas de aumento de supressão vegetal.",
        "source": "G1 Meio Ambiente",
        "date": "2024-11-06",
        "category": "Desmatamento",
        "impact_biome": "Amazônia",
        "link": "https://g1.globo.com/meio-ambiente/noticia/2024/11/06/desmatamento-na-amazonia-cai-306percent-em-um-ano-menor-taxa-em-nove-anos-aponta-inpe.ghtml"
    },
    {
        "id": 5,
        "title": "Chuvas extremas provocam inundações históricas e calamidade no Rio Grande do Sul",
        "description": "Inundações sem precedentes afetaram mais de 400 municípios gaúchos, transbordando rios e invadindo a capital Porto Alegre, no pior desastre socioambiental e meteorológico registrado na história do estado.",
        "source": "G1 RS",
        "date": "2024-05-03",
        "category": "Eventos Extremos",
        "impact_biome": "Mata Atlântica",
        "link": "https://g1.globo.com/rs/rio-grande-do-sul/noticia/2024/05/03/chuvas-no-rs-porto-alegre-decreta-estado-de-calamidade.ghtml"
    }
]

@app.get("/api/news")
def get_news():
    """Retorna a compilação de notícias ecológicas e climáticas do dia."""
    return CLIMATE_NEWS

@app.post("/api/news/analyze")
def analyze_news(request: NewsAnalysisRequest):
    """Executa a análise de notícias com o Gemini 2.0 ou fallback em português."""
    news_ids = request.news_ids
    if not news_ids:
        raise HTTPException(status_code=400, detail="Selecione ao menos uma notícia para analisar.")
        
    selected_news = [n for n in CLIMATE_NEWS if n["id"] in news_ids]
    if not selected_news:
        raise HTTPException(status_code=404, detail="Nenhuma notícia correspondente encontrada.")
        
    sys_instruction = (
        "Você é o Agente Especialista Analista Climático da Orbital Sentinel. Seu papel é fazer análises profundas, científicas e contextualizadas sobre notícias ecológicas e climáticas no Brasil. "
        "Se o usuário selecionou uma única notícia, forneça uma análise estruturada do impacto local daquele evento. "
        "Se o usuário selecionou duas notícias, faça uma análise de correlação cruzada, mostrando como os dois fenômenos se relacionam (ex: como seca na Amazônia afeta queimadas no Pantanal ou Cerrado, ou como frentes frias se ligam a anomalias térmicas globais). "
        "Escreva de forma objetiva, técnica e informativa em português brasileiro. Use títulos em negrito para estruturar o texto."
    )
    
    # Monta prompt
    news_context = ""
    for idx, news in enumerate(selected_news):
        news_context += f"Notícia {idx+1}:\n- Título: {news['title']}\n- Categoria: {news['category']}\n- Fonte: {news['source']}\n- Bioma Afetado: {news['impact_biome']}\n- Resumo: {news['description']}\n\n"
        
    if len(selected_news) == 1:
        prompt = f"Faça uma análise ecológica, climática e de impacto socioambiental detalhada da seguinte notícia:\n\n{news_context}"
    else:
        prompt = f"Faça um cruzamento analítico avançado destas duas notícias climáticas, correlacionando seus impactos ecológicos, causas sistêmicas e consequências para os biomas brasileiros afetados:\n\n{news_context}"
        
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(
            vertexai=True,
            project=get_project_id(),
            location=get_location(),
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=sys_instruction,
                temperature=0.4
            )
        )
        answer = response.text if response.text else "Não consegui obter a análise do especialista climático no momento."
        return {"answer": answer}
    except Exception as e:
        logger.error(f"Erro na análise de notícias via Gemini: {e}")
        # Fallback local estruturado
        if len(selected_news) == 1:
            news = selected_news[0]
            fallback = (
                f"### **Análise Ecológica Local: {news['title']}**\n\n"
                f"**Impactos no Bioma ({news['impact_biome']}):**\n"
                f"O evento classificado em *{news['category']}* representa uma perturbação crítica ao ecossistema local. "
                f"A atividade descrita (*{news['description']}*) compromete o equilíbrio biológico do bioma {news['impact_biome']}, "
                f"impactando tanto a fauna endêmica quanto a flora regional.\n\n"
                f"**Consequências Socioambientais:**\n"
                f"Além da degradação ambiental, este fenômeno afeta diretamente as populações tradicionais e as atividades econômicas locais. "
                f"A redução de recursos hidrológicos ou florestais intensifica a vulnerabilidade da região.\n\n"
                f"**Conexão com Dados de Monitoramento:**\n"
                f"Este relatório correlaciona-se com as anomalias termais e de cobertura vegetal capturadas em tempo real pelos nossos satélites de monitoramento."
            )
        else:
            n1, n2 = selected_news[0], selected_news[1]
            fallback = (
                f"### **Análise Cruzada e Correlação Climática**\n\n"
                f"**Interconexão de Fenômenos:**\n"
                f"A correlação entre *\"{n1['title']}\"* ({n1['impact_biome']}) e *\"{n2['title']}\"* ({n2['impact_biome']}) evidencia o caráter sistêmico da crise climática no território nacional. "
                f"A seca e a degradação em um bioma (como a bacia Amazônica/Cerrado) alteram os regimes de chuvas (rios voadores) e intensificam secas severas ou eventos extremos em biomas adjacentes como o Pantanal e a Mata Atlântica.\n\n"
                f"**Dinâmica das Causas Sistêmicas:**\n"
                f"Os dados sugerem que a supressão de vegetação nativa acelera a perda de umidade do solo, criando um ciclo de retroalimentação positiva para anomalias térmicas extremas e inundações catastróficas nas regiões receptoras de umidade.\n\n"
                f"**Implicações de Longo Prazo:**\n"
                f"O monitoramento integrado da Orbital Sentinel é vital para predizer estes eventos encadeados e direcionar políticas proativas de mitigação nos biomas afetados."
            )
        return {"answer": fallback}

@app.post("/api/chat")
def run_chat(request: ChatRequest):
    """Executa o chat de agentes retornando os logs das decisões dos agentes e a resposta final."""
    query = request.query
    if not query:
        raise HTTPException(status_code=400, detail="A pergunta não pode estar vazia.")
    
    steps = []
    final_answer = ""
    
    try:
        # Consome o gerador do coordinator
        for step_type, message in coordinator.execute_chat(query):
            if step_type == "done":
                final_answer = message
            else:
                steps.append({
                    "type": step_type,
                    "message": message
                })
        
        return {
            "steps": steps,
            "answer": final_answer
        }
    except Exception as e:
        logger.error(f"Erro no chat do coordenador: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scene")
def get_scene(lat: float, lon: float, event_type: str = "desmatamento", date: str = None):
    """Retorna a cena de satélite REAL (NASA GIBS) do ponto/data — usada na pré-visualização."""
    img_path, _ = imagery_client.fetch_scene(
        lat=lat, lon=lon, date_str=date, event_type=event_type,
        alert_id=f"preview_{lat:.3f}_{lon:.3f}",
    )
    if not img_path or not img_path.exists():
        raise HTTPException(status_code=404, detail="Cena indisponível.")
    return FileResponse(img_path)

@app.post("/api/detect")
def run_detection(request: DetectionRequest):
    """Detecção YOLOv8 sobre uma cena de satélite REAL e DINÂMICA do alerta.

    A imagem não é mais um JPG estático: é baixada da NASA GIBS (Worldview Snapshots) para
    as coordenadas e a data reais do alerta. Sem rede, recai para imagem de referência.
    """
    alert_id = request.alert_id
    event_type = request.event_type

    # 1. Obtém a cena de satélite real para o ponto/data do alerta (NASA GIBS)
    if request.latitude is not None and request.longitude is not None:
        img_path, scene_source = imagery_client.fetch_scene(
            lat=request.latitude,
            lon=request.longitude,
            date_str=request.date,
            event_type=event_type,
            alert_id=alert_id,
        )
    else:
        # Sem coordenadas: usa imagem de referência local
        fb_name = ("fire_satellite_1.jpg"
                   if ("incendio" in event_type.lower() or "queimada" in event_type.lower())
                   else "deforestation_satellite_1.jpg")
        img_path = IMAGES_DIR / fb_name
        scene_source = "Imagem de referência (sem coordenadas)"

    if not img_path or not img_path.exists():
        all_imgs = list(IMAGES_DIR.glob("*.jpg"))
        if all_imgs:
            img_path = all_imgs[0]
        else:
            raise HTTPException(status_code=404, detail="Nenhuma cena de satélite disponível no servidor.")

    try:
        # 2. Processamento YOLO + OpenCV sobre a cena real
        processed_img, detections = detector.detect(img_path, event_type)

        # 3. Salva o resultado no diretório estático de saída
        output_filename = f"detect_{alert_id.replace('/', '_').replace('-', '_')}.jpg"
        output_path = OUTPUT_DIR / output_filename
        cv2.imwrite(str(output_path), processed_img)

        return {
            "alert_id": alert_id,
            "image_url": f"/output/{output_filename}",
            "scene_source": scene_source,
            "detections": detections,
            "count": len(detections)
        }
    except Exception as e:
        logger.error(f"Erro ao processar detecção YOLO: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def _area_by_categories(cursor, categories: tuple) -> float:
    placeholders = ",".join("?" for _ in categories)
    cursor.execute(f"""
        SELECT SUM(fa.area_estimada_ha) FROM fato_alertas_ambientais fa
        JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
        JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
        WHERE dc.categoria_nome IN ({placeholders})
    """, categories)
    return cursor.fetchone()[0] or 0.0


def _count_by_categories(cursor, categories: tuple) -> int:
    placeholders = ",".join("?" for _ in categories)
    cursor.execute(f"""
        SELECT COUNT(*) FROM fato_alertas_ambientais fa
        JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
        JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
        WHERE dc.categoria_nome IN ({placeholders})
    """, categories)
    return cursor.fetchone()[0] or 0


@app.get("/api/analytics/summary")
def get_analytics_summary():
    """KPIs executivos do Data Warehouse (todos derivados de bases públicas reais)."""
    empty = {
        "total_alerts": 0, "total_deforested_ha": 0.0, "total_degraded_ha": 0.0,
        "total_fire_spots": 0, "total_mining": 0, "num_municipios": 0, "num_estados": 0,
        "avg_area_ha": 0.0, "avg_confidence": 0.0, "top_satellite": "—",
        "periodo_inicio": "—", "periodo_fim": "—"
    }
    if not db_path.exists():
        return empty

    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM fato_alertas_ambientais")
            total = cursor.fetchone()[0]
            if total == 0:
                return empty

            deforested_ha = _area_by_categories(cursor, ("Desmatamento",))
            degraded_ha = _area_by_categories(cursor, ("Degradação Florestal", "Mineração"))
            fire_spots = _count_by_categories(cursor, ("Incêndio Florestal",))
            mining = _count_by_categories(cursor, ("Mineração",))

            # Municípios e estados distintos monitorados
            cursor.execute("SELECT COUNT(DISTINCT regiao_monitorada) FROM dim_localizacao")
            num_municipios = cursor.fetchone()[0] or 0
            cursor.execute("""
                SELECT COUNT(DISTINCT de.id_estado)
                FROM fato_alertas_ambientais fa
                JOIN dim_localizacao dl ON fa.id_localizacao = dl.id_localizacao
                JOIN dim_estado de ON dl.id_estado = de.id_estado
            """)
            num_estados = cursor.fetchone()[0] or 0

            cursor.execute("SELECT AVG(area_estimada_ha) FROM fato_alertas_ambientais")
            avg_area = cursor.fetchone()[0] or 0.0
            cursor.execute("SELECT AVG(confianca_deteccao) FROM fato_alertas_ambientais")
            avg_conf = cursor.fetchone()[0] or 0.0

            # Satélite com mais detecções
            cursor.execute("""
                SELECT ds.satelite_nome, COUNT(*) n FROM fato_alertas_ambientais fa
                JOIN dim_satelite ds ON fa.id_satelite = ds.id_satelite
                GROUP BY ds.satelite_nome ORDER BY n DESC LIMIT 1
            """)
            row = cursor.fetchone()
            top_satellite = row[0] if row else "—"

            cursor.execute("SELECT MIN(data), MAX(data) FROM dim_tempo")
            periodo = cursor.fetchone()

            return {
                "total_alerts": total,
                "total_deforested_ha": round(deforested_ha, 1),
                "total_degraded_ha": round(degraded_ha, 1),
                "total_fire_spots": fire_spots,
                "total_mining": mining,
                "num_municipios": num_municipios,
                "num_estados": num_estados,
                "avg_area_ha": round(avg_area, 2),
                "avg_confidence": round(avg_conf * 100, 1),
                "top_satellite": top_satellite,
                "periodo_inicio": periodo[0] or "—",
                "periodo_fim": periodo[1] or "—",
            }
    except Exception as e:
        logger.error(f"Erro ao consultar analytics no DW: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/categories")
def get_analytics_categories():
    """Distribuição de alertas por categoria oficial do DETER (contagem + área)."""
    if not db_path.exists():
        return []
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT dc.categoria_nome AS categoria,
                       COUNT(*) AS total,
                       ROUND(SUM(fa.area_estimada_ha), 1) AS area_ha
                FROM fato_alertas_ambientais fa
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                GROUP BY dc.categoria_nome
                ORDER BY total DESC
            """).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/satellites")
def get_analytics_satellites():
    """Detecções por satélite e operador (origem espacial do dado)."""
    if not db_path.exists():
        return []
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT ds.satelite_nome AS satelite,
                       do.operador_nome AS operador,
                       COUNT(*) AS total
                FROM fato_alertas_ambientais fa
                JOIN dim_satelite ds ON fa.id_satelite = ds.id_satelite
                JOIN dim_operador do ON ds.id_operador = do.id_operador
                GROUP BY ds.satelite_nome
                ORDER BY total DESC
            """).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/municipios")
def get_analytics_municipios(limit: int = 10):
    """Ranking de municípios por área monitorada (hotspots reais do DETER)."""
    if not db_path.exists():
        return []
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT dl.regiao_monitorada AS municipio,
                       COALESCE(de.estado_sigla, '--') AS uf,
                       COUNT(*) AS alertas,
                       ROUND(SUM(fa.area_estimada_ha), 1) AS area_ha
                FROM fato_alertas_ambientais fa
                JOIN dim_localizacao dl ON fa.id_localizacao = dl.id_localizacao
                LEFT JOIN dim_estado de ON dl.id_estado = de.id_estado
                GROUP BY dl.regiao_monitorada, de.estado_sigla
                ORDER BY area_ha DESC
                LIMIT ?
            """, (limit,)).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/trends")
def get_analytics_trends():
    """Série temporal diária: área desmatada vs. alertas/dia (ritmo da supressão vegetal)."""
    if not db_path.exists():
        return []
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT
                    dt.data AS periodo,
                    ROUND(SUM(CASE WHEN dc.categoria_nome = 'Desmatamento'
                                   THEN fa.area_estimada_ha ELSE 0 END), 1) AS area_ha,
                    COUNT(*) AS alertas
                FROM fato_alertas_ambientais fa
                JOIN dim_tempo dt ON fa.id_tempo = dt.id_tempo
                JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
                JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
                GROUP BY dt.data
                ORDER BY dt.data;
            """).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/biomes")
def get_analytics_biomes():
    """Retorna contagem de incêndios e área desmatada por bioma."""
    if not db_path.exists():
        return []
    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = """
            SELECT 
                dl.bioma,
                SUM(CASE WHEN dc.categoria_nome = 'Desmatamento' THEN fa.area_estimada_ha ELSE 0 END) as area_desmatada_ha,
                SUM(CASE WHEN dc.categoria_nome = 'Incêndio Florestal' THEN 1 ELSE 0 END) as focos_incendio
            FROM fato_alertas_ambientais fa
            JOIN dim_localizacao dl ON fa.id_localizacao = dl.id_localizacao
            JOIN dim_tipo_evento dte ON fa.id_tipo_evento = dte.id_tipo_evento
            JOIN dim_categoria dc ON dte.id_categoria = dc.id_categoria
            GROUP BY dl.bioma;
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Servir Frontend
@app.get("/")
def read_root():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/pitch")
def read_pitch():
    return FileResponse(STATIC_DIR / "pitch.html")

# Servir dados (como imagens brutas de satélite)
app.mount("/data", StaticFiles(directory=str(DB_PATH.parent)), name="data")

# Serve arquivos estáticos da pasta static/
app.mount("/", StaticFiles(directory=str(STATIC_DIR)), name="static")
