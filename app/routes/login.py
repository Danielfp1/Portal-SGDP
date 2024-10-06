from flask import Blueprint, flash, render_template, request, redirect, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.services.login import get_servidor
from app.utils.validacoes import validar_data

login_page = Blueprint('login_page', __name__)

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
    if current_user.is_authenticated:
        return redirect(url_for('home_page.home'))

    # Verifica tipo de requisição
    if request.method == "POST":
        cpf = request.form.get("cpf")
        data_nascimento = request.form.get("data_nascimento")
        nome_mae = request.form.get("nome_mae")

        # Verificar se os campos foram preenchidos
        if not cpf or not data_nascimento or not nome_mae:
            flash("Preencha todos os campos.", "error")
            return render_template("login/login.html", cpf=cpf, data_nascimento=data_nascimento, nome_mae=nome_mae) # Volta para a página de login com os campos preenchidos

        # Buscar servidor pelo CPF
        result = get_servidor(cpf)
        servidor = result["servidor"]
        if not servidor:
            flash(result["mensagem"], result["status"])
            return render_template("login/login.html", cpf=cpf, data_nascimento=data_nascimento, nome_mae=nome_mae) # Volta para a página de login com os campos preenchidos
        
        # Validar data de nascimento
        if not validar_data(data_nascimento):
            flash("Data de nascimento inválida.", "error")
            return render_template("login/login.html", cpf=cpf, data_nascimento=data_nascimento, nome_mae=nome_mae) # Volta para a página de login com os campos preenchidos

        # Verificar dados pessoais
        if servidor.data_nascimento != data_nascimento or servidor.nome_mae != nome_mae:
            flash("Dados pessoais incorretos.", "error")
            return render_template("login/login.html", cpf=cpf, data_nascimento=data_nascimento, nome_mae=nome_mae)
        
        # Realizar login do servidor
        login_user(servidor)
    
        # Redirecionar para a página protegida
        return redirect(url_for('home_page.home'))

    return render_template("login/login.html")


@login_page.route("/logout", methods=["GET"])
@login_required
def logout():
    """
    Rota para logout de usuários.
    
    - /logout (GET) - Realiza o logout do usuário e redireciona para a página de login.
    
    Returns:
        redirect: Redireciona para a página de login.
    """

    # Logout pelo Flask-Login
    logout_user()

    # Limpa as variáveis da sessão
    session.clear()

    # Redireciona para a página de login
    return redirect(url_for('login_page.login'))