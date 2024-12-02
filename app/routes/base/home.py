# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template
from flask_login import login_required, current_user

# Imports locais
from app.utils.formatacoes_utils import formatar_nome_sistema

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

home_page = Blueprint('home_page', __name__)

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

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
    return render_template("base/home/home.html", sistemas=sistemas)