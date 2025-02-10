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

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_planilha.html", nivel_acesso=nivel_acesso, lista_cargos = cargos_extensos)

@sistema_de_progressao_horizontal_blueprint.route("/planilha_inicial", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def baixar_planilha_inicial():
    funcoes_selecionadas = request.form.getlist('funcoes')  
    funcoes_selecionadas = list(map(int, funcoes_selecionadas))# Captura os índices selecionados
    try:
        criar_planilha_inicial(funcoes_selecionadas)
        flash("Planilha criada com sucesso!", "success")
    except:
        flash("Erro ao criar planilha.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/criar_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def criar_portaria_sei_word():
    try:
        criar_portaria('202500006020036', '0659')
        flash("Portaria criada com sucesso!", "success")
    except:
        flash("Erro ao criar portaria.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/enviar_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def enviar_portaria_sei():
    try:
        enviar_portaria('202500006023134', '0722')
        flash("Portaria enviada com sucesso!", "success")
    except:
        flash("Erro ao enviar portaria.", "error")
    
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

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