# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import os

from flask import Blueprint, jsonify, request, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session

def buscar_dados_do_servidor_api(cpf) :
    """
    Chama a API SGDP para buscar dados do servidor e vínculos por CPF.

    Args:
        cpf (str): CPF enviado pelo frontend.

    Request para SGDP:
        POST /api/relatorio_de_ocorrencias/buscar_dados_do_servidor
        {"cpf": "<cpf>"}

    Returns:
        requests.Response: resposta bruta da API para ser tratada na rota.
    """

    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/relatorio_de_ocorrencias/buscar_dados_do_servidor',
        json={"cpf": cpf},
    )

    return response


def buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim):
    """
    Encaminha para SGDP a busca de ocorrências no período informado.

    Request para SGDP:
        POST /api/relatorio_de_ocorrencias/buscar_ocorrencias
        {
            "vinculo_id": <int>,
            "data_inicio": "YYYY-MM-DD",
            "data_fim": "YYYY-MM-DD"
        }
    """
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/relatorio_de_ocorrencias/buscar_ocorrencias',
        json={
            "vinculo_id": vinculo_id,
            "data_inicio": data_inicio,
            "data_fim": data_fim,
        },
    )

    return response