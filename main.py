from __future__ import annotations

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

def load_env_manually(env_path: Path) -> dict[str, str]:
    env_vars = {}
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                        val = val[1:-1]
                    env_vars[key] = val
    return env_vars

# Carrega as variáveis do .env manualmente
env_vars = load_env_manually(PROJECT_ROOT / ".env")

def get_env_path(var_name: str, default_rel_path: str) -> Path:
    val = env_vars.get(var_name)
    if not val:
        val = default_rel_path
    p = Path(val)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    return p

DB_PATH = get_env_path("DB_PATH", "data/dw_orbital_sentinel.db")
VENV_DIR = get_env_path("VENV_DIR", ".venv")
IMAGES_DIR = get_env_path("IMAGES_DIR", "data/satellite_images")

if os.name == "nt":
    python_bin = VENV_DIR / "Scripts" / "python.exe"
    uvicorn_bin = VENV_DIR / "Scripts" / "uvicorn.exe"
else:
    python_bin = VENV_DIR / "bin" / "python"
    uvicorn_bin = VENV_DIR / "bin" / "uvicorn"

def main() -> None:
    # 1. Verifica se precisa rodar o setup inicial
    if not DB_PATH.exists() or not VENV_DIR.exists() or not IMAGES_DIR.exists():
        print("Ambiente, banco de dados ou imagens de satélite não detectados. Iniciando setup...")
        setup_script = PROJECT_ROOT / "run_setup.py"
        subprocess.run([sys.executable, str(setup_script)], check=True)
    
    # 2. Inicia o servidor uvicorn do backend
    print("\n====================================================")
    print("      Iniciando Servidor Web Orbital Sentinel      ")
    print("====================================================")
    print("Acesse o dashboard interativo em: http://localhost:8000")
    print("Pressione CTRL+C para encerrar o servidor.")
    print("====================================================\n")
    
    # Abre o navegador automaticamente
    try:
        webbrowser.open("http://localhost:8000")
    except Exception:
        pass

    try:
        # Comando: uvicorn src.backend.main:app --host 0.0.0.0 --port 8000
        cmd = [str(uvicorn_bin), "src.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nServidor web finalizado pelo usuário.")
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor Uvicorn: {e}")

if __name__ == "__main__":
    main()
