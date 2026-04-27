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

    Resposta esperada da API SGDP (200 - sucesso):
        {
            "status": "success",
            "dados_do_servidor": {
                "cpf": "769.942.011-04",
                "idade": 52,
                "nome": "HUDSON AMARAU DE OLIVEIRA",
                "sexo": "M"
            },
            "vinculos": [
                {
                    "vinculo_id": 26236,
                    "vinculo_num": 244537,
                    "data_inicio": "2004-02-20",
                    "data_fim": null,
                    "lotacao": "SUPERINTENDÊNCIA DE GESTÃO E DESENVOLVIMENTO DE PESSOAS",
                    "cre": "CENTRALIZADA",
                    "nome_cargo": "Professor - IV",
                    "tipo_grupo_cargo": "Cargo Efetivo",
                    "data_inicio_funcao": "2018-03-01",
                    "funcao": "SUPERINTENDENTE",
                }
            ]
        }

    Resposta esperada da API SGDP (200 - servidor não encontrado):
        {
            "status": "success",
            "dados_do_servidor": [],
            "vinculos": []
        }

    Returns:
        requests.Response: resposta HTTP bruta da API SGDP, sem transformação
        de payload pelo serviço do Portal.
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