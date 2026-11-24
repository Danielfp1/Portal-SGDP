# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging

# Imports locais
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def api_request(method: str, endpoint: str, json: dict = None):
    url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/{endpoint.lstrip('/')}"
    headers = {'Content-Type': 'application/json'}
    try:
        response = requests_session.request(method, url, json=json, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logging.error(f"Erro na requisição API [{method} {endpoint}]: {str(e)}")
        return {"status": "error", "message": f"Erro de comunicação com o servidor API: {str(e)}"}