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

sistema_de_declaracoes_da_suponto_blueprint = Blueprint('sistema_de_declaracoes_da_suponto', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_declaracoes_da_suponto_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Declarações da SUPONTO.

    - / (GET) - Rota para a página inicial do Sistema de Declarações da SUPONTO.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Declarações da SUPONTO.
    """

    # Busca os parâmetros da URL
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    try:

        # Busca os processos
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/get_home_page_data", json={"query": query, "page": page, "per_page": 15})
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
    return render_template("sistema_de_declaracoes_da_suponto/home/home.html",
        hide_btn_voltar=True,
        page=page,
        query=query,
        declaracoes=json["declaracoes"]["items"],
        pages=json["declaracoes"]["pages"],
        total=json["declaracoes"]["total"])


@sistema_de_declaracoes_da_suponto_blueprint.route("/criar_declaracao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_criar_declaracao():
    """
    Rota para criar uma declaração.

    - / (POST) - Rota para criar uma declaração.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Declarações da SUPONTO.
    """

    # Busca os dados da requisição
    data_autuacao = request.form.get("data_nova_declaracao")
    numero_processo = request.form.get("numero_nova_declaracao")
    cpf = request.form.get("cpf_nova_declaracao")
    email = request.form.get("email_nova_declaracao")

    # Verifica se os dados foram informados
    if not data_autuacao or not numero_processo or not cpf or not email or not cpf:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/criar_declaracao", json={"data_autuacao": data_autuacao, "numero_processo": numero_processo, "cpf": cpf, "email": email})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", "Criou uma declaração no Sistema de Declarações da SUPONTO.")

        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao criar declaração.", "error")
        logging.error('Erro ao criar a declaração: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))


@sistema_de_declaracoes_da_suponto_blueprint.route("/marcar_declaracao_como_excluido", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_marcar_declaracao_como_excluido():
    """
    Rota para marcar uma declaração como excluída no banco.

    - / (POST) - Rota para marcar uma declaração como excluída no banco.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Declarações da SUPONTO.
    """

    # Busca os dados da requisição
    declaracao_id = request.form.get("declaracao_id_remocao")

    # Verifica se os dados foram informados
    if not declaracao_id:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/marcar_como_excluido", json={"declaracao_id": declaracao_id})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", f"Excluiu a declaração {declaracao_id} no Sistema de Declarações da SUPONTO.")
        
        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar declarações e exibe mensagem de erro
        flash("Erro ao excluir a declaração.", "error")
        logging.error('Erro ao excluir a declaração: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))