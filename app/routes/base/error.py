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
    
    try:
                
        # Cria um log de erro no banco, exceto para o nível de acesso de administrador
        requests_session.post(f'{os.getenv("API_BASE_URL")}/api/crud/Log', json={"usuario_id": session["usuario"]["id"] if session.get("usuario") else None, "sistema_id": session["sistema_atual"]["id"] if isinstance(session.get("sistema_atual"), dict) else None, "tipo": "error", "mensagem": traceback.format_exc()})
    
    except:

        # Registra o erro no console
        logging.error('Erro ao enviar o log de erro para o banco de dados.')

    # Loga o erro no console
    logging.error('Page not found: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/404.html'), 404


def uncaught_exception(e):
    
    try:

        # Cria um log de erro no banco, exceto para o nível de acesso de administrador
        requests_session.post(f'{os.getenv("API_BASE_URL")}/api/crud/Log', json={"usuario_id": session["usuario"]["id"] if session.get("usuario") else None, "sistema_id": session["sistema_atual"]["id"] if isinstance(session.get("sistema_atual"), dict) else None, "tipo": "error", "mensagem": traceback.format_exc()})    
    
    except:

        # Registra o erro no console
        logging.error('Erro ao enviar o log de erro para o banco de dados.')

    # Loga o erro no console
    logging.error('Uncaught exception: ' + str(e) + '\n' + traceback.format_exc())
    return render_template('base/error/500.html'), 500