# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido, get_nivel_acesso_usuario, login_requerido
from app.config.requests import requests_session
from app.services.sistema_de_aposentadoria.sistema_de_aposentadoria import calcular_carga_horaria_service, enviar_carga_horaria_sei_service

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_aposentadoria_blueprint = Blueprint('sistema_de_aposentadoria', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################
    

@sistema_de_aposentadoria_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de aposentadoria.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Aposentadoria")

    # Renderiza a página
    return render_template("sistema_de_aposentadoria/home/home.html", hide_btn_voltar=True, nivel_acesso=nivel_acesso)


@sistema_de_aposentadoria_blueprint.route("/calcular_carga_horaria_page")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def calcular_carga_horaria_page():
    """
    Rota para a página de cálculo de carga horária do sistema de aposentadoria.
    """

    # Pega os parâmetros da URL
    vinculo_query = request.args.get("vinculo_query", type=str)
    
    # Calcula a carga horária com base na query
    if vinculo_query:
        cargas_horarias, anos, vinculo, erro = calcular_carga_horaria_service(vinculo_query)
        
        # Exibe o erro, se houver
        if erro:
            flash(erro, "error")
                    
        # Renderiza a página com os resultados
        return render_template("sistema_de_aposentadoria/calcular_carga_horaria_page/calcular_carga_horaria_page.html", hide_btn_voltar=True, vinculo_query=vinculo_query, cargas_horarias=cargas_horarias, anos=anos, vinculo=vinculo)

    # Renderiza a página
    return render_template("sistema_de_aposentadoria/calcular_carga_horaria_page/calcular_carga_horaria_page.html", hide_btn_voltar=True, vinculo_query=vinculo_query, cargas_horarias=None, anos=None, vinculo=None)


@sistema_de_aposentadoria_blueprint.route("/calcular_carga_horaria_page_enviar_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def calcular_carga_horaria_page_enviar_sei():
    """
    Rota para enviar os resultados do cálculo de carga horária para o SEI.
    """

    # Pega os parâmetros da requisição
    vinculo = request.json.get("vinculo")
    cargas_horarias = request.json.get("cargas_horarias")
    processo = request.json.get("processo")
    
    # Envia os dados para o SEI
    json = enviar_carga_horaria_sei_service(vinculo, cargas_horarias, processo)
    
    # Renderiza a página
    return json, 200