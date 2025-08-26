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
from app.services.sistema_de_declaracoes_da_suponto.sistema_de_declaracoes_da_suponto import *

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_declaracoes_da_suponto_blueprint = Blueprint('sistema_de_declaracoes_da_suponto', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_declaracoes_da_suponto_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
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
    status = request.args.get("status", default="Aguardando inserção no SEI")

    try:

        # Busca os processos
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/get_home_page_data", json={"status": status, "query": query, "page": page, "per_page": 15})
        json = response.json()

        # Verifica se a requisição foi bem sucedida
        if json["status"] == "error":
            logging.error(f"Não foi possível acessar a página: {json['message']} - {json['traceback']}")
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
        status=status,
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
    nome_servidor = request.form.get("nome_nova_declaracao")

    # Verifica se os dados foram informados
    if not data_autuacao or not numero_processo or not cpf or not email or not nome_servidor:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page"))

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/criar_declaracao", json={"data_autuacao": data_autuacao, "numero_processo": numero_processo, "cpf": cpf, "email": email, "nome_servidor": nome_servidor})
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
    

@sistema_de_declaracoes_da_suponto_blueprint.route("/inserir_declaracao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_inserir_declaracao():
    """
    Rota para inserir uma declaração.

    - / (POST) - Rota para inserir uma declaração.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Declarações da SUPONTO.
    """
    # Busca os dados da requisição
    id = request.json.get("declaracao_id")
    numero_processo = request.json.get("numero_processo")
    cpf_servidor = request.json.get("cpf_servidor")
    nome_servidor = request.json.get("nome_servidor")
    email = request.json.get("email")
    nao_possui_vinculos_temporarios_com_seduc = request.json.get("nao_possui_vinculos_temporarios_com_seduc")
    periodos = request.json.get("periodos")

    # Verifica se os dados foram informados
    if not numero_processo or not cpf_servidor or not email or not nome_servidor:
        return jsonify({"status": "error", "message": "Preencha todos os campos."})

    if not nao_possui_vinculos_temporarios_com_seduc and not periodos:
        return jsonify({"status": "error", "message": "Preencha os períodos."})
        
    try:

        # Apenas envia um e-mail notificando que não possui vínculos
        if nao_possui_vinculos_temporarios_com_seduc:
            enviar_email_service(id, numero_processo, "Declaração", "Não possui vínculo temporário com a SEDUC.", email)
            registrar_log("info", f"Concluiu a declaração {id} no Sistema de Declarações da SUPONTO.")
            return {"status": "success", "message": "Declaração concluída com sucesso."}, 200

        # Envia a requisição
        inserir_declaracao_service(id, numero_processo, cpf_servidor, email, nome_servidor, periodos)
        registrar_log("info", f"Concluiu a declaração {id} no Sistema de Declarações da SUPONTO.")
        return {"status": "success", "message": "Declaração inserida no bloco."}, 200

    except Exception as e:
        
        # Retorna mensagem de erro
        logging.error('Erro ao inserir a declaração: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao inserir a declaração."}, 500


@sistema_de_declaracoes_da_suponto_blueprint.route("/concluir_declaracao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_concluir_declaracao():
    """
    Rota para concluir uma declaração.

    - / (POST) - Rota para concluir uma declaração.

    Returns:
        redirect: Redireciona para a página inicial do Sistema de Declarações da SUPONTO.
    """

    # Busca os dados da requisição
    declaracao_id = request.form.get("declaracao_id_conclusao")

    # Verifica se os dados foram informados
    if not declaracao_id:
        return jsonify({"status": "error", "message": "Preencha todos os campos."})

    try:

        # Envia a requisição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/alterar_situacao", json={"declaracao_id": declaracao_id, "situacao": "Concluído"})
        json = response.json()

        # Registra o log quando a requisição é bem sucedida
        if json["status"] == "success":
            registrar_log("info", f"Concluiu a declaração {declaracao_id} no Sistema de Declarações da SUPONTO.")
            
        # Exibe a mensagem de status e redireciona para a página inicial
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))

    except Exception as e:
        
        # Exibe a mensagem de status e redireciona para a página inicial
        logging.error('Erro ao concluir a declaração: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_declaracoes_da_suponto.home_page", **request.args))
    

@sistema_de_declaracoes_da_suponto_blueprint.route("/buscar_periodos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_buscar_periodos():
    """
    Rota para buscar os períodos de uma declaração.

    - / (POST) - Rota para buscar os períodos de uma declaração.

    Returns:
        jsonify: Retorna os períodos de uma declaração.
    """
    
    # Busca os dados da requisição
    cpf_servidor = request.json.get("cpf_servidor")
    if not cpf_servidor:
        return jsonify({"status": "error", "message": "Preencha todos os campos."})

    # Chama o serviço para buscar os períodos
    return buscar_periodos_service(cpf_servidor)


@sistema_de_declaracoes_da_suponto_blueprint.route("/verificar_declaracao/<cpf>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Declarações da SUPONTO", descricao_nivel_minimo="Usuário")
def home_page_verificar_declaracao(cpf):
    """
    Rota para verificar se já existe alguma declaração registrada para o CPF informado.

    - /verificar_declaracao/<cpf> (GET)
    """
    try:
        # Faz a requisição pra API interna
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/verificar_declaracao/{cpf}"
        )
        json = response.json()

        return jsonify(json)
    except Exception as e:
        logging.error(f"Erro ao verificar declaração: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro ao verificar declaração."}), 500
