import os
import logging

from ....config.requests import requests_session



def buscar_lista_solicitados_service(servidor_cpf: str = "", servidor_vinculo: str = ""):
    try:
        if not servidor_cpf and not servidor_vinculo:
            ...

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_detalhes_servidor",
                                        json={
                                            "servidor_cpf": servidor_cpf,
                                            "servidor_vinculo": servidor_vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de detalhes do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}
    else:
        return response