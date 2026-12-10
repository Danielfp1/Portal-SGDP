# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import logging
import os
import traceback
from flask import Blueprint, flash, jsonify, render_template, request, redirect, session, url_for, session

# Imports locais
from app.config.requests import requests_session
from app.utils.acessos_utils import save_user_data
from app.utils.acessos_utils import is_authenticated, login_requerido

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

login_page = Blueprint('login_page', __name__)

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

@login_page.route("/login", methods=["GET", "POST"])
def login():
    """
    Rota para login de usuários.

    - /login (GET) - Renderiza a página de login.
    - /login (POST) - Verifica se o servidor existe e se os dados pessoais estão corretos para autenticar o usuário e redirecionar para a página protegida.

    Returns:
        render_template: Template HTML de login.
        redirect: Redireciona para a página protegida.
    """

    # Verificar se o usuário já está autenticado
    if session.get("jwt") and session.get("usuario") and session.get("servidor") and session.get("acessos"):
        return redirect(url_for('home_page.home'))
    
    # Limpa as variáveis de sessão
    session["sistema_atual"] = "Portal SGDP"
    session["nivel_acesso_atual"] = None

    # Verifica tipo de requisição
    if request.method == "POST":
        cpf = request.form.get("cpf")
        senha = request.form.get("senha")

        # Verificar se os campos foram preenchidos
        if not cpf or not senha:
            flash("Preencha todos os campos.", "error")
            return render_template("base/login/login.html", cpf=cpf) # Volta para a página de login com os campos preenchidos

        # Verifica se o usuário possui acesso à pasta Z
        if not os.path.exists(r"Z:\SUPGDP"):
            flash("Verifique seu acesso à pasta Z.", "error")
            return render_template("base/login/login.html")

        try:

            # Autentica o usuário
            response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao', json={"username": cpf, "password": senha}, headers={"Content-Type": "application/json"})
            data = response.json()

            # Verificar se houve erro na autenticação
            if data["status"] == "error":
                flash(data["message"], data["status"])
                return render_template("base/login/login.html", cpf=cpf) # Volta para a página de login com os campos preenchidos
            
        except Exception as e:

            # Log de erro e volta para a página de login
            flash("Erro durante processo de autenticação.", "error")
            logging.error('Erro durante processo de autenticação: ' + str(e) + '\n' + traceback.format_exc())
            return redirect(url_for('login_page.login'))
        
        # Realiza login do servidor
        session["jwt"] = data["jwt"]
        session["usuario"] = data["usuario"]
        session["servidor"] = data["servidor"]
        session["acessos"] = data["acessos"]
        session["modulacao"] = data["modulacao"]
        session["modulacoes_ativas"] = data["modulacoes_ativas"]
        session["versao_portal"] = data["versao_portal"]
        session.pop("cartoes_permitidos", None)
        requests_session.headers.update({"Authorization": f'Bearer {session["jwt"]}'})

        # Redireciona para a página inicial protegida
        return redirect(url_for('home_page.home'))

    # Renderiza a página de login
    return render_template("base/login/login.html")


@login_page.route("/logout", methods=["GET"])
@login_requerido()
def logout():
    """
    Rota para logout de usuários.
    
    - /logout (GET) - Realiza o logout do usuário e redireciona para a página de login.
    
    Returns:
        redirect: Redireciona para a página de login.
    """

    # Limpa as variáveis da sessão
    session.clear()

    # Redireciona para a página de login
    return redirect(url_for('login_page.login'))


@login_page.route("/cadastro", methods=["POST"])
def cadastro():
    """
    Rota para cadastro de usuários.
    
    - /cadastro (POST) - Verifica se os dados pessoais estão corretos para cadastrar o usuário.
    
    Returns:
        redirect: Redireciona para a página de login.
    """

    # Pega os dados do formulário
    cpf = request.form.get("cpf-cadastro")
    senha = request.form.get("senha-cadastro")
    confirmacao = request.form.get("senha-confirmacao")

    # Verificar se os campos foram preenchidos
    if not cpf or not senha or not confirmacao:
        flash("Preencha todos os campos.", "error")
        return render_template("base/login/login.html", cpf_cadastro=cpf)
    
    # Verificar se as senhas são iguais
    if senha != confirmacao:
        flash("As senhas não são iguais.", "error")
        return render_template("base/login/login.html", cpf_cadastro=cpf)
    
    try:

        # Requisição para cadastrar o usuário
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/cadastro', json={"cpf": cpf, "senha": senha, "confirmacao": confirmacao})

        # Verificar a resposta da requisição
        data = response.json()
        flash(data["message"], data["status"])
        return render_template("base/login/login.html", cpf_cadastro=cpf)

    except:

        # Mensagem de erro
        flash("Erro ao cadastrar usuário.", "error")
        return render_template("base/login/login.html", cpf_cadastro=cpf)


