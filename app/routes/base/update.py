# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import glob
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, session

from app.utils.log_utils import registrar_log

# Imports locais

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

update_page = Blueprint('update_page', __name__)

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
        files = glob.glob(os.path.join(base_dir, "Portal*.exe"))

        # Inicia o último instalador
        if files:
            latest_file = max(files, key=os.path.getmtime)
            os.startfile(latest_file)
        else:
            logging.info("Nenhum arquivo executável encontrado no diretório.")
            registrar_log("info", "Nenhum arquivo executável encontrado no diretório.")
        return {"status": "success", "message": "Instalador do sistema iniciado."}

    except Exception as e:
        
        logging.info(f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        registrar_log("info", f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao iniciar o instalador do sistema."}
