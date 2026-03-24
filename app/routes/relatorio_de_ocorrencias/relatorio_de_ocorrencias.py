# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import os

from flask import Blueprint, jsonify, request, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.services.relatorio_de_ocorrencias.relatorio_de_ocorrencias import (
    get_vinculos_by_cpf_api
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

relatorio_de_ocorrencias_blueprint = Blueprint("relatorio_de_ocorrencias", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@relatorio_de_ocorrencias_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de acessos.

    - / (GET) - Rota para a página inicial do sistema de acessos.

    Returns:
        render_template: Template HTML da página inicial do sistema de acessos.
    """

    # # Busca os parâmetros da URL
    # query = request.args.get('query', default='', type=str)
    # page = request.args.get("page", 1, type=int)

    # # Busca os dados da página
    # sistemas = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/crud/Sistema').json()["records"]
    # niveis_acesso = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/crud/NivelAcesso').json()["records"]

    return render_template("relatorio_de_ocorrencias/home/home.html")


@relatorio_de_ocorrencias_blueprint.route(
    "/get_vinculos_by_cpf", methods=["POST"]
)
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def get_vinculos_by_cpf():
    """
    Proxy no Portal-SGDP para a API do sgdp.
    Recebe CPF em JSON e encaminha para:
    /api/relatorio_de_ocorrencias/get_vinculos_by_cpf
    """

    payload = request.get_json() or {}
    cpf = payload.get("cpf")

    if not cpf:
        return jsonify({"status": "error", "message": "CPF não informado."}), 400

    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/relatorio_de_ocorrencias/get_vinculos_by_cpf',
        json={"cpf": cpf},
    )

    return jsonify(response.json()), response.status_code