@login_page.route("/alterar_senha", methods=["POST"])
@login_requerido()
def alterar_senha():
    """
    Rota para alteração de senha de usuários.
    
    - /alterar_senha (POST) - Verifica se os dados pessoais estão corretos para alterar a senha do usuário.
    
    Returns:
        redirect: Redireciona para a página de login.
    """

    # Pega os dados do formulário
    senha_atual = request.form.get("senha-atual")
    nova_senha = request.form.get("nova-senha")
    confirmacao = request.form.get("senha-confirmacao")

    # Verificar se os campos foram preenchidos
    if not senha_atual or not nova_senha or not confirmacao:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for('home_page.home'))
    
    # Verificar se as senhas são iguais
    if not nova_senha == confirmacao:
        flash("As senhas não são iguais.", "error")
        return redirect(url_for('home_page.home'))
    
    try:

        # Requisição para alterar a senha do usuário
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/alterar_senha', json={"usuario_id": session["usuario"]["id"],"senha_atual": senha_atual, "nova_senha": nova_senha, "confirmacao": confirmacao})
    
        # Mensagem de sucesso ou erro e redirecionamento para a página inicial
        data = response.json()
        flash(data["message"], data["status"])
        return redirect(url_for('login_page.login'))

    except:

        # Mensagem de erro
        flash("Erro ao alterar senha.", "error")
        return redirect(url_for('login_page.login'))


@login_page.route("/set_login", methods=["POST"])
def set_login():
    """
    Rota para salvar o login dos sistemas na sessão do usuário.

    Parâmetros esperados:
    - sistema: str (Expresso, Goias360, Modulacao, SEI, SGG)
    - usuario: str
    - senha: str
    """

    # Verifica se o usuário está autenticado
    if not is_authenticated:
        return jsonify({"status": "error", "message": "Usuário não autenticado."})

    # Pega o login e a senha enviados do body
    json = request.get_json()
    sistema = json["sistema"]
    usuario = json["usuario"]
    senha = json["senha"]

    # Verifica se o sistema é válido
    if sistema not in ["Expresso", "Goias360", "Modulacao", "SEI", "SGG"]:
        return jsonify({"status": "error", "message": "Sistema inválido."})
    
    # Verifica se o login e a senha são válidos
    if not usuario or not senha:
        return jsonify({"status": "error", "message": "Usuário e senha não podem ser vazios."})

    # Salva os dados do usuário no ambiente
    os.environ[f"usuario_{sistema}"] = usuario
    os.environ[f"senha_{sistema}"] = senha

    # Salva os dados salvos pelo usuário em tmp/.user
    save_user_data()

    # Retorna uma resposta de sucesso
    return jsonify({"status": "success", "message": "Login salvo com sucesso."})


@login_page.route("/get_login/<sistema>")
def get_login(sistema: str):
    """
    Rota para pegar o login do Expresso na sessão do usuário.

    Parâmetros esperados:
    - sistema: str (Expresso, Goiás 360, Modulacao, SEI)
    """

    # Verifica se o usuário está autenticado
    if not is_authenticated:
        return jsonify({"status": "error", "message": "Usuário não autenticado."})

    # Verifica se o sistema é válido
    if sistema not in ["Expresso", "Goias360", "Modulacao", "SEI", "SGG"]:
        return jsonify({"status": "error", "message": "Sistema inválido."})
    
    # Pega o login e a senha da sessão
    usuario = os.getenv(f"usuario_{sistema}", "")
    senha = os.getenv(f"senha_{sistema}", "")

    # Verifica se o login e a senha são válidos
    if not usuario or not senha:
        return jsonify({"status": "error", "message": "Usuário e senha não podem ser vazios."})

    # Retorna o login e a senha
    return jsonify({"status": "success", "usuario": usuario, "senha": senha})


@login_page.route("/limpar_sessao", methods=["GET"])
@login_requerido()
def limparSessao():
    """
    Rota para limpar a sessão do usuário.
    
    - /limpar_sessao (GET) - Limpa a sessão do usuário.
    """

    # Limpa as variáveis da sessão
    session.clear()
