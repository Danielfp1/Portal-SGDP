# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import importlib
from functools import wraps, lru_cache
import logging
import os
import traceback
import subprocess

# Imports de terceiros
from flask import flash, redirect, request, session, url_for, current_app, url_for

# Imports locais
from app.config.requests import requests_session
from app.utils.encode_utils import encode_string
from app.utils.formatacoes_utils import formatar_nome_sistema
from app.config.socketio import socketio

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
            if not session.get("jwt") or not session.get("usuario") or not session.get("servidor"):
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


def acesso_requerido(sistema: str, descricao_nivel_minimo: str, verifica_pasta_z=True):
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

            if verifica_pasta_z:
                # Verifica se o usuário possui acesso à pasta Z
                if not os.path.exists(r"Z:\SUPGDP"):
                    flash("Verifique seu acesso à pasta Z.", "error")
                    return redirect(url_for('home_page.home'))

            try:
                
                # Busca o nível de acesso mínimo no banco de dados
                response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_acessos/verificar_acesso', json={"usuario_id": session["usuario"]["id"], "sistema": sistema, "nivel_acesso_minimo": descricao_nivel_minimo})
                json = response.json()
                data = json.get("data")
                
                if json["status"] != "success":
                    flash(json.get("message"), "error")
                    return redirect(url_for('home_page.home'))

                # Verifica se o sistema está bloqueado para novos acessos
                if data["sistema"]["bloqueado"]:
                    flash(f"O sistema {sistema} está temporariamente bloqueado para novos acessos.", "warning")
                    return redirect(url_for('home_page.home'))

                # Verifica se há avisos e marca como lidos durante a sessão
                session["avisos_lidos"] = session.get("avisos_lidos", {})
                for aviso in data["sistema"]["avisos"]:
                    if not session["avisos_lidos"].get(str(aviso["id"])):
                        flash(aviso["mensagem"], "info")
                        session["avisos_lidos"][str(aviso["id"])] = True

                # Seta o sistema que o usuário está acessando na sessão
                session["sistema_atual"] = data["sistema"]
                session["nivel_acesso_atual"] = data["nivel_acesso"]

                # Verifica se o sistema do usuário está atualizado
                atualizar_sistema()

                # Retorna a função decorada
                return f(*args, **kwargs)
            
            except Exception as e:
                logging.error(f"Erro ao buscar nível de acesso: {e}")
                flash("Erro ao buscar nível de acesso.", "error")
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


def save_user_data():
    """
    Salva os dados de um usuário em um arquivo codificado.
    """

    # Chaves específicas a serem salvas
    keys = ["Expresso", "Goias360", "Modulacao", "SEI", "SGG"]

    # Filtra as chaves
    encoded_content = ""
    for key in keys:
        if "usuario_" + key in os.environ:
            encoded_content = encoded_content + (f"usuario_{key}={os.getenv(f'usuario_{key}')}\n")
            encoded_content = encoded_content + (f"senha_{key}={os.getenv(f'senha_{key}')}\n")

    # Codfica o conteúdo
    encoded_content = encode_string(encoded_content, "tmp/.user")


def atualizar_sistema():
    """
    Inicia o processo de atualização do sistema.
    """

    # Atualiza o sistema apenas em ambiente de produção
    if os.environ.get("ATUALIZACAO_AUTOMATICA") == "False":
        return

    # Busca os dados do sistema
    if session["sistema_atual"] == "Portal SGDP":
        sistema = "Portal SGDP"
        versao = session["versao_portal"]
    else:
        sistema = session["sistema_atual"]["nome"]
        versao = session["sistema_atual"]["versao"]

    # Verifica se o sistema do usuário está atualizado
    if current_app.config[sistema] != versao:

        # Busca o instalador de acordo com a modulação do usuário
        flash("O seu sistema está desatualizado. Por favor, atualize para a última versão.", "update")
        
def mostrar_sistemas_em_desenvolvimento() -> bool:
    """
    Verifica, de forma segura, se a flag de exibição de sistemas em
    desenvolvimento está ativada via variável de ambiente.

    Returns:
        bool: True se sistemas em desenvolvimento devem ser exibidos.
    """
    valor = os.getenv("MOSTRAR_SISTEMAS_EM_DESENVOLVIMENTO", "false")
    return valor.strip().lower() in ("1", "true", "yes")


def get_sistemas_do_usuario() -> list[dict]:
    """
    Retorna a lista de sistemas desktop que o usuário logado tem acesso,
    respeitando a flag de exibição de sistemas em desenvolvimento.

    Returns:
        list[dict]: Lista de dicionários com "nome" e "url" de cada sistema.
    """
    if 'jwt' not in session:
        return []

    acessos = session.get("acessos", [])
    mostrar_dev = mostrar_sistemas_em_desenvolvimento()

    return [
        {
            "nome": acesso["sistema"]["nome"],
            "url": "/" + formatar_nome_sistema(acesso["sistema"]["nome"]),
        }
        for acesso in acessos
        if acesso["sistema"]["desktop"]
        and (not acesso["sistema"]["desenvolvimento"] or acesso["sistema"]["desenvolvimento"] == mostrar_dev)
    ]
    
def _get_menu_module(slug: str):
    """Importa e cacheia o módulo menu.py do sistema, se existir."""
    try:
        return importlib.import_module(f"app.routes.{slug}.menu")
    except ModuleNotFoundError:
        return None


def get_navbar_sistemas() -> list[dict]:
    """Monta sistemas + opções de menu, já filtrados pelo acesso do usuário."""
    
    navbar = []
    
    for sistema in get_sistemas_do_usuario():
        
        slug = sistema["url"].lstrip("/")
        modulo = _get_menu_module(slug)
        
        sistema_montado = dict(sistema)

        if modulo and getattr(modulo, "MENU_PAGINAS", None):
            
            nivel_usuario = get_nivel_acesso_usuario(sistema["nome"])
            
            paginas = []
            for pagina in modulo.MENU_PAGINAS:
                
                niveis_permitidos = pagina.get("nivel_acesso")

                if niveis_permitidos is not None:
                    if isinstance(niveis_permitidos, int):
                        niveis_permitidos = (niveis_permitidos,)

                    if nivel_usuario not in niveis_permitidos:
                        continue
                
                extra_args = request.args.to_dict() if pagina.get("manter_query_args") else {}
                paginas.append({
                    "nome": pagina["nome"],
                    "url": url_for(pagina["endpoint"], **extra_args),
                })
            
            if paginas:
                sistema_montado["paginas"] = paginas
            
        navbar.append(sistema_montado)
    return navbar