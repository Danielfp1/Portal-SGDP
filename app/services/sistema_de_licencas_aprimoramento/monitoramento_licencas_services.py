import os
import logging

from datetime import datetime

from ...config.requests import requests_session

def read_servidores_aprimoramento_service(page: int, query_filtros: str):
    try:
        page = int(page)

        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/sistema_de_licencas_aprimoramento/licencas_aprimoramento",
                                    params={
                                        "page": page,
                                        "query_filtros": query_filtros
                                    },
                                    timeout=300)
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar os servidores das licenças de aprimoramento.")
        data = response.get("data")

        for ui, item in enumerate(data["data"]):
            data["data"][ui]["ocorrencias"] = [{**ocorrencia, "data_da_transacao": datetime.strptime(ocorrencia["data_da_transacao"].replace("GMT", "+0000"), "%a, %d %b %Y %H:%M:%S %z").date().strftime("%d/%m/%Y") if ocorrencia["data_da_transacao"] else "", "data_de_inicio": datetime.strptime(ocorrencia["data_de_inicio"].replace("GMT", "+0000"), "%a, %d %b %Y %H:%M:%S %z").date().strftime("%d/%m/%Y") if ocorrencia["data_de_inicio"] else "", "data_de_termino": datetime.strptime(ocorrencia["data_de_termino"].replace("GMT", "+0000"), "%a, %d %b %Y %H:%M:%S %z").date().strftime("%d/%m/%Y") if ocorrencia["data_de_termino"] else ""} for ocorrencia in item["ocorrencias"]]
    
    except Exception as e:
        logging.error("Service error: read_servidores_aprimoramento_service. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível buscar a lista de servidores das licenças aprimoramento.", "data": {}}
    else:
        return {"status": "success", "message": "Lista de servidores das licenças aprimoramento buscados com sucesso!", "data": data}
