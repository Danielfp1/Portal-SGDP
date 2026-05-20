import logging
import os
from datetime import datetime

from .calculo_progressao_promove import calcular_pontuacao
from ....config.requests import requests_session


def calcular_pontuacao_service(dados_form: dict) -> tuple:
    try:
        pontuacao_total, req_nao_atingidos, _logs = calcular_pontuacao(dados_form)

    except Exception as e:
        logging.error(f"Erro no cálculo da pontuação. Erro: {e}")
        return {"status": "error", "message": "Erro no cálculo de pontuação. Cálculo não realizado.", "data": "error"}, 500
    else:
        return {"status": "success", "message": "success", "data": (pontuacao_total, req_nao_atingidos)}, 200


def detalhar_servidor_service(servidor_cpf: str, dt_inicio_pontos: str) -> dict:
    try:
        response = buscar_detalhes_servidor_service(servidor_cpf)
        if response["status"] == "error":
            return {"status": "error", "message": response["message"], "data": "error"}, 500
        servidor = response["data"]

        if not dt_inicio_pontos:
            ... # To-do: Buscar do banco de dados a data da última progressão registrada
        response = buscar_afastamentos_servidor_service(int(servidor["vinculo_id"]), dt_inicio_pontos)
        if response["status"] == "error":
            return {"status": "error", "message": response["message"], "data": "error"}, 500
        servidor["afastamentos"] = response["data"]

        response = buscar_aperfeicoamento_servidor_service(int(servidor["servidor_cpf"].replace(".", "").replace("-", "")), dt_inicio_pontos)
        if response["status"] == "error":
            return {"status": "error", "message": response["message"], "data": "error"}, 500
        servidor["aperfeicoamentos"] = response["data"]

    except Exception as e:
        logging.error("Erro detalhar_servidor. Erro: {e}")
        return {"status": "error", "message": "Erro inesperado no detalhamento do servidor.", "data": "error"}, 500
    else:
        return {"status": "success", "message": "success", "data": servidor}, 200


def buscar_detalhes_servidor_service(servidor_cpf: str) -> dict:
    try:
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_detalhes_servidor",
                                        json={
                                            "servidor_cpf": servidor_cpf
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


def buscar_afastamentos_servidor_service(vinculo_id: int, dt_inicio_pontos: str) -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_afastamentos_servidor",
                                        params={
                                            "vinculo_id": vinculo_id,
                                            "dt_inicio_pontos": dt_inicio_pontos
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de afastamentos do servidor. Afastamentos não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de afastamentos do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de afastamentos do servidor. Afastamentos não consultados.", "data": "error"}
    else:
        return response


def buscar_aperfeicoamento_servidor_service(cpf_servidor: int, dt_inicio_pontos: str) -> dict:
    try:
        cpf_servidor = int(cpf_servidor)
        dt_inicio_pontos = datetime(int(dt_inicio_pontos[:4]), int(dt_inicio_pontos[5:7]), int(dt_inicio_pontos[8:10]))

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_aperfeicoamentos_servidor",
                                        params={
                                            "cpf_servidor": cpf_servidor,
                                            "dt_inicio_pontos": dt_inicio_pontos
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de aperfeiçoamentos do servidor. Aperfeiçoamentos não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de aperfeiçoamentos do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de aperfeiçoamentos do servidor. Aperfeiçoamentos não consultados.", "data": "error"}
    else:
        return response