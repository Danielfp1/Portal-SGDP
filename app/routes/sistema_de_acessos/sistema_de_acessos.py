# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_acessos.sistema_de_acessos import (
    get_sistemas, 
    get_niveis_acesso, 
    get_acessos_paginated, 
    conceder_acesso_to_usuario, 
    remove_acesso_from_usuario, 
    get_usuarios_by_cpf_or_nome,
    conceder_acesso_detalhado_to_usuario,
    sistema_de_acessos_detalhado_service
)
from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_acessos_blueprint = Blueprint('sistema_de_acessos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_acessos_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de acessos.

    - / (GET) - Rota para a página inicial do sistema de acessos.

    Returns:
        render_template: Template HTML da página inicial do sistema de acessos.
    """

    # Busca os parâmetros da URL
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    # Busca os dados da página
    lista_sistemas = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/crud/Sistema').json()["records"]
    niveis_acesso = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/crud/NivelAcesso').json()["records"]
    acessos_paginated = get_acessos_paginated(query, page, 10)

    # Renderiza a página
    return render_template("sistema_de_acessos/home/home.html", 
        acessos=acessos_paginated["acessos"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=acessos_paginated["pages"],
        total=acessos_paginated["total"],
        lista_sistemas=lista_sistemas,
        niveis_acesso=niveis_acesso)


@sistema_de_acessos_blueprint.route("/criar_acesso", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def home_page_criar_acesso():
    """
    Rota para conceder acesso a um usuário em um sistema.

    - / (POST) - Rota para conceder acesso a um usuário em um sistema.

    Returns:
        redirect: Redireciona para a página inicial do sistema de acessos.
    """

    # Busca os dados da requisição
    cpf = request.form.get("cpf")
    sistema_id = request.form.get("sistema")
    nivel_acesso_id = request.form.get("nivel_acesso")

    # Verifica se os dados foram informados
    if not cpf or not sistema_id or not nivel_acesso_id:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_de_acessos.home_page"))
    
    # Formata o CPF
    cpf = formatar_cpf(cpf)

    # Concede o acesso ao usuário
    result = conceder_acesso_to_usuario(cpf, sistema_id, nivel_acesso_id)

    # Exibe modal com resultado e prossegue para a página de solicitações
    flash(result["message"], result["status"])

    # Redireciona para a página inicial
    return redirect(url_for("sistema_de_acessos.home_page"))


@sistema_de_acessos_blueprint.route("/remover_acesso", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def home_page_remover_acesso():
    """
    Rota para remover o acesso de um usuário em um sistema.

    - / (POST) - Rota para remover o acesso de um usuário em um sistema.

    Returns:
        redirect: Redireciona para a página inicial do sistema de acessos.
    """

    # Busca os dados da requisição
    acesso_id = request.form.get("remocao_acesso_id")

    # Verifica se o id foi informado
    if not acesso_id:
        flash("ID do acesso não informado.", "error")
        return redirect(url_for("sistema_de_acessos.home_page"))

    # Concede o acesso ao usuário
    result = remove_acesso_from_usuario(acesso_id)

    # Exibe modal com resultado e prossegue para a página de solicitações
    flash(result["message"], result["status"])

    # Redireciona para a página inicial
    return redirect(url_for("sistema_de_acessos.home_page"))


@sistema_de_acessos_blueprint.route("/buscar_usuarios", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def home_page_criar_acessos_opcoes_api():
    """
    Rota para buscar os usuários por CPF ou nome.

    - / (POST) - Rota para buscar os usuários por CPF ou nome.

    Returns:
        jsonify: Lista de usuários.
    """

    # Busca os dados da requisição
    cpf = request.json.get("cpf")

    # Busca os usuários
    result = get_usuarios_by_cpf_or_nome(cpf)

    # Retorna a lista de usuários
    return result

@sistema_de_acessos_blueprint.route("/criar_acesso_detalhado", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def home_page_criar_acesso_detalhado():
    """
    Rota para conceder acesso detalhado (cartão) a um usuário.
    """
    # Busca os dados da requisição
    cpf = request.form.get("cpf_detalhado")
    sistema_id = request.form.get("sistema_detalhado")
    cartao_nome = request.form.get("cartao_nome")

    # Verifica se os dados foram informados
    if not cpf or not sistema_id or not cartao_nome:
        flash("Preencha todos os campos para liberar o cartão.", "error")
        return redirect(url_for("sistema_de_acessos.home_page"))
    
    # Formata o CPF
    cpf = formatar_cpf(cpf)

    # Concede o acesso detalhado
    result = conceder_acesso_detalhado_to_usuario(cpf, sistema_id, cartao_nome)

    # Exibe resultado
    flash(result["message"], result["status"])

    return redirect(url_for("sistema_de_acessos.home_page"))


@sistema_de_acessos_blueprint.route("/sistema_de_acessos_detalhado", methods=["POST", "GET", "PUT"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def sistema_de_acessos_detalhado():
    """
    Rota para conceder acesso detalhado (cartão) a um usuário. Concede, também, acesso ao sistema caso não possua
    """
    # Busca os dados da requisição
    request_type = request.method
    request_data = request.get_json() if request_type != "GET" else None
    request_data = request_data.get("dados_requisicao") if request_type != "GET" else None
    cpf_servidor = request_data.get("cpf_servidor") if request_type != "GET" else None
    sistema_id = request_data.get("sistema_id") if request_type != "GET" else request.args.get("sistema_id")
    sistema_nome = request_data.get("sistema_nome") if request_type != "GET" else None
    cartao_id = request_data.get("cartao_id") if request_type != "GET" else None
    permissao = request_data.get("permissao") if request_type != "GET" else None

    # Formata o CPF
    cpf_servidor = formatar_cpf(cpf_servidor) if request_type != "GET" else None

    # Verifica se os dados foram informados
    if (request_type != "GET" and (not cpf_servidor or not sistema_id or not cartao_id or not sistema_nome)) or (request_type == "GET" and not sistema_id):
        flash("Preencha todos os campos.", "error")
        return {"redirect_url": url_for("sistema_de_acessos.home_page")}, 400
    


    # Concede o acesso detalhado
    response = sistema_de_acessos_detalhado_service(cpf_servidor=cpf_servidor, sistema_id=sistema_id, sistema_nome=sistema_nome, cartao_id=cartao_id, permissao=permissao, request_type=request_type)

    if request_type == "GET":
        return response, 200

    # Exibe resultado
    flash(response["message"], response["status"])
    return {"redirect_url": url_for("sistema_de_acessos.home_page")}, 200