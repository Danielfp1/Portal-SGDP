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
    get_vinculos_by_cpf_api,
    buscar_ocorrencias_api,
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
    return render_template("relatorio_de_ocorrencias/home/home.html")


@relatorio_de_ocorrencias_blueprint.route("/get_vinculos_by_cpf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def get_vinculos_by_cpf():
    """
    Proxy no Portal-SGDP para a API do sgdp.

    """

    payload = request.get_json() or {}
    cpf = payload.get("cpf")

    if not cpf:
        return jsonify({"status": "error", "message": "CPF não informado."}), 400
    
    response = get_vinculos_by_cpf_api(cpf)
    return jsonify(response.json()), response.status_code


@relatorio_de_ocorrencias_blueprint.route("/buscar_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Relatório de Ocorrências", descricao_nivel_minimo="Usuário")
def buscar_ocorrencias():
    payload = request.get_json(silent=True) or {}
    vinculo_id = payload.get("vinculo_id")
    data_inicio = payload.get("data_inicio")
    data_fim = payload.get("data_fim")

    if not vinculo_id or not data_inicio or not data_fim:
        return jsonify(
            {
                "status": "error",
                "message": "Informe vinculo_id, data_inicio e data_fim.",
            }
        ), 400

    response = buscar_ocorrencias_api(vinculo_id, data_inicio, data_fim)
    return jsonify(response.json()), response.status_code
