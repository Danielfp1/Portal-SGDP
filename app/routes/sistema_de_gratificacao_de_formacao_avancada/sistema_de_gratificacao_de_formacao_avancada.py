# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import os
from flask import Blueprint, render_template, jsonify, request

# Imports locais
from app.config.requests import requests_session
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_gratificacao_de_formacao_avancada_blueprint = Blueprint('sistema_de_gratificacao_de_formacao_avancada', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Gratificação de Formação Avançada")

    return render_template("sistema_de_gratificacao_de_formacao_avancada/menu/menu.html", nivel_acesso=nivel_acesso)


@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/consultar_processos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def consultar_processos_page():
    """
    Página de cadastrar processos.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos', headers={"Content-Type": "application/json"})
    data = response.json()
    
    return render_template("sistema_de_gratificacao_de_formacao_avancada/consultar_processos/consultar_processos.html", processos = response.json())


@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/buscar_dados_servidor/<string:cpf>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def buscar_dados_servidor(cpf):
    """
    Busca os dados do servidor pelo CPF.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_servidor/{cpf}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/buscar_dados_processo/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def buscar_dados_processo(id):
    """
    Busca os dados do processo de acordo com o ID
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_processo/{id}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data


@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/cadastrar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def cadastrar_processo():
    """
    Cadastra um processo.
    """
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/cadastrar_processo', headers={"Content-Type": "application/json"}, json=request.json)
    data = response.json()

    return data 

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/editar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def editar_processo():
    """
    Edita os dados de um processo e registra o log.
    """
    dados = request.json
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/editar_processo', headers={"Content-Type": "application/json"}, json=dados)
    data = response.json()

    if(data['status'] == "success"):
        registrar_log("info", f'Fez a alteração no processo de Id: {dados['id']}.')

    return data

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/excluir_processo", methods=['DELETE'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def excluir_processo():
    """
    Exclui um processo e registra o log
    """
    dados = request.json
    response = requests_session.delete(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/excluir_processo', headers={"Content-Type": "application/json"}, json=dados)
    data = response.json()

    if(data['status'] == "success"):
        registrar_log("info", f'Fez a exclusão de um processo com número: {dados['processo']}.')

    return data

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/analisar_processos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def analisar_processos_page():
    """
    Renderiza a página onde faz a análise dos processos cadastrados pela GEVAN
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos_analise', headers={"Content-Type": "application/json"})
    data = response.json()

    return render_template("sistema_de_gratificacao_de_formacao_avancada/analisar_processos/analisar_processos.html", processos=data)

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/automatizar_gevan")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def automatizar_gevan_page():
    """
    Renderiza a página de automação dos usuários da GEVAN
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos_automatizar_gevan', headers={"Content-Type": "application/json"})
    data = response.json()
    
    return render_template("sistema_de_gratificacao_de_formacao_avancada/automatizar_gevan/automatizar_gevan.html", processos=data)

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/enviar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def enviar_processo():
    """
    Altera o status do processo para "enviado para análise"
    """
    dados = request.json
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/enviar_processo', headers={"Content-Type": "application/json"}, json=dados)
    data = response.json()

    if(data['status'] == "success"):
        registrar_log("info", f'O processo de ID {dados['id']} foi encaminhado para análise.')

    return data