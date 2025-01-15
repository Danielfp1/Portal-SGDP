# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from functools import wraps

# Imports de terceiros
from flask import flash, redirect, session, url_for

# Imports locais
from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
from app.config.requests import requests_session

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def login_requerido():
    """
    Decorator para verificar se o usuário está logado.

    Returns:
        function: Função decorada.
    """

    def decorator(f):

        @wraps(f)
        def decorated_function(*args, **kwargs):

            # Verifica se o usuário está logado
            if not session.get("jwt") or not session.get("usuario") or not session.get("servidor") or not session.get("acessos"):
                flash("Faça login para acessar a página.", "error")
                return redirect(url_for('login_page.login'))

            # Atualiza o token de autenticação no header
            requests_session.headers.update({"Authorization": f'Bearer {session["jwt"]}'})

            return f(*args, **kwargs)

        return decorated_function
    
    return decorator


def is_authenticated():
    """
    Verifica se o usuário está autenticado.

    Returns:
        bool: True se o usuário estiver autenticado, False caso contrário.
    """

    # Verifica se o usuário está logado
    if not session.get("jwt") or not session.get("usuario") or not session.get("servidor") or not session.get("acessos"):
        return False

    return True


def acesso_requerido(sistema: str, descricao_nivel_minimo: str):
    """
    Decorator para verificar se o usuário possui acesso ao sistema.

    Args:
        sistema (str): Nome do sistema.
        descricao_nivel_minimo (str): Nível de acesso mínimo.
    
    Returns:
        function: Função decorada.
    """

    def decorator(f):

        @wraps(f)
        def decorated_function(*args, **kwargs):

            # Busca o usuário logado
            acessos = session["acessos"]

            # Busca o nível de acesso mínimo no banco de dados
            try:
                nivel = NivelAcesso.query.filter(NivelAcesso.descricao == descricao_nivel_minimo).first()
            except:
                flash("Erro ao buscar nível de acesso.", "error")
                return redirect(url_for('home_page.home'))

            # Verifica se o nível de acesso mínimo foi encontrado
            if not nivel:
                flash(f"Nível de acesso não encontrado: {descricao_nivel_minimo}.", "error")
                return redirect(url_for('home_page.home'))

            # Verifica se o usuário possui permissões suficientes para acessar o sistema
            for acesso in acessos:
                if acesso["sistema"]["nome"] == sistema and acesso["nivel_acesso"]["id"] >= nivel.id:
                    return f(*args, **kwargs)

            # Mensagem de erro
            flash(f"Usuário não possui os acessos necessários para acessar o sistema: {sistema} - {nivel.nivel}.", "error")
            return redirect(url_for('home_page.home'))

        return decorated_function
    
    return decorator


def get_nivel_acesso_usuario(sistema: str) -> int:
    """
    Retorna o nível de acesso do usuário em um sistema.

    Args:
        sistema (str): Nome do sistema a ser pesquisado.

    Returns:
        int: Nível de acesso do usuário ou 0 caso não encontre.
    """

    # Busca o nível de acesso do usuário
    for acesso in session["acessos"]:
        if acesso["sistema"]["nome"] == sistema:
            return acesso["nivel_acesso"]["nivel"]
        
    # Retorna 0 caso não encontre o nível de acesso
    return 0