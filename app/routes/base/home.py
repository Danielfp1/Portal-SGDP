# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, flash, render_template, session

# Imports locais
from app.config.requests import requests_session
from app.utils.formatacoes_utils import formatar_nome_sistema
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import atualizar_sistema

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

home_page = Blueprint('home_page', __name__)

# =================================================================================================================================================================
# Rotas
# =================================================================================================================================================================

@home_page.route("/home")
@login_requerido()
def home():
    """
    Página inicial protegida que só pode ser acessada por usuários autenticados.
    """

    # Limpa as variáveis de sessão
    session["sistema_atual"] = "Portal SGDP"
    session["nivel_acesso_atual"] = None

    # Verifica se o sistema do usuário está atualizado
    atualizar_sistema()

    # Busca na API os calendários do mês da folha e da modulação; se falhar, a página abre com os prazos em branco
    try:
        calendarios = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_referencias/buscar_calendarios").json()
    except Exception as e:
        logging.error(f"Erro ao buscar os calendários da página inicial: {e}\n{traceback.format_exc()}")
        calendarios = {"status": "error", "message": "Não foi possível carregar os calendários da folha e da modulação."}

    if calendarios["status"] == "error":
        flash(calendarios["message"], "error")

    # Renderiza a página inicial
    return render_template("base/home/home.html", calendarios=calendarios)