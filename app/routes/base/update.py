# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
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

        if session["modulacao"]["unidade"]["coordenacao_regional"]["nome"] == "CENTRALIZADA":
            os.startfile(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\Portal-SGDP-Setup.exe")
        else:
            os.startfile(r"Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL\Portal-SGDP-Setup.exe")

        return {"status": "success", "message": "Instalador do sistema iniciado."}

    except Exception as e:
        
        logging.info(f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")
        registrar_log("info", f"Erro ao iniciar o instalador do sistema: {traceback.format_exc()}")

        return {"status": "error", "message": "Erro ao iniciar o instalador do sistema."}
