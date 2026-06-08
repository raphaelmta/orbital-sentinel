from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
import yaml
from dotenv import load_dotenv

# Resolve PROJECT_ROOT de forma estática
_SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SRC_DIR.parent

# Carrega o arquivo .env
load_dotenv(PROJECT_ROOT / ".env")

# Helper para ler caminhos do .env de forma flexível (resolvendo caminhos relativos ao PROJECT_ROOT)
def get_env_path(var_name: str, default_rel_path: str) -> Path:
    val = os.getenv(var_name)
    if not val:
        val = default_rel_path
    p = Path(val)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p

# Configuração de Caminhos importados do .env
CONFIG_PATH = get_env_path("CONFIG_PATH", "config/config.yaml")
DB_PATH = get_env_path("DB_PATH", "data/dw_orbital_sentinel.db")
VENV_DIR = get_env_path("VENV_DIR", ".venv")
IMAGES_DIR = get_env_path("IMAGES_DIR", "data/satellite_images")
YOLO_MODEL_PATH = get_env_path("YOLO_MODEL_PATH", "models/yolov8m.pt")

# Garante que as pastas básicas existem
DB_PATH.parent.mkdir(exist_ok=True, parents=True)
IMAGES_DIR.mkdir(exist_ok=True, parents=True)
YOLO_MODEL_PATH.parent.mkdir(exist_ok=True, parents=True)

def load_yaml_config() -> dict:
    """Carrega o arquivo de configuração config.yaml."""
    if not CONFIG_PATH.exists():
        return {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def setup_credentials() -> None:
    """Configura as credenciais da conta de serviço para a Vertex AI / Google GenAI SDK."""
    sa_env = os.getenv("SERVICE_ACCOUNT_JSON")
    gac = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if sa_env and sa_env.strip().startswith("{"):
        tmp = tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json")
        tmp.write(sa_env)
        tmp.close()
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = tmp.name
    elif sa_env:
        # Resolve caminho se for relativo
        resolved = Path(sa_env)
        if not resolved.is_absolute():
            resolved = PROJECT_ROOT / resolved
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(resolved)
    elif gac:
        resolved = Path(gac)
        if not resolved.is_absolute():
            resolved = PROJECT_ROOT / resolved
        if resolved.exists():
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(resolved)
    else:
        # Tenta usar o arquivo copiado para o config/ do projeto
        fallback_sa = CONFIG_PATH.parent / "service_account.json"
        if fallback_sa.exists():
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(fallback_sa)
        else:
            print("⚠️ Aviso: Nenhuma credencial de conta de serviço encontrada.")
            return

    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if creds_path and Path(creds_path).exists():
        try:
            with open(creds_path, "r", encoding="utf-8") as f:
                sa_data = json.load(f)
            os.environ.setdefault("GOOGLE_CLOUD_PROJECT", sa_data.get("project_id", ""))
            os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")
        except Exception as e:
            print(f"⚠️ Erro ao configurar credenciais: {e}")

def get_project_id() -> str:
    return os.environ.get("GOOGLE_CLOUD_PROJECT")

def get_location() -> str:
    return os.environ.get("GOOGLE_CLOUD_LOCATION")
