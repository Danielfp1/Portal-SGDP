# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros

# Imports locais
from app.config.requests import requests_session

# =================================================================================================================================================================

def consultar_aposentadoria(servidores: list):
    # Banco (API)
    response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/consultar_aposentadoria", json={"servidores": servidores}, timeout=300)
    data = response.json()

    # Verifica se houve erro
    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]