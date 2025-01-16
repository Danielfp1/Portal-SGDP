# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros
from flask import render_template, session
from app.config.requests import requests_session

# Imports locais

# =================================================================================================================================================================
# Flask error handlers
# =================================================================================================================================================================

def error_404_page_not_found(e):

    # Cria um log de erro no banco no ambiente de produção
    try:
        if not "dev" in os.getenv("API_BASE_URL") and not "hom" in os.getenv("API_BASE_URL"):
            requests_session.post(f'{os.getenv("API_BASE_URL")}/api/crud/Log', json={"usuario_id": session["usuario"]["id"], "tipo": "error", "mensagem": str(e), "mensagem": traceback.format_exc()})
    except Exception as e:
        logging.error('Erro ao criar log de erro.')

    # Loga o erro no console
    logging.error('Page not found: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/404.html'), 404


def uncaught_exception(e):
    
    # Cria um log de erro no banco no ambiente de produção
    try:
        if not "dev" in os.getenv("API_BASE_URL") and not "hom" in os.getenv("API_BASE_URL"):
            requests_session.post(f'{os.getenv("API_BASE_URL")}/api/crud/Log', json={"usuario_id": session["usuario"]["id"], "tipo": "error", "mensagem": str(e), "mensagem": traceback.format_exc()})
    except Exception as e:
        logging.error('Erro ao criar log de erro.')

    # Loga o erro no console
    logging.error('Uncaught exception: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/500.html'), 500