# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para gerar o instalador do Portal SGDP e substituir os antigos nos servidores de rede."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
import subprocess
import requests
from io import StringIO
import shutil
import time
from datetime import datetime
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from dotenv import load_dotenv

# Imports locais
from app.config.config import create_context
from app.utils.encode_utils import decode
import random
from app.utils.gitlab_utils import upload_exe

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto
    app = create_context()

    # Inicializa o banco de dados, se necessário, e aplica as migrações
    with app.app_context():

        logging.info("Verificando variáveis de ambiente...")
        if not os.path.exists('.env'):
            logging.error("Arquivo .env não encontrado.")
            sys.exit(1)

        if not os.path.exists('.key'):
            logging.error("Arquivo .key não encontrado.")
            sys.exit(1)

        decoded_content = decode('.key')
        env_file = StringIO(decoded_content)
        load_dotenv(stream=env_file, override=True)

        if not os.getenv('USUARIO_PORTAL_SGDP_DESENVOLVEDOR')\
        or not os.getenv('SENHA_PORTAL_SGDP_DESENVOLVEDOR')\
        or not os.getenv('API_BASE_URL')\
        or not os.getenv('ATUALIZACAO_AUTOMATICA')\
        or not os.getenv('HABILITAR_WEBVIEW')\
        or not os.getenv('MOSTRAR_SISTEMAS_EM_DESENVOLVIMENTO')\
        or not os.getenv('DEBUG')\
        or not os.getenv('SECRET_KEY')\
        or not os.getenv('GEVENT_SUPPORT')\
        or not os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP')\
        or not os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP')\
        or not os.getenv('USUARIO_RHNET_SUPERINTENDENTE_SGDP')\
        or not os.getenv('SENHA_RHNET_SUPERINTENDENTE_SGDP')\
        or not os.getenv('USUARIO_SEI_GERENTE_GEFOP')\
        or not os.getenv('SENHA_SEI_GERENTE_GEFOP')\
        or not os.getenv('EMAIL_PSS')\
        or not os.getenv('EMAIL_PSS_KEY')\
        or not os.getenv('ACESSO_WORDPRESS_EDUCACAO')\
        or not os.getenv('SENHA_WORDPRESS_EDUCACAO')\
        or not os.getenv('GITLAB_TOKEN'):
            logging.error("Verifique suas variáveis de ambiente.")
            sys.exit(1)

        logging.info("Verificando configurações de produção...")
        if '127.0.0.1' in os.getenv('API_BASE_URL')\
        or os.getenv('ATUALIZACAO_AUTOMATICA') == 'False'\
        or os.getenv('HABILITAR_WEBVIEW') == 'False'\
        or os.getenv('DEBUG') == 'True'\
        or os.getenv('MOSTRAR_SISTEMAS_EM_DESENVOLVIMENTO') == 'True':
            logging.info("Corrija as configurações de desenvolvimento e tente novamente.")
            sys.exit(1)

        logging.info("Verificando e atualizando dependências via requirements.txt...")
        if not os.path.exists("requirements.txt"):
            logging.error("Arquivo requirements.txt não encontrado.")
            sys.exit(1)

        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            check=True
        )

        logging.info("Executando o PyInstaller...")

        # Os menu.py da sidebar são importados pelo nome (importlib) e o PyInstaller não os encontra sozinho.
        # Sem o --hidden-import eles iriam só como .py solto, que o installer.iss exclui, e a sidebar ficaria sem submenus.
        menus_sidebar = [
            argumento
            for caminho in sorted(Path("app/routes").rglob("menu.py"))
            for argumento in ("--hidden-import", ".".join(caminho.with_suffix("").parts))
        ]

        pyinstaller_cmd = [
            "pyinstaller",
            "--noconfirm",
            "--onedir",
            "--windowed",
            "--icon", "app/templates/base/template/favicon.ico",
            "--clean",
            "--optimize=1",
            "--add-data", "app;app",
            "--add-data", ".key;.",
            *menus_sidebar,
            "--collect-data", "rapidocr_onnxruntime", # Modelos .onnx e config.yaml do OCR do robô de referências
            "--exclude-module", "torch", # O Portal não usa o PyTorch, mas o PyInstaller o leva quando ele está instalado (cerca de 320 MB foram liberados)
            "--exclude-module", "torchvision",
            "main.py"
        ]
        subprocess.run(pyinstaller_cmd, check=True)

        logging.info("Executando o Inno Setup...")
        subprocess.run([r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe", r"installer.iss"], check=True)

        logging.info("Substituindo os instaladores antigos...")
        random_number = random.randint(1000, 9999)

        versao = f"{datetime.now().strftime('%d %m %Y')} {random_number}"
        caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\Portal-SGDP-Setup {versao}.exe"

        while True:
            try:
                shutil.copy2(r"Output\Portal-SGDP-Setup.exe", caminho)
                break
            except PermissionError:
                logging.info("Aguardando permissão para substituir o instalador...")
                time.sleep(5)

        while True:
            try:
                shutil.copy2(
                    r"Output\Portal-SGDP-Setup.exe",
                    rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\INSTALADOR\Portal-SGDP-Setup {versao}.exe",
                )
                break
            except PermissionError:
                logging.info("Aguardando permissão para substituir o instalador...")
                time.sleep(5)

        while True:
            try:
                shutil.copy2(
                    r"Output\Portal-SGDP-Setup.exe",
                    rf"Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL\Portal-SGDP-Setup {versao}.exe",
                )
                break
            except PermissionError:
                logging.info("Aguardando permissão para substituir o instalador...")
                time.sleep(5)

        upload_exe(caminho, versao)

        logging.info("Verificando última versão registrada na base de dados...")
        for sistema in app.config:
            if sistema == 'Portal SGDP' or sistema.startswith('Sistema de') or sistema.startswith('Sistema do'):
                response = requests.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_acessos/update_versao_sistema", json={"cpf": os.getenv('USUARIO_PORTAL_SGDP_DESENVOLVEDOR'), "senha": os.getenv('SENHA_PORTAL_SGDP_DESENVOLVEDOR'), "nome_sistema": sistema, "versao_sistema": app.config[sistema]})
                data = response.json()
                logging.info(data['message'])

        logging.info("Limpando artefatos...")
        folders_to_remove = ['build', 'dist', 'Output']
        for folder in folders_to_remove:
            if os.path.exists(folder):
                shutil.rmtree(folder)

        logging.info("Processo concluído.")