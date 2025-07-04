# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for, send_file

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_buscar_modulacoes_2.sistema_de_buscar_modulacoes_2 import consultar_vinculos_rhnet, baixar_modulacoes

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_buscar_modulacoes_2_blueprint = Blueprint('sistema_de_buscar_modulacoes_2', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_buscar_modulacoes_2_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações de Aposentadoria", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Declarações da SUPONTO.

    - / (GET) - Rota para a página inicial do Sistema de Declarações da SUPONTO.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Declarações da SUPONTO.
    """

    # Busca os dados da URL
    cpf = request.args.get("cpf", default="", type=str) # Apenas para retornar o CPF já preenchido quando recarregar a página

    # Renderiza a página
    return render_template("sistema_de_buscar_modulacoes_2/home/home.html", cpf=cpf, hide_btn_voltar=True)


@sistema_de_buscar_modulacoes_2_blueprint.route("/buscar_vinculos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações de Aposentadoria", descricao_nivel_minimo="Usuário")
def buscar_vinculos():
    """
    Rota para buscar vínculos.
    """

    # Busca os dados 
    cpf = request.json.get("cpf")

    # Busca os vínculos do servidor
    vinculos = consultar_vinculos_rhnet(cpf)

    # Retorna os vínculos
    return jsonify(vinculos)


@sistema_de_buscar_modulacoes_2_blueprint.route("/buscar_modulacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações de Aposentadoria", descricao_nivel_minimo="Usuário")
def buscar_modulacoes():
    """
    Rota para fazer download das modulações.
    """

    # Busca os dados
    vínculos = request.json.get("vínculos")

    # Faz o download das modulações
    filename = baixar_modulacoes(vínculos)

    # Retorna o sucesso
    return jsonify({"status": "success", "message": "Modulações baixadas com sucesso.", "filename": filename})


@sistema_de_buscar_modulacoes_2_blueprint.route("/download_modulacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações de Aposentadoria", descricao_nivel_minimo="Usuário")
def download_modulacoes():
    """
    Rota para fazer o download das modulações encontradas.
    """

    # Busca os dados
    filename = request.form.get("filename")

    # Faz o download das modulações
    return send_file(filename, as_attachment=True)