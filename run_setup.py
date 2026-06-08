from __future__ import annotations

import os
import sys
import subprocess
import venv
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

def main() -> None:
    print("====================================================")
    print("      Inicializador do Projeto Orbital Sentinel     ")
    print("====================================================")

    # Carrega as variáveis do .env manualmente
    env_vars = load_env_manually(PROJECT_ROOT / ".env")
    env_venv_dir = env_vars.get("VENV_DIR", ".venv")
    venv_dir = Path(env_venv_dir)
    if not venv_dir.is_absolute():
        venv_dir = PROJECT_ROOT / venv_dir

    # 1. Criar ambiente virtual se não existir
    if not venv_dir.exists():
        print(f"-> Criando ambiente virtual em: {venv_dir}...")
        venv.create(venv_dir, with_pip=True)
        print("   Venv criado com sucesso.")
    else:
        print("-> Ambiente virtual já existe.")

    # Resolvendo caminhos do binário Python e pip no venv
    if os.name == "nt":  # Windows
        python_bin = venv_dir / "Scripts" / "python.exe"
        pip_bin = venv_dir / "Scripts" / "pip.exe"
    else:  # Linux/MacOS
        python_bin = venv_dir / "bin" / "python"
        pip_bin = venv_dir / "bin" / "pip"

    # 2. Instalar dependências
    req_file = PROJECT_ROOT / "requirements.txt"
    if req_file.exists():
        print("-> Instalação de dependências (requirements.txt). Isso pode levar alguns instantes...")
        try:
            subprocess.run([str(pip_bin), "install", "-r", str(req_file)], check=True)
            print("   Dependências instaladas com sucesso.")
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao instalar dependências: {e}")
            sys.exit(1)
    else:
        print("❌ Arquivo requirements.txt não encontrado!")
        sys.exit(1)

    # 3. Gerar Imagens de Satélite de Teste
    img_script = PROJECT_ROOT / "setup_images.py"
    if img_script.exists():
        print("-> Gerando imagens de satélite de teste proceduralmente...")
        try:
            subprocess.run([str(python_bin), str(img_script)], check=True)
            print("   Imagens geradas com sucesso.")
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao rodar setup_images.py: {e}")
            sys.exit(1)

    # 4. Executar o gerador de dados para povoar o DW
    gen_script = PROJECT_ROOT / "generate_data.py"
    if gen_script.exists():
        print("-> Inicializando o Data Warehouse e executando carga de dados (ETL)...")
        try:
            subprocess.run([str(python_bin), str(gen_script)], check=True)
            print("   DW e ETL inicializados com sucesso!")
        except subprocess.CalledProcessError as e:
            print(f"❌ Erro ao rodar generate_data.py: {e}")
            sys.exit(1)

    print("\n====================================================")
    print(" Setup Concluído com Sucesso!")
    print("====================================================")
    print("Para iniciar a aplicação web, execute:")
    print("  python3 main.py")
    print("E acesse:")
    print("  http://localhost:8000")
    print("====================================================")

if __name__ == "__main__":
    main()
