# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import glob
import logging
import os
import subprocess
import traceback

# Imports de terceiros
from flask import Blueprint, request, session

from app.utils.log_utils import registrar_log

# Imports locais
from app.utils.github_utils import download_exe

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

update_page = Blueprint('update_page', __name__)

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def pasta_acessivel(caminho: str) -> bool:
    """Verifica se o processo consegue listar o diretório (rede mapeada e permissão de leitura)."""
    if not os.path.isdir(caminho):
        return False
    try:
        os.listdir(caminho)
        return True
    except (PermissionError, OSError):
        return False


def abrir_instalador(caminho: str) -> None:
    """Abre o .exe no Windows a partir da thread do Flask (PyWebView)."""
    subprocess.Popen(["cmd", "/c", "start", "", caminho], shell=False)

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

@update_page.route("/update")
def update():
    """
    Inicia o instalador do sistema.
    """
    
    try: 

        # Define o diretório base com base nas condições da sessão
        base_dir = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\INSTALADOR" if session["modulacao"]["unidade"]["coordenacao_regional"]["nome"] == "CENTRALIZADA" else r"Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL"

        mensagem_download = "Sem acesso à pasta de instaladores. Baixando do repositório online."

        # Pré-verificação usada pelo frontend para exibir mensagem antes do download
        if request.args.get("verificar") == "1":
            tem_acesso_rede = pasta_acessivel(base_dir)
            return {
                "pasta_acessivel": tem_acesso_rede,
                "message": "" if tem_acesso_rede else mensagem_download,
            }

        # Rede acessível: usa o instalador mais recente
        if pasta_acessivel(base_dir):
            files = glob.glob(os.path.join(base_dir, "Portal*.exe"))

            if files:
                latest_file = max(files, key=os.path.getmtime)
                abrir_instalador(latest_file)
                return {"status": "success", "message": "Instalador do sistema iniciado."}

            mensagem = "Nenhum arquivo executável encontrado no diretório."
            logging.info(mensagem)
            registrar_log("info", mensagem)
            return {"status": "error", "message": mensagem}

        # Rede indisponível: baixa da release do GitHub e abre o instalador
        logging.info(mensagem_download)
        registrar_log("info", mensagem_download)

        caminho = download_exe()
        abrir_instalador(caminho)
        return {"status": "success", "message": mensagem_download}

    except Exception:

        logging.error(f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        registrar_log("info", f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao iniciar o instalador do sistema."}


@update_page.route("/update/baixar")
def baixar():
    """Baixa o instalador do GitHub e abre o .exe (menu da navbar)."""
    try:
        logging.info("Baixando instalador do GitHub via menu da navbar...")
        registrar_log("info", "Baixando instalador do GitHub via menu da navbar.")

        caminho = download_exe()
        abrir_instalador(caminho)

        return {"status": "success", "message": "Instalador baixado e iniciado."}

    except Exception:

        logging.error(f"Erro ao baixar o instalador: {traceback.format_exc()}")
        registrar_log("info", f"Erro ao baixar o instalador: {traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao baixar o instalador."}
