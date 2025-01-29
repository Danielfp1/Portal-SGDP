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

        # Busca os processos
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_home_page_data", 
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
        processos=json["processos"]["items"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=json["processos"]["pages"],
        total=json["processos"]["total"],
        assuntos=json["assuntos"])


@sistema_de_cadastro_de_processos_blueprint.route("/criar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_processo():
    """
    Rota para criar um processo no banco.

    - / (POST) - Rota para criar um processo no banco.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
    """

    # Busca os dados da requisição
    data_autuacao = request.form.get("data_novo_processo")
    assunto_id = request.form.get("assunto_novo_processo")
    numero_processo = request.form.get("numero_novo_processo")
    cpf = request.form.get("cpf_novo_processo")
    servidor_externo = int(request.form.get("servidor_externo_novo_processo", 0))
    observacao = request.form.get("observacao_novo_processo")

    # Verifica se os dados foram informados
    if not data_autuacao or not assunto_id or not numero_processo:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/create_processo", json={"data_autuacao": data_autuacao, "assunto_id": assunto_id, "numero_processo": numero_processo, "cpf": cpf, "servidor_externo": servidor_externo, "observacao": observacao,})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", "Criou um processo no Sistema de Criação de processos.")

        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao criar processo.", "error")
        logging.error('Erro ao criar a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))


@sistema_de_cadastro_de_processos_blueprint.route("/marcar_processo_como_excluido", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_marcar_processo_como_excluido():
    """
    Rota para marcar um processo como excluído no banco.

    - / (POST) - Rota para marcar um processo como excluído no banco.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Cadastro de Processos.
    """

    # Busca os dados da requisição
    processo_id = request.form.get("processo_id_remocao")

    # Verifica se os dados foram informados
    if not processo_id:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/marcar_como_excluido", json={"processo_id": processo_id})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", f"Excluiu o processo {processo_id} no Sistema de Cadastro de Processos.")
        
        # Exibe a mensagem de status e redireciona para a página inicial
        flash(json["message"], json["status"])
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:

        # Volta para a página de criar solicitações e exibe mensagem de erro
        flash("Erro ao excluir processo.", "error")
        logging.error('Erro ao excluir a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))