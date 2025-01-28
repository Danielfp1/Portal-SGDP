# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_cadastro_de_processos_blueprint = Blueprint('sistema_de_cadastro_de_processos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_cadastro_de_processos_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Cadastro de Processos.

    - / (GET) - Rota para a página inicial do Sistema de Cadastro de Processos.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Cadastro de Processos.
    """

    # Busca os parâmetros da URL
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    try:

        # Busca os dados da página
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/processos_paginated_by_unidade", 
                                         json={"query": query, 
                                               "page": page, 
                                               "per_page": 10,
                                               "servidor_id": session["servidor"]["id"]})
        json = response.json()

        # Verifica se a requisição foi bem sucedida
        if json["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {json['message']} - {json['traceback']}")
            flash(json["message"], json["status"])
            return redirect(url_for("home_page.home", **request.args))

    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao acessar a página de processos.", "error")
        logging.error('Erro ao criar a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("home_page.home", **request.args))
    
    # Renderiza a página
    return render_template("sistema_de_cadastro_de_processos/home/home.html", 
        processos=json["data"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=json["pages"],
        total=json["total"],
        sistemas=[],
        niveis_acesso=[])


# @sistema_de_cadastro_de_processos_blueprint.route("/criar_acesso", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
# def home_page_criar_acesso():
#     """
#     Rota para conceder acesso a um usuário em um sistema.

#     - / (POST) - Rota para conceder acesso a um usuário em um sistema.

#     Returns:
#         redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
#     """

#     # Busca os dados da requisição
#     cpf = request.form.get("cpf")
#     sistema_id = request.form.get("sistema")
#     nivel_acesso_id = request.form.get("nivel_acesso")

#     # Verifica se os dados foram informados
#     if not cpf or not sistema_id or not nivel_acesso_id:
#         flash("Preencha todos os campos.", "error")
#         return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))
    
#     # Formata o CPF
#     cpf = formatar_cpf(cpf)

#     # Concede o acesso ao usuário
#     result = conceder_acesso_to_usuario(cpf, sistema_id, nivel_acesso_id)

#     # Exibe modal com resultado e prossegue para a página de solicitações
#     flash(result["message"], result["status"])

#     # Redireciona para a página inicial
#     return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))


# @sistema_de_cadastro_de_processos_blueprint.route("/remover_acesso", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
# def home_page_remover_acesso():
#     """
#     Rota para remover o acesso de um usuário em um sistema.

#     - / (POST) - Rota para remover o acesso de um usuário em um sistema.

#     Returns:
#         redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
#     """

#     # Busca os dados da requisição
#     acesso_id = request.form.get("remocao_acesso_id")

#     # Verifica se o id foi informado
#     if not acesso_id:
#         flash("ID do acesso não informado.", "error")
#         return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

#     # Concede o acesso ao usuário
#     result = remove_acesso_from_usuario(acesso_id)

#     # Exibe modal com resultado e prossegue para a página de solicitações
#     flash(result["message"], result["status"])

#     # Redireciona para a página inicial
#     return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))


# @sistema_de_cadastro_de_processos_blueprint.route("/buscar_usuarios", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
# def home_page_criar_acessos_opcoes_api():
#     """
#     Rota para buscar os usuários por CPF ou nome.

#     - / (POST) - Rota para buscar os usuários por CPF ou nome.

#     Returns:
#         jsonify: Lista de usuários.
#     """

#     # Busca os dados da requisição
#     cpf = request.json.get("cpf")

#     # Busca os usuários
#     result = get_usuarios_by_cpf_or_nome(cpf)

#     # Retorna a lista de usuários
#     return result