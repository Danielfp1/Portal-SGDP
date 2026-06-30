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

update_page = Blueprint("update_page", __name__)

MENSAGEM_DOWNLOAD_ONLINE = "Sem acesso à pasta de instaladores. Baixando do repositório online."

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


def obter_base_dir_instalador() -> str:
    """Retorna o diretório de instaladores conforme a regional da sessão."""
    if session["modulacao"]["unidade"]["coordenacao_regional"]["nome"] == "CENTRALIZADA":
        return r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\INSTALADOR"
    return r"Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL"


def buscar_instalador_rede(base_dir: str) -> str | None:
    """Retorna o caminho do Portal*.exe mais recente na rede, ou None se indisponível."""
    if not pasta_acessivel(base_dir):
        return None

    arquivos = glob.glob(os.path.join(base_dir, "Portal*.exe"))
    if not arquivos:
        return None

    return max(arquivos, key=os.path.getmtime)


def abrir_instalador(caminho: str) -> None:
    """Abre o .exe no Windows a partir da thread do Flask (PyWebView)."""
    subprocess.Popen(["cmd", "/c", "start", "", caminho], shell=False)


def baixar_e_abrir_do_github(mensagem: str) -> dict:
    """Baixa o instalador da release mais recente no GitHub e abre localmente."""
    logging.info(mensagem)
    registrar_log("info", mensagem)

    caminho = download_exe()
    abrir_instalador(caminho)
    return {"status": "success", "message": mensagem}

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

@update_page.route("/update")
def update():
    """
    Inicia o instalador do sistema.
    Prioriza instalador na rede Z:\\; usa GitHub se a pasta for inacessível ou sem Portal*.exe.
    """
    try:
        base_dir = obter_base_dir_instalador()

        if request.args.get("verificar") == "1":
            tem_acesso_rede = pasta_acessivel(base_dir)
            return {
                "pasta_acessivel": tem_acesso_rede,
                "message": "" if tem_acesso_rede else MENSAGEM_DOWNLOAD_ONLINE,
            }

        caminho_rede = buscar_instalador_rede(base_dir)
        if caminho_rede:
            abrir_instalador(caminho_rede)
            return {"status": "success", "message": "Instalador do sistema iniciado."}

        return baixar_e_abrir_do_github(MENSAGEM_DOWNLOAD_ONLINE)

    except Exception:
        logging.error(f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        registrar_log("error", f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao iniciar o instalador do sistema."}
