# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template, request, session
from flask_login import login_required, current_user

# Imports locais
from app.utils.formatacoes_utils import formatar_nome_sistema

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

acessos_page = Blueprint('acessos_page', __name__)

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

@acessos_page.route("/set_login_expresso", methods=["POST"])
@login_required
def set_login_expresso():
    """
    Rota para salvar o login do Expresso na sessão do usuário.
    """

    # Pega o login e a senha enviados
    usuario = request.form["usuario"]
    senha = request.form["senha"]

    # Salva o login e a senha na sessão
    session["usuario_expresso"] = usuario
    session["senha_expresso"] = senha

    # Retorna uma resposta de sucesso
    return {"status": "success"}


@acessos_page.route("/set_login_goias_360", methods=["POST"])
@login_required
def set_login_goias_360():
    """
    Rota para salvar o login do Goiás 360 na sessão do usuário.
    """

    # Pega o login e a senha enviados
    usuario = request.form["usuario"]
    senha = request.form["senha"]

    # Salva o login e a senha na sessão
    session["usuario_goias_360"] = usuario
    session["senha_goias_360"] = senha

    # Retorna uma resposta de sucesso
    return {"status": "success"}


@acessos_page.route("/set_login_modulacao", methods=["POST"])
@login_required
def set_login_modulacao():
    """
    Rota para salvar o login da modulacao na sessão do usuário.
    """

    # Pega o login e a senha enviados
    usuario = request.form["usuario"]
    senha = request.form["senha"]

    # Salva o login e a senha na sessão
    session["usuario_modulacao"] = usuario
    session["senha_modulacao"] = senha

    # Retorna uma resposta de sucesso
    return {"status": "success"}
    

@acessos_page.route("/set_login_sei", methods=["POST"])
@login_required
def set_login_sei():
    """
    Rota para salvar o login do SEI na sessão do usuário.
    """

    # Pega o login e a senha enviados
    usuario = request.form["usuario"]
    senha = request.form["senha"]

    # Salva o login e a senha na sessão
    session["usuario_sei"] = usuario
    session["senha_sei"] = senha

    # Retorna uma resposta de sucesso
    return {"status": "success"}


@acessos_page.route("/get_login_expresso", methods=["GET"])
@login_required
def get_login_expresso():
    """
    Rota para pegar o login do Expresso da sessão do usuário.
    """

    # Pega o login e a senha da sessão
    usuario = session.get("usuario_expresso", "")
    senha = session.get("senha_expresso", "")

    # Retorna o login e a senha
    return {"usuario": usuario, "senha": senha}


@acessos_page.route("/get_login_goias_360", methods=["GET"])
@login_required
def get_login_goias_360():
    """
    Rota para pegar o login do Goiás 360 da sessão do usuário.
    """

    # Pega o login e a senha da sessão
    usuario = session.get("usuario_goias_360", "")
    senha = session.get("senha_goias_360", "")

    # Retorna o login e a senha
    return {"usuario": usuario, "senha": senha}


@acessos_page.route("/get_login_modulacao", methods=["GET"])
@login_required
def get_login_modulacao():
    """
    Rota para pegar o login da modulação da sessão do usuário.
    """

    # Pega o login e a senha da sessão
    usuario = session.get("usuario_modulacao", "")
    senha = session.get("senha_modulacao", "")

    # Retorna o login e a senha
    return {"usuario": usuario, "senha": senha}


@acessos_page.route("/get_login_sei", methods=["GET"])
@login_required
def get_login_sei():
    """
    Rota para pegar o login do SEI da sessão do usuário.
    """

    # Pega o login e a senha da sessão
    usuario = session.get("usuario_sei", "")
    senha = session.get("senha_sei", "")

    # Retorna o login e a senha
    return {"usuario": usuario, "senha": senha}