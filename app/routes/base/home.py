# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, render_template, session

# Imports locais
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

    # Verifica os acessos do usuário
    acessos = session["acessos"]

    # Lista de sistemas que o usuário tem acesso
    sistemas = [{"nome": acesso["sistema"]["nome"], 
                 "url": formatar_nome_sistema(acesso["sistema"]["nome"])} 
                    for acesso in acessos 
                        if acesso["sistema"]["desktop"] 
                        and acesso["sistema"]["nome"] not in ["Sistema de Acessos", "Sistema de Atualização do Banco"]
                        and (not acesso["sistema"]["desenvolvimento"] or acesso["sistema"]["desenvolvimento"] == eval(os.getenv("MOSTRAR_SISTEMAS_EM_DESENVOLVIMENTO")))]
    
    # Limpa as variáveis de sessão
    session["sistema_atual"] = "Portal SGDP"
    session["nivel_acesso_atual"] = None

    # Verifica se o sistema do usuário está atualizado
    atualizar_sistema()

    # Renderiza a página inicial
    return render_template("base/home/home.html", sistemas=sistemas)