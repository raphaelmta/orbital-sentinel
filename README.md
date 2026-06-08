# 🌍 Orbital Sentinel

**Plataforma Multi-Agente de Monitoramento Ambiental por Satélite com Inteligência Artificial**

> Projeto desenvolvido pelo **Grupo RHEAL** para a **Global Solution 2025 — FIAP**
> Tema: *Preservação Ecológica Terrestre com Sensoriamento Remoto e IA Generativa*

---

## Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura do Sistema](#arquitetura-do-sistema)
3. [Stack Tecnológica](#stack-tecnológica)
4. [Estrutura de Diretórios](#estrutura-de-diretórios)
5. [Fontes de Dados (Todas Públicas e Reais)](#fontes-de-dados-todas-públicas-e-reais)
6. [Pipeline de Dados (ETL)](#pipeline-de-dados-etl)
7. [Data Warehouse — Modelo Dimensional Snowflake](#data-warehouse--modelo-dimensional-snowflake)
8. [Pipeline de Visão Computacional (YOLOv8 + OpenCV)](#pipeline-de-visão-computacional-yolov8--opencv)
9. [Sistema Multi-Agente (Gemini + Vertex AI)](#sistema-multi-agente-gemini--vertex-ai)
10. [Backend — API FastAPI](#backend--api-fastapi)
11. [Frontend — Dashboard Interativo](#frontend--dashboard-interativo)
12. [Fluxo de Execução Completo](#fluxo-de-execução-completo)
13. [Instalação e Execução](#instalação-e-execução)
14. [Variáveis de Ambiente](#variáveis-de-ambiente)
15. [Equipe](#equipe)

---

## Visão Geral

O **Orbital Sentinel** é uma plataforma web completa que integra:

- **Dados reais de satélite** (NASA, INPE, ESA) para monitoramento de desmatamento, queimadas e eventos climáticos;
- **Data Warehouse dimensional** (SQLite, modelo Snowflake) alimentado por ETL de APIs públicas;
- **Visão computacional** (YOLOv8 + processamento digital de imagens) para detecção de intrusos e anomalias em imagens de satélite;
- **Sistema Multi-Agente com IA generativa** (Gemini 2.5 Flash via Vertex AI) com orquestração de 3 agentes especialistas;
- **Dashboard interativo** com mapa geoespacial, gráficos analíticos, chat IA, explorador NASA e analisador de notícias.

---

## Arquitetura do Sistema

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (SPA HTML/CSS/JS)                         │
│                                                                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │   Mapa   │ │   DW &   │ │  Agentes │ │  NASA    │ │  Notícias│           │
│  │ Leaflet  │ │ Analytics│ │   Chat   │ │ Explorer │ │   Feed   │           │
│  │(alertas) │ │(Chart.js)│ │(Gemini)  │ │(APOD/TLE)│ │ (RSS+IA) │           │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │
│       │            │            │            │            │                 │
│       └────────────┴────────────┴────────────┴────────────┘                 │
│                              ▼ Fetch API (REST)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                        BACKEND (FastAPI + Uvicorn)                          │
│                                                                             │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐           │
│  │  API Endpoints   │  │  Multi-Agent     │  │  Vision Pipeline │           │
│  │  (22 rotas REST) │  │  Orchestrator    │  │  (YOLOv8+OpenCV) │           │
│  └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘           │
│           │                     │                     │                     │
│  ┌────────▼─────────┐  ┌───────▼──────────┐  ┌───────▼──────────┐           │
│  │  API Clients     │  │  Gemini 2.5 Flash│  │  YOLOv8m.pt      │           │
│  │ NASA│INPE│DETER  │  │  (Vertex AI)     │  │  (52MB, COCO)    │           │
│  └────────┬─────────┘  └──────────────────┘  └──────────────────┘           │
│           │                                                                 │
│  ┌────────▼─────────────────────────────────────────────┐                   │
│  │              SQLite Data Warehouse                   │                   │
│  │         (Modelo Snowflake - 10 tabelas)              │                   │
│  └──────────────────────────────────────────────────────┘                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                     FONTES DE DADOS EXTERNAS (APIs Públicas)                │
│                                                                             │
│  NASA EONET │ NASA APOD │ NASA DONKI │ NASA NeoWs │ NASA GIBS │ INPE DETER  │
│  (Queimadas)│ (Imagens) │ (Clima Esp)│(Asteroides)│ (Satélite)│ (Desmata.)  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Stack Tecnológica

### Backend

| Tecnologia              | Versão  | Uso                                                 |
| ----------------------- | -------- | --------------------------------------------------- |
| **Python**        | 3.14+    | Linguagem principal do backend                      |
| **FastAPI**       | ≥ 0.100 | Framework web assíncrono (22 endpoints REST)       |
| **Uvicorn**       | ≥ 0.22  | Servidor ASGI de produção                         |
| **SQLite**        | 3.x      | Banco de dados do Data Warehouse (modelo Snowflake) |
| **Pandas**        | ≥ 2.0   | Manipulação de dados no ETL e nos agentes         |
| **Requests**      | ≥ 2.31  | Requisições HTTP para APIs externas               |
| **PyYAML**        | ≥ 6.0   | Leitura de configurações (`config.yaml`)        |
| **python-dotenv** | ≥ 1.0   | Carregamento de variáveis de ambiente (`.env`)   |

### IA / Machine Learning

| Tecnologia                   | Versão  | Uso                                                             |
| ---------------------------- | -------- | --------------------------------------------------------------- |
| **Google GenAI SDK**   | ≥ 0.1.1 | Cliente para Gemini 2.5 Flash via Vertex AI                     |
| **Gemini 2.5 Flash**   | —       | Modelo LLM para chat, orquestração de agentes e análise      |
| **Ultralytics YOLOv8** | ≥ 8.1   | Detecção de objetos em imagens de satélite                   |
| **OpenCV (cv2)**       | —       | Processamento digital de imagens (mascaramento HSV, morfologia) |
| **NumPy**              | ≥ 1.24  | Operações matriciais para processamento de imagem             |

### Frontend

| Tecnologia                      | Uso                                                          |
| ------------------------------- | ------------------------------------------------------------ |
| **HTML5 Semântico**      | Estrutura da SPA (Single Page Application)                   |
| **CSS3 / Variáveis CSS** | Design system dark theme com glassmorphism e neon            |
| **JavaScript ES6+**       | Lógica do dashboard (módulos separados por funcionalidade) |
| **Leaflet.js**            | Mapa geoespacial interativo com tiles OpenStreetMap          |
| **Chart.js**              | Gráficos analíticos (barras, linhas, donut, radar)         |
| **Font Awesome**          | Ícones vetoriais                                            |
| **Google Fonts (Outfit)** | Tipografia premium                                           |

### Infraestrutura

| Componente                      | Detalhes                                               |
| ------------------------------- | ------------------------------------------------------ |
| **Google Cloud Platform** | Vertex AI para execução do Gemini 2.5 Flash          |
| **Service Account**       | Autenticação GCP via `config/service_account.json` |
| **Ambiente Virtual**      | `venv` Python gerenciado pelo `run_setup.py`       |

---

## Estrutura de Diretórios

```
orbital-sentinel/
│
├── main.py                         # Entrypoint: inicia Uvicorn → FastAPI
├── run_setup.py                    # Setup automático: venv + deps + ETL
├── generate_data.py                # Pipeline ETL: DETER + EONET → SQLite DW
├── requirements.txt                # Dependências Python
├── .env                            # Variáveis de ambiente (API keys, paths)
├── README.md                       # Este documento
├── ROTEIRO_VIDEO.md                # Roteiro do pitch de vídeo (FIAP)
│
├── config/
│   ├── config.yaml                 # URLs de APIs, satélites cadastrados, biomas
│   └── service_account.json        # Credenciais GCP (Vertex AI)
│
├── data/
│   ├── dw_orbital_sentinel.db      # SQLite: Data Warehouse Snowflake (10 tabelas)
│   ├── satellite_images/           # Imagens de satélite para demonstração
│   └── cache/                      # Cache JSON do DETER (resiliência offline)
│       ├── deter_deter-amz.json    # Último pull real — Amazônia
│       ├── deter_deter-cerrado-nb.json  # Último pull real — Cerrado
│       └── scenes/                 # Cache de cenas NASA GIBS
│
├── models/
│   └── yolov8m.pt                  # Modelo YOLOv8 Medium (52MB, COCO-pretrained)
│
├── src/
│   ├── __init__.py
│   ├── config.py                   # Carrega .env, config.yaml, credenciais GCP
│   │
│   ├── api/                        # Clientes para APIs externas
│   │   ├── __init__.py
│   │   ├── nasa_client.py          # NASA: APOD, EONET, DONKI, NeoWs, TLE, GIBS
│   │   ├── deter_client.py         # INPE: DETER Amazônia + Cerrado (WFS)
│   │   ├── inpe_client.py          # INPE: alertas recentes para o mapa
│   │   └── satellite_imagery.py    # NASA GIBS: download de cenas por coordenada
│   │
│   ├── agents/                     # Sistema Multi-Agente (Vertex AI)
│   │   ├── __init__.py
│   │   ├── coordinator.py          # Coordenador Geral (orquestrador)
│   │   ├── deforestation.py        # Agente: Analista de Desmatamento
│   │   ├── wildfire.py             # Agente: Analista de Queimadas
│   │   └── satellite_ops.py        # Agente: Engenheiro de Satélites
│   │
│   ├── backend/
│   │   └── main.py                 # FastAPI: 22 endpoints REST + middleware
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   └── dw_manager.py           # DW Manager: schema, ETL, queries analíticas
│   │
│   └── vision/
│       ├── __init__.py
│       └── yolo_detector.py        # YOLOv8 + OpenCV: detecção ambiental
│
└── static/                         # Frontend (SPA)
    ├── index.html                  # Dashboard principal (1193 linhas)
    ├── pitch.html                  # Apresentação interativa do pitch
    │
    ├── css/
    │   ├── styles.css              # Design system completo (71KB)
    │   ├── login.css               # Tela de login
    │   └── leaflet.css             # Estilos do mapa Leaflet
    │
    ├── js/
    │   ├── app.js                  # Inicialização, navegação, sidebar
    │   ├── auth.js                 # Sistema de autenticação (login/logout)
    │   ├── map.js                  # Mapa Leaflet: alertas, incêndios, camadas
    │   ├── charts.js               # Gráficos analíticos (Chart.js)
    │   ├── chat.js                 # Chat com agentes IA
    │   ├── nasa.js                 # Explorador NASA (APOD, TLE, cockpit, chat)
    │   ├── news.js                 # Feed de notícias + análise IA
    │   ├── vision.js               # Visão computacional (upload + detecção)
    │   ├── chart.js                # Biblioteca Chart.js (vendor, 208KB)
    │   ├── leaflet.js              # Biblioteca Leaflet.js (vendor, 147KB)
    │   └── pitch-player.js         # Player de apresentação do pitch
    │
    └── output/                     # Imagens geradas (detecções YOLO, screenshots)
        ├── placeholder.jpg         # Imagem padrão do mapa
        ├── logo_orbital_sentinel.png
        ├── detect_*.jpg            # Resultados de detecção YOLO
        └── tela_*.png              # Screenshots das telas (para documentação)
```

---

## Fontes de Dados (Todas Públicas e Reais)

### INPE — Instituto Nacional de Pesquisas Espaciais

| Fonte                     | URL                                     | Protocolo | Dados                                      |
| ------------------------- | --------------------------------------- | --------- | ------------------------------------------ |
| **DETER Amazônia** | `terrabrasilis.dpi.inpe.br/geoserver` | WFS 2.0   | Alertas de desmatamento na Amazônia Legal |
| **DETER Cerrado**   | `terrabrasilis.dpi.inpe.br/geoserver` | WFS 2.0   | Alertas de desmatamento no Cerrado         |

- **Camada WFS Amazônia**: `deter-amz:deter_amz`
- **Camada WFS Cerrado**: `deter-cerrado-nb:deter_cerrado`
- **Sem autenticação**: APIs públicas, sem necessidade de chave
- **Campos extraídos**: `view_date`, `classname`, `satellite`, `sensor`, `uf`, `municipality`, `areamunkm` (área em km²), geometria (polígonos GeoJSON)
- **Classes DETER mapeadas**: `DESMATAMENTO_CR` → Desmatamento, `CS_DEGRAD` → Degradação, `CICATRIZ_QUEIMADA` → Incêndio, `MINERACAO` → Mineração

### NASA — National Aeronautics and Space Administration

| Fonte                    | URL                                        | Dados                                                       | Chave        |
| ------------------------ | ------------------------------------------ | ----------------------------------------------------------- | ------------ |
| **EONET v3**       | `eonet.gsfc.nasa.gov/api/v3/events`      | Eventos naturais globais (queimadas, vulcões, tempestades) | Não         |
| **APOD**           | `api.nasa.gov/planetary/apod`            | Imagem Astronômica do Dia + explicação científica       | `DEMO_KEY` |
| **DONKI GST**      | `api.nasa.gov/DONKI/GST`                 | Tempestades geomagnéticas (clima espacial)                 | `DEMO_KEY` |
| **NeoWs**          | `api.nasa.gov/neo/rest/v1/feed`          | Asteroides próximos à Terra (Near Earth Objects)          | `DEMO_KEY` |
| **GIBS Snapshots** | `wvs.earthdata.nasa.gov/api/v1/snapshot` | Recortes de imagem de satélite por coordenada/data         | Não         |
| **CelesTrak TLE**  | `celestrak.org/NORAD/elements/gp.php`    | Two-Line Elements de satélites de observação             | Não         |

### Fallback e Resiliência

Todas as fontes externas possuem mecanismos de fallback:

- **DETER**: Cache em disco (`data/cache/deter_*.json`) do último pull bem-sucedido
- **NASA APOD**: Scraper HTML do site `apod.nasa.gov` quando a API retorna `429 (Rate Limit)`
- **NASA EONET**: Geração de focos baseados em dados históricos INPE/NASA quando retorna `503`
- **NASA NeoWs**: Dados simulados de asteroides quando a API está indisponível

---

## Pipeline de Dados (ETL)

### Fluxo Completo do ETL

```
                        ┌──────────────────┐
                        │  generate_data.py│  (Entrypoint do ETL)
                        └────────┬─────────┘
                                 │
                 ┌───────────────┼───────────────┐
                 ▼                               ▼
    ┌────────────────────┐          ┌────────────────────┐
    │   DETERClient      │          │   NASAClient       │
    │  .fetch_alerts()   │          │  .get_active_      │
    │  (per_layer=600)   │          │   wildfires()      │
    └────────┬───────────┘          └────────┬───────────┘
             │                               │
             ▼                               ▼
    ┌────────────────────┐          ┌────────────────────┐
    │  WFS Request       │          │ EONET v3 Request   │
    │  TerraBrasilis     │          │ Category: wildfires│
    │  (Amazônia+Cerrado)│          │ BBox: Brasil       │
    └────────┬───────────┘          └─────────┬──────────┘
             │                                │
             │    ┌──────────────────────┐    │
             └──▶│  _feature_to_alert() │◀──┘
                  │  (normalização)      │
                  └────────┬─────────────┘
                           │
                           ▼
                  ┌──────────────────────┐
                  │  DWManager.run_etl() │
                  │  (Transform & Load)  │
                  └────────┬─────────────┘
                           │
           ┌───────────────┼───────────────────────────────┐
           ▼               ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ dim_tempo   │ │dim_localizac│ │dim_satelite │ │dim_tipo_    │
    │ (data,dia,  │ │(bioma,UF,   │ │(nome,sensor,│ │evento       │
    │  mes,ano,   │ │ municipio)  │ │ operador,   │ │(categoria,  │
    │  trimestre) │ │             │ │ resolução)  │ │ nível)      │
    └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
           │               │               │               │
           └───────────────┴───────────────┴───────────────┘
                                   │
                                   ▼
                     ┌───────────────────────────┐
                     │ fato_alertas_ambientais   │
                     │ (id_tempo, id_localizacao,│
                     │  id_satelite, id_tipo_    │
                     │  evento, id_imagem_fonte, │
                     │  confianca, area_ha,      │
                     │  latitude, longitude)     │
                     └───────────────────────────┘
```

### Etapas do ETL (`DWManager.run_etl()`)

Para cada alerta extraído das fontes:

1. **ETL 1 — dim_tempo**: Extrai `data`, `dia`, `mês`, `ano`, `dia_semana`, `trimestre` do timestamp ISO-8601
2. **ETL 2 — dim_localizacao**: Resolve `bioma`, `estado` (via subdimensão `dim_estado`) e `município` (nome real do DETER)
3. **ETL 3 — dim_satelite**: Resolve (ou cadastra dinamicamente) o satélite real que originou a detecção, com `sensor_type` e `operador`
4. **ETL 4 — dim_tipo_evento**: Mapeia a `classname` oficial do DETER para categorias analíticas (`Desmatamento`, `Incêndio Florestal`, `Degradação Florestal`, `Mineração`) com nível de alerta
5. **ETL 5 — dim_imagem_fonte**: Registra URL da fonte, cobertura de nuvens e data de captura
6. **ETL 6 — fato_alertas_ambientais**: Insere o registro com todas as chaves estrangeiras, confiança de detecção e coordenadas

### Confiabilidade do Sensor

O campo `confidence` é determinístico baseado no sensor (não aleatório):

| Sensor     | Confiabilidade | Justificativa                      |
| ---------- | -------------- | ---------------------------------- |
| Sentinel-2 | 97%            | Resolução 10m, multiespectral    |
| Landsat-9  | 95%            | Resolução 30m, OLI-2/TIRS-2      |
| Amazonia-1 | 93%            | Resolução 64m, WFI               |
| CBERS-4A   | 92%            | Resolução variável, câmera MUX |

---

## Data Warehouse — Modelo Dimensional Snowflake

### Diagrama do Schema

```
                        ┌─────────────────┐
                        │    dim_pais      │ (sub-dim)
                        │ pais_nome        │
                        │ codigo_iso       │
                        └────────▲────────┘
                                 │ FK
                        ┌────────┴────────┐
                        │   dim_estado     │ (sub-dim)
                        │ estado_nome      │
                        │ estado_sigla     │
                        └────────▲────────┘
                                 │ FK
┌───────────────┐       ┌────────┴────────┐        ┌──────────────────┐
│  dim_tempo    │       │ dim_localizacao  │        │  dim_operador    │ (sub-dim)
│ data          │       │ regiao_monitorada│        │ operador_nome    │
│ dia,mes,ano   │       │ bioma            │        │ pais_operador    │
│ dia_semana    │       └────────▲────────┘        └────────▲────────┘
│ trimestre     │                │ FK                        │ FK
└───────▲───────┘       ┌────────┴───────────────────────────┴───────────┐
        │ FK            │                                                │
        │       ┌───────┴───────────────────────────┐          ┌────────┴────────┐
        └───────┤    fato_alertas_ambientais         ├──────────┤  dim_satelite   │
                │ confianca_deteccao                  │          │ satelite_nome   │
                │ area_estimada_ha                    │          │ resolucao_metros│
                │ latitude, longitude                 │          │ tipo_sensor     │
                └───────┬───────────────────┬────────┘          └────────────────┘
                        │ FK                │ FK
               ┌────────┴────────┐  ┌──────┴──────────┐
               │dim_tipo_evento  │  │dim_imagem_fonte  │
               │ evento_nome     │  │ url_imagem       │
               │ nivel_alerta    │  │ cobertura_nuvens  │
               └────────▲───────┘  │ data_captura      │
                        │ FK       └──────────────────┘
               ┌────────┴────────┐
               │  dim_categoria   │ (sub-dim)
               │ categoria_nome   │
               │ descricao        │
               └─────────────────┘
```

### Tabelas (10 total)

| Tabela                      | Tipo          | Registros típicos | Descrição                                        |
| --------------------------- | ------------- | ------------------ | -------------------------------------------------- |
| `fato_alertas_ambientais` | Fato          | ~1200              | Registros de alertas ambientais com métricas      |
| `dim_tempo`               | Dimensão     | ~365               | Datas com granularidade dia/mês/ano/trimestre     |
| `dim_localizacao`         | Dimensão     | ~200               | Bioma + município + estado (FK)                   |
| `dim_estado`              | Sub-dimensão | 13                 | Estados brasileiros monitorados                    |
| `dim_pais`                | Sub-dimensão | 3                  | Brasil, EUA, União Europeia                       |
| `dim_satelite`            | Dimensão     | 6+                 | Satélites com sensor, resolução, operador (FK)  |
| `dim_operador`            | Sub-dimensão | 3                  | INPE, ESA, NASA/USGS                               |
| `dim_tipo_evento`         | Dimensão     | ~12                | Tipo de evento + nível de alerta + categoria (FK) |
| `dim_categoria`           | Sub-dimensão | 4                  | Desmatamento, Incêndio, Degradação, Mineração |
| `dim_imagem_fonte`        | Dimensão     | ~1200              | URL da fonte + cobertura de nuvens                 |

---

## Pipeline de Visão Computacional (YOLOv8 + OpenCV)

### Modelo

- **Modelo**: YOLOv8m (Medium) — `yolov8m.pt` (52MB)
- **Dataset de treino**: COCO (Common Objects in Context) — modelo pré-treinado
- **Inferência**: CPU (`device="cpu"`) com resolução de entrada 640×640
- **Confiança mínima**: 0.25

> **Nota sobre treinamento**: O modelo YOLOv8m utilizado é **pré-treinado no dataset COCO** (80 classes) fornecido pela Ultralytics. Não há fine-tuning customizado neste projeto — o modelo é usado out-of-the-box para detectar classes relevantes ao contexto ambiental.

### Fluxo de Detecção Completo

```
┌─────────────┐     ┌─────────────────┐     ┌──────────────────────┐
│ Imagem de   │────▶│  YOLOv8 Predict │────▶│ Detecções COCO       │
│ Satélite    │     │  (classes: 0,2, │     │ (person, car, truck, │
│ (NASA GIBS) │     │   7, 8)         │     │  boat)               │
└─────────────┘     └─────────────────┘     └──────────┬───────────┘
                                                       │
                                                       ▼
                                          ┌──────────────────────────┐
                                          │  Mapeamento Contextual   │
                                          │ person → "Invasor"       │
                                          │ car    → "Veículo Susp." │
                                          │ truck  → "Caminhão Madeir│
                                          │ boat   → "Balsa Garimpo" │
                                          └──────────┬───────────────┘
                                                     │
      ┌──────────────────────────────────────────────┼────────────────────┐
      ▼                                              ▼                    │
┌─────────────────────┐                ┌──────────────────────┐           │
│ Se "Incêndio":      │                │ Se "Desmatamento":   │           │
│ HSV Masking         │                │ HSV Masking          │           │
│ H:[0-22] S:[120-255]│                │ H:[8-32] S:[40-190]  │           │
│ V:[150-255]         │                │ V:[90-245]           │           │
│ (chamas vermelhas)  │                │ (solo exposto bege)  │           │
│ → Morphology Close  │                │ → Morphology Open    │           │
│ → Contour Detection │                │ → Contour Detection  │           │
│ → Top 5 regiões     │                │ → Top 6 regiões      │           │
└─────────┬───────────┘                └──────────┬───────────┘           │
          │                                       │                       │
          └───────────────────┬───────────────────┘                       │
                              ▼                                           │
                ┌──────────────────────────┐                              │
                │  Overlay Rendering       │◀─────────────────────────────┘
                │ • Bounding boxes coloridos│
                │ • Labels com confiança %  │
                │ • Halo semi-transparente  │
                │ • cv2.addWeighted (20%)   │
                └──────────────────────────┘
                              │
                              ▼
                ┌──────────────────────────┐
                │  output/detect_*.jpg     │
                │  + JSON de detecções     │
                └──────────────────────────┘
```

### Classes de Detecção

| Classe COCO    | Rótulo Contextual   | Tipo          | Cor do Box  | Significado                   |
| -------------- | -------------------- | ------------- | ----------- | ----------------------------- |
| `person` (0) | Invasor              | intrusion     | 🟠 Laranja  | Indivíduo em área restrita  |
| `car` (2)    | Veículo Suspeito    | intrusion     | 🟠 Laranja  | Veículo em ramal clandestino |
| `truck` (7)  | Caminhão de Madeira | intrusion     | 🟠 Laranja  | Transporte de toras ilegais   |
| `boat` (8)   | Balsa de Garimpo     | intrusion     | 🟠 Laranja  | Garimpo ilegal fluvial        |
| — (HSV)       | Foco de Incêndio    | wildfire      | 🔴 Vermelho | Região com calor extremo     |
| — (HSV)       | Solo Exposto         | deforestation | 🟡 Amarelo  | Corte raso / clareira         |

---

## Sistema Multi-Agente (Gemini + Vertex AI)

### Arquitetura da Orquestração

```
┌──────────────────────────────────────────────────────────────┐
│                      USUÁRIO                                  │
│              "Como está o desmatamento no Pará?"              │
└───────────────────────┬──────────────────────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────────────────────┐
│              COORDENADOR GERAL (coordinator.py)               │
│                                                               │
│  1. route_query() → Gemini 2.5 Flash (temperature=0.1)       │
│     Prompt: "Quais analistas acionar para esta pergunta?"     │
│     Resposta: ["desmatamento", "satelites"]                   │
│                                                               │
│  2. Fallback por palavras-chave se LLM falhar                │
│     "desmatamento","floresta","deter" → desmatamento          │
│     "queimada","fogo","incêndio" → queimadas                  │
│     "satélite","sensor","órbita" → satelites                  │
└───────────┬───────────────────────────────┬───────────────────┘
            │                               │
            ▼                               ▼
┌───────────────────────┐      ┌───────────────────────┐
│ DeforestationAnalyst  │      │  SatelliteOpsAnalyst   │
│                       │      │                        │
│ 1. SQL no DW:         │      │ 1. SQL no DW:          │
│    SELECT bioma,      │      │    SELECT satelite,    │
│    estado, area_ha    │      │    resolução, sensor,  │
│    por categoria      │      │    total_capturas      │
│    'Desmatamento'     │      │                        │
│                       │      │ 2. Gemini 2.5 Flash    │
│ 2. Gemini 2.5 Flash   │      │    (temperature=0.2)   │
│    (temperature=0.2)  │      │    → Plano operacional │
│    → Relatório técnico│      │                        │
└───────────┬───────────┘      └───────────┬───────────┘
            │                               │
            └───────────────┬───────────────┘
                            ▼
┌───────────────────────────────────────────────────────────────┐
│              COORDENADOR GERAL (consolidação)                 │
│                                                               │
│  3. Prompt final com relatórios dos especialistas             │
│     + system_instruction (tom chat, sem email, direto)        │
│     → Gemini 2.5 Flash (temperature=0.3)                     │
│     → Resposta consolidada ao usuário                         │
└───────────────────────────────────────────────────────────────┘
```

### Agentes Especialistas

| Agente                             | Arquivo              | Papel                                                     | Dados do DW                                            |
| ---------------------------------- | -------------------- | --------------------------------------------------------- | ------------------------------------------------------ |
| **Coordenador Geral**        | `coordinator.py`   | Orquestra, roteia perguntas, consolida respostas          | Não acessa DW diretamente                             |
| **Analista de Desmatamento** | `deforestation.py` | Análise de alertas DETER, tendências, estados críticos | `fato_alertas WHERE categoria='Desmatamento'`        |
| **Analista de Queimadas**    | `wildfire.py`      | Focos de calor, sazonalidade, eficiência de detecção   | `fato_alertas WHERE categoria='Incêndio Florestal'` |
| **Engenheiro de Satélites** | `satellite_ops.py` | Status da constelação, planejamento de captura, nuvens  | `dim_satelite JOIN dim_operador`                     |

### Configuração do LLM

- **Modelo**: `gemini-2.5-flash`
- **Provedor**: Google Vertex AI (região `us-central1`)
- **Autenticação**: Service Account JSON (`config/service_account.json`)
- **Temperaturas**: 0.1 (routing), 0.2 (especialistas), 0.3 (consolidação)
- **System instructions**: Tom de chat profissional, proibido linguagem de email formal

---

## Backend — API FastAPI

### Endpoints REST (22 rotas)

#### Configuração e Páginas

| Método | Rota            | Descrição                           |
| ------- | --------------- | ------------------------------------- |
| `GET` | `/`           | Serve `index.html` (dashboard SPA)  |
| `GET` | `/pitch`      | Serve `pitch.html` (apresentação) |
| `GET` | `/api/config` | Configurações públicas do sistema  |

#### NASA Explorer

| Método  | Rota                              | Fonte             | Descrição                                     |
| -------- | --------------------------------- | ----------------- | ----------------------------------------------- |
| `GET`  | `/api/apod`                     | NASA APOD         | Imagem Astronômica do Dia                      |
| `GET`  | `/api/nasa/travel-destinations` | NASA APOD (range) | 6 destinos APOD para viagem espacial interativa |
| `GET`  | `/api/nasa/asteroids`           | NASA NeoWs        | Asteroides próximos à Terra                   |
| `GET`  | `/api/nasa/spaceweather`        | NASA DONKI        | Tempestades geomagnéticas                      |
| `GET`  | `/api/nasa/tle`                 | CelesTrak         | Dados TLE de satélites de observação         |
| `GET`  | `/api/nasa/earth`               | NASA EONET        | Eventos terrestres globais                      |
| `POST` | `/api/nasa/chat`                | Gemini 2.5 Flash  | Chat IA especialista NASA                       |

#### Monitoramento Ambiental

| Método  | Rota            | Fonte           | Descrição                                  |
| -------- | --------------- | --------------- | -------------------------------------------- |
| `GET`  | `/api/alerts` | DETER + EONET   | Alertas em tempo real (mapa)                 |
| `GET`  | `/api/scene`  | NASA GIBS       | Download de cena de satélite por coordenada |
| `POST` | `/api/detect` | YOLOv8 + OpenCV | Detecção em imagem de satélite            |

#### Chat e Notícias

| Método  | Rota                  | Descrição                          |
| -------- | --------------------- | ------------------------------------ |
| `POST` | `/api/chat`         | Chat com orquestração multi-agente |
| `GET`  | `/api/news`         | Feed de notícias ambientais (RSS)   |
| `POST` | `/api/news/analyze` | Análise IA de manchete de notícia  |

#### Analytics (Data Warehouse)

| Método | Rota                          | Descrição                                    |
| ------- | ----------------------------- | ---------------------------------------------- |
| `GET` | `/api/analytics/summary`    | KPIs gerais (total alertas, área, confiança) |
| `GET` | `/api/analytics/categories` | Distribuição por categoria                   |
| `GET` | `/api/analytics/satellites` | Detecções por satélite                      |
| `GET` | `/api/analytics/municipios` | Top municípios por área desmatada            |
| `GET` | `/api/analytics/trends`     | Tendência temporal (mensal)                   |
| `GET` | `/api/analytics/biomes`     | Distribuição por bioma                       |

### Middleware

- **NoCacheStaticMiddleware**: Injeta headers `Cache-Control: no-cache, no-store, must-revalidate` em arquivos `.js`, `.css` e `.html` para evitar cache stale durante desenvolvimento.

---

## Frontend — Dashboard Interativo

### Tela de Login (`auth.js` + `login.css`)

Tela de acesso com campos de e-mail e senha. O sistema utiliza credenciais hardcoded para demonstração acadêmica. Após login, redireciona ao dashboard principal.

### Página 1 — Monitoramento e Mapa (`map.js`)

- **Mapa interativo Leaflet** com tiles OpenStreetMap
- **Camadas**:
  - 🔴 Focos de incêndio (NASA EONET) — marcadores com popup
  - 🟠 Alertas de desmatamento (INPE DETER) — CircleMarker proporcional à área
- **Auto-refresh**: Atualização automática a cada 60 segundos
- **Interação**: Clique no alerta → carrega cena NASA GIBS → executa detecção YOLOv8 → exibe resultado com bounding boxes

### Página 2 — Visão Computacional (`vision.js`)

- **Upload de imagem**: Usuário pode enviar imagem de satélite para análise
- **Detecção automática**: Ao clicar em alerta no mapa, a cena NASA GIBS é baixada e processada automaticamente
- **Resultados**: Imagem processada com bounding boxes + lista detalhada de detecções com explicação contextual

### Página 3 — Data Warehouse & Analytics (`charts.js`)

- **6 gráficos Chart.js** alimentados pelos endpoints `/api/analytics/*`:
  - Tendência temporal de alertas (Line Chart)
  - Distribuição por categoria (Doughnut Chart)
  - Detecções por satélite (Bar Chart horizontal)
  - Top municípios por área desmatada (Bar Chart)
  - Distribuição por bioma (Radar Chart)
  - Resumo KPI (cards numéricos)

### Página 4 — Central de Agentes IA (`chat.js`)

- **Chat conversacional** com o Coordenador Geral
- **Indicadores visuais**: Status de routing ("Analisando pergunta..."), acionamento de especialistas ("Consultando Analista de Desmatamento..."), consolidação
- **Respostas em Markdown** renderizadas com formatação rica

### Página 5 — NASA Space Hub (`nasa.js`)

Aba com duas sub-seções:

#### Varredura Científica

- **APOD do dia**: Imagem + explicação científica
- **Asteroides**: Tabela de NEOs com distância e velocidade
- **Clima Espacial**: Tempestades geomagnéticas (NASA DONKI)
- **Eventos Terrestres**: Feed global de eventos naturais (EONET)
- **Chat com Sentinela-AI**: IA especialista em dados NASA

#### Viagem Espacial (Cockpit Interativo)

- **6 destinos dinâmicos** carregados via NASA APOD (imagens reais diárias)
- **HUD de cockpit**: Nome do destino, distância, velocidade, sensor, data APOD
- **Efeito WARP**: Animação de salto entre destinos com canvas starfield
- **Navegação**: Botões anterior/próximo + dropdown de seleção rápida

### Página 6 — Notícias Ambientais (`news.js`)

- **Feed RSS** de fontes confiáveis (G1 Meio Ambiente, BBC, etc.)
- **Análise IA**: Botão para analisar manchete com Gemini, gerando insights sobre impacto ambiental

### Design System (`styles.css`)

- **Tema**: Dark mode com variáveis CSS customizadas
- **Paleta**: Neon cyan (`#00F0FF`), emerald (`#10B981`), FIAP pink (`#ED145B`)
- **Efeitos**: Glassmorphism (`backdrop-filter: blur`), bordas neon, gradientes
- **Tipografia**: Google Fonts Outfit
- **Responsividade**: Layout adaptativo com sidebar retrátil

---

## Fluxo de Execução Completo

### 1. Setup Inicial (`python run_setup.py`)

```
1. Cria ambiente virtual (.venv)
2. Instala dependências (requirements.txt)
3. Executa ETL (generate_data.py):
   a. Cria schema Snowflake (10 tabelas)
   b. Extrai alertas do INPE DETER WFS (~1200 registros)
   c. Extrai focos NASA EONET
   d. Transforma e carrega no SQLite (DWManager.run_etl)
```

### 2. Inicialização (`python main.py`)

```
1. Verifica se DB, venv e imagens existem (senão roda setup)
2. Inicia Uvicorn na porta 8000
3. FastAPI carrega:
   - NASAClient, INPEClient, DETERClient
   - DWManager (conexão SQLite)
   - AgentCoordinator (com 3 agentes)
   - YOLOEnvironmentalDetector (lazy loading)
   - NoCacheStaticMiddleware
4. Abre navegador automaticamente em http://localhost:8000
```

### 3. Ciclo de Uso

```
Usuário acessa http://localhost:8000
  → Login (auth.js)
    → Dashboard carrega:
      • Mapa: GET /api/alerts (DETER+EONET em tempo real)
      • Gráficos: GET /api/analytics/* (DW SQLite)
      • NASA: GET /api/nasa/* (APOD, TLE, clima espacial)
      • Notícias: GET /api/news (RSS)

  → Clique em alerta no mapa:
      • GET /api/scene?lat=X&lon=Y (NASA GIBS)
      • POST /api/detect (YOLOv8 + OpenCV)
      • Resultado com bounding boxes exibido

  → Pergunta no chat:
      • POST /api/chat → Coordenador → route_query (Gemini)
      • → Acionamento de 1-3 especialistas (SQL no DW + Gemini)
      • → Resposta consolidada em Markdown
```

---

## Instalação e Execução

### Pré-requisitos

- Python 3.10+
- Acesso a internet (para APIs externas)
- Credenciais Google Cloud (arquivo `config/service_account.json`) para Vertex AI

### Instalação

```bash
# Clone o repositório
cd orbital-sentinel/

# Setup completo (venv + deps + ETL)
python run_setup.py

# Ou manualmente:
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
python generate_data.py  # Popula o DW
```

### Execução

```bash
python main.py
# Acesse: http://localhost:8000
```

---

## Variáveis de Ambiente

| Variável                          | Valor Padrão                   | Descrição                          |
| ---------------------------------- | ------------------------------- | ------------------------------------ |
| `NASA_APOD_KEY`                  | `DEMO_KEY`                    | Chave da NASA API (pública)         |
| `GOOGLE_APPLICATION_CREDENTIALS` | `config/service_account.json` | Credenciais GCP                      |
| `GOOGLE_CLOUD_PROJECT`           | `projeto-google-cloud`        | Projeto GCP para Vertex AI           |
| `GOOGLE_CLOUD_LOCATION`          | `us-central1`                 | Região GCP                          |
| `DB_PATH`                        | `data/dw_orbital_sentinel.db` | Caminho do banco SQLite              |
| `VENV_DIR`                       | `.venv`                       | Diretório do ambiente virtual       |
| `IMAGES_DIR`                     | `data/satellite_images`       | Diretório de imagens de satélite   |
| `YOLO_MODEL_PATH`                | `models/yolov8m.pt`           | Caminho do modelo YOLOv8             |
| `CONFIG_PATH`                    | `config/config.yaml`          | Caminho do arquivo de configuração |

---

## Equipe

**Grupo RHEAL** — FIAP Global Solution 2025

---

*Documentação gerada com base na análise completa do código-fonte do projeto.*
