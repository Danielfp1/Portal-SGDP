from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.utils.formatacoes_utils import formatar_nome_sistema

home_page = Blueprint('home_page', __name__)

@home_page.route("/home")
@login_required
def home():
    """
    Página inicial protegida que só pode ser acessada por usuários autenticados.
    """

    # Verifica os acessos do usuário
    acessos = current_user.acessos

    # Lista de sistemas que o usuário tem acesso
    sistemas = [{"nome": acesso.sistema.nome, "url": formatar_nome_sistema(acesso.sistema.nome)} for acesso in acessos]
    
    # Renderiza a página inicial
    return render_template("home/home.html", sistemas=sistemas)