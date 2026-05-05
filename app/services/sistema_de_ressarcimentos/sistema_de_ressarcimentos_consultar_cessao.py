# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros

# Imports locais
from app.config.requests import requests_session

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def consultar_cessao_service(ano: str, mes: str, query: str, page:int=1, per_page:int=10) -> dict:
    """Consulta as cessões cadastradas no sistema de ressarcimentos."""
    ano = None if ano == "Todos os anos" else ano
    mes = None if mes == "Todos os meses" else mes

    response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_ressarcimentos/buscar_cessoes",
                                    params={
                                        "filtro_ano": ano,
                                        "filtro_mes": mes,
                                        "query": query,
                                        "page": page,
                                        "per_page": per_page
                                    }, timeout=300)
    data = response.json()

    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]


def consultar_cessao_ById_service(id_cessao: int) -> dict:
    """Consulta uma cessão específica cadastrada no sistema de ressarcimentos."""
    response = requests_session.get(os.getenv("API_BASE_URL")+"/api/sistema_de_ressarcimentos/buscar_dados_cessao/",
                                    params={
                                        "id_cessao": id_cessao 
                                    }, timeout=300)
    data = response.json()

    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]