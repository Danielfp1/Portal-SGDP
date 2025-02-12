# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import os
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.services.sistema_de_progressao_horizontal.criar_planilha_inicial import criar_planilha_inicial
from app.services.sistema_de_progressao_horizontal.criar_portaria import criar_portaria
from app.services.sistema_de_progressao_horizontal.criacao_portaria_sei import enviar_portaria
from app.services.sistema_de_progressao_horizontal.criar_planilha_sead import criar_planilha_sead
from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_horizontal_blueprint = Blueprint('sistema_de_progressao_horizontal', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_progressao_horizontal_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def home():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    # Renderiza a página
    return render_template("sistema_de_progressao_horizontal/home.html", nivel_acesso=nivel_acesso)

@sistema_de_progressao_horizontal_blueprint.route("/criar_planilha")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_planilha_inicial():
    cargos_extensos = [
    ("Cargo: Professor - I", 1), ("Cargo: Professor - II", 2),("Cargo: Professor - III", 3),
    ("Cargo: Professor - IV", 4), ("Cargo: Professor Assistente A", 5), ("Cargo: Professor Assistente B" , 6),
    ("Cargo: Professor Assistente C", 7), ("Cargo: Professor Assistente D", 8), ("Cargo: Agente Administrativo Educacional Técnico", 9), 
    ("Cargo: Agente Administrativo Educacional Apoio", 10)]
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_planilha.html", nivel_acesso=nivel_acesso, lista_cargos = cargos_extensos, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/planilha_inicial", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def baixar_planilha_inicial():
    funcoes_selecionadas = request.form.getlist('funcoes')  
    funcoes_selecionadas = list(map(int, funcoes_selecionadas))# Captura os índices selecionados
    data_analise_str = request.form.get("data_analise") 
    if not funcoes_selecionadas or not data_analise_str:
        flash("É preciso selecionar ao menos um cargo e digitar a data para análise.", "error")
        return redirect(url_for('sistema_de_progressao_horizontal.menu_planilha_inicial'))
    try:
        criar_planilha_inicial(funcoes_selecionadas, data_analise_str)
        flash("Planilha criada com sucesso!", "success")
    except:
        flash("Erro ao criar planilha.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_portaria():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_portaria.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/criar_portaria", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def criar_portaria_sei_word():
    sei = request.form.get("numSEI") 
    portaria = request.form.get("numPort")
    if not sei or not portaria:
        flash("É preciso inserir o processo do SEI e o número da portaria.", "error")
        return redirect(url_for('sistema_de_progressao_horizontal.menu_portaria')) 
    try:
        criar_portaria(sei, portaria)
        flash("Portaria criada com sucesso!", "success")
    except:
        flash("Erro ao criar portaria.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_envio_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_envio_portaria():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/enviar_portaria.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/enviar_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def enviar_portaria_sei():
    sei = request.form.get("numSEI") 
    portaria = request.form.get("numPort")
    if not sei or not portaria:
        flash("É preciso inserir o processo do SEI e o número da portaria.", "error")
    try:
        enviar_portaria(sei, portaria)
        flash("Portaria enviada com sucesso!", "success")
    except:
        flash("Erro ao enviar portaria.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_planilha_sead")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_planilha_sead():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_planilha_sead.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/criar_planilha_sead")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def criar_planilha_formatada_sead():
    try:
        criar_planilha_sead ()
        flash("Planilha SEAD criada com sucesso!", "success")
    except:
        flash("Erro ao criar planilha SEAD.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))