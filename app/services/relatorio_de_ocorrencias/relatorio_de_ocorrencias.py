# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import os

from flask import Blueprint, jsonify, request, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session

def get_vinculos_by_cpf_api(cpf) :

    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/relatorio_de_ocorrencias/get_vinculos_by_cpf',
        json={"cpf": cpf},
    )

    return response


def buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/relatorio_de_ocorrencias/buscar_ocorrencias',
        json={
            "vinculo_id": vinculo_id,
            "data_inicio": data_inicio,
            "data_fim": data_fim,
        },
    )

    return response