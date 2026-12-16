# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import importlib
from functools import wraps
import logging
import os
import traceback
import subprocess
from urllib.parse import urlsplit

# Imports de terceiros
import requests
from flask import flash, redirect, request, session, url_for, current_app
from werkzeug.exceptions import HTTPException
from werkzeug.routing import BuildError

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
            return acesso["nivel_acesso"]
        
    # Retorna 0 caso não encontre o nível de acesso
    return 0


def nivel_permitido(nivel_usuario: int, nivel_acesso: int | list) -> bool:
    """
    Verifica se o nível do usuário atende ao critério de exibição de uma página ou card.

    Args:
        nivel_usuario (int): Nível de acesso do usuário no sistema.
        nivel_acesso (int | list): Inteiro = nível mínimo (exibe para esse nível e os superiores);
            lista = níveis permitidos (exibe só para os níveis da lista).

    Returns:
        bool: True se o conteúdo deve ser exibido. Qualquer outro tipo de critério não exibe.
    """

    if isinstance(nivel_acesso, int):
        return nivel_usuario >= nivel_acesso

    if isinstance(nivel_acesso, list):
        return nivel_usuario in nivel_acesso

    return False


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
        list[dict]: Lista de dicionários com "nome", "url", "nivel" e "nivel_acesso_id" de cada sistema.
    """
    if 'jwt' not in session:
        return []

    acessos = session.get("acessos", [])
    mostrar_dev = mostrar_sistemas_em_desenvolvimento()

    return [
        {
            "nome": acesso["sistema"]["nome"],
            "url": "/" + formatar_nome_sistema(acesso["sistema"]["nome"]) + "/",
            "nivel": acesso["nivel_acesso"],
            "nivel_acesso_id": acesso["nivel_acesso_id"],
        }
        for acesso in acessos
        if acesso["sistema"]["desktop"]
        and (not acesso["sistema"]["desenvolvimento"] or acesso["sistema"]["desenvolvimento"] == mostrar_dev)
    ]

# =================================================================================================================================================================
# Sidebar
# =================================================================================================================================================================

def _tem_rota_inicial(url: str) -> bool:
    """
    Diz se a rota inicial do sistema ("/") está registrada no portal.

    Args:
        url (str): URL inicial do sistema.

    Returns:
        bool: True se a rota existe.
    """

    try:
        current_app.url_map.bind_to_environ(request.environ).match(url, method="GET")
    except HTTPException as e:
        logging.error("Service error: _get_blueprint_sistema. Erro: %s", e)
        return False

    return True


def _get_menu_module(blueprint):
    """
    Importa o menu.py da pasta do blueprint do sistema, se existir.

    Args:
        blueprint (Blueprint): Blueprint do sistema.

    Returns:
        module | None: Módulo menu.py do sistema.
    """

    try:
        return importlib.import_module(blueprint.import_name.rsplit(".", 1)[0] + ".menu")
    except ModuleNotFoundError:
        return None


def _get_menus() -> dict:
    """
    Busca, entre os blueprints registrados, os menus que declaram SISTEMA no menu.py.

    Returns:
        dict: Módulo menu.py de cada sistema, pelo nome do sistema no banco.
    """

    menus = {}
    for blueprint in current_app.blueprints.values():
        modulo = _get_menu_module(blueprint)
        if hasattr(modulo, "SISTEMA"):
            menus[modulo.SISTEMA] = modulo

    return menus


def _get_cartoes_permitidos(sistema: str, rota: str) -> list:
    """
    Busca na API os cartões liberados para o usuário no sistema e guarda na sessão, para não repetir a chamada.
    Uma falha da API não é guardada, para a página seguinte tentar de novo.

    Args:
        sistema (str): Nome do sistema.
        rota (str): Rota da API que devolve os cartões do sistema.

    Returns:
        list: Nomes dos cartões liberados.
    """

    cartoes = session.get("cartoes_permitidos", {})

    if sistema not in cartoes:
        try:
            data = requests_session.post(f'{os.getenv("API_BASE_URL")}{rota}', json={"servidor_id": session["servidor"]["id"]}).json()
        except (requests.RequestException, ValueError) as e:
            logging.error(f"Erro ao buscar os cartões do {sistema}: {e}")
            data = {}

        # Sem sucesso na API, nenhum cartão é liberado e nada vai para a sessão, senão o sistema sumiria da sidebar até o próximo login
        if data.get("status") != "success":
            return []

        cartoes[sistema] = data.get("cartoes", [])
        session["cartoes_permitidos"] = cartoes

    return cartoes[sistema]


def _pagina_permitida(pagina: dict, sistema: dict, cartoes: list) -> bool:
    """
    Verifica se o usuário pode ver a página no menu, pelo nível de acesso, pelo cartão liberado e pelos argumentos da URL.

    Os critérios de nível são alternativos (basta um): nivel_acesso (inteiro = nível mínimo, lista = níveis exatos,
    ver nivel_permitido) e nivel_acesso_id (ids do nível de acesso). O cartão e os argumentos, quando definidos, são obrigatórios.

    Args:
        pagina (dict): Item do MENU_PAGINAS.
        sistema (dict): Sistema do usuário, com "nivel" e "nivel_acesso_id".
        cartoes (list): Cartões liberados pela API para o sistema.

    Returns:
        bool: True se a página deve aparecer no menu.
    """

    # Critérios de nível de acesso
    niveis = pagina.get("nivel_acesso")
    ids = pagina.get("nivel_acesso_id")
    if niveis is not None or ids is not None:
        if not (
            (niveis is not None and nivel_permitido(sistema["nivel"], niveis))
            or (ids is not None and sistema["nivel_acesso_id"] in ids)
        ):
            return False

    # Cartão liberado pela API
    if pagina.get("cartao") and pagina["cartao"] not in cartoes:
        return False

    # Argumentos obrigatórios na URL atual
    return all(argumento in request.args for argumento in pagina.get("argumentos", []))


def _montar_paginas(modulo, sistema: dict) -> list[dict]:
    """
    Monta as páginas do menu do sistema que o usuário pode ver.

    Args:
        modulo (module): Módulo menu.py do sistema.
        sistema (dict): Sistema do usuário.

    Returns:
        list[dict]: Páginas com "nome", "url" e "ativo".
    """

    # Cartões liberados pela API, só nos sistemas que filtram as páginas por cartão
    rota_cartoes = getattr(modulo, "ROTA_CARTOES", None)
    cartoes = _get_cartoes_permitidos(sistema["nome"], rota_cartoes) if rota_cartoes else []

    paginas = []
    for pagina in getattr(modulo, "MENU_PAGINAS", []):

        if not _pagina_permitida(pagina, sistema, cartoes):
            continue

        # Argumentos da URL atual que o link leva junto (a query string inteira só dentro do próprio sistema)
        if pagina.get("manter_query_args") and sistema["ativo"]:
            argumentos = request.args.to_dict()
        else:
            argumentos = {argumento: request.args[argumento] for argumento in pagina.get("argumentos", [])}

        # Um endpoint inválido no menu é ignorado para não derrubar todas as páginas do portal
        try:
            url = url_for(pagina["endpoint"], **argumentos)
        except BuildError:
            logging.error(f"Endpoint inválido no menu do {sistema['nome']}: {pagina['endpoint']}")
            continue

        paginas.append({"nome": pagina["nome"], "url": url, "ativo": request.path == urlsplit(url).path})

    return paginas


def get_navbar_sistemas() -> list[dict]:
    """
    Monta os sistemas da sidebar, com as páginas de cada um já filtradas pelo acesso do usuário.

    Returns:
        list[dict]: Sistemas com "nome", "nome_menu", "url", "icone", "ativo" e, quando houver, "paginas".
    """

    navbar = []
    menus = _get_menus()
    for sistema in get_sistemas_do_usuario():

        # Sistema sem menu.py entre os blueprints registrados não aparece
        modulo = menus.get(sistema["nome"])
        if not modulo:
            logging.debug(f"Sistema sem menu registrado no portal: {sistema['nome']}")
            continue

        sistema["ativo"] = request.path.startswith(sistema["url"])
        sistema["icone"] = getattr(modulo, "ICONE", "bi-window")

        # Nome exibido na sidebar, sem o "Sistema de" / "Sistema do"
        sistema["nome_menu"] = sistema["nome"].removeprefix("Sistema de ").removeprefix("Sistema do ")

        # Páginas do sistema que o usuário pode ver
        paginas = _montar_paginas(modulo, sistema)

        # Sem submenu, o link da sidebar é a rota inicial; sem ela, o sistema não aparece, para não levar a uma página inexistente
        if not paginas and not _tem_rota_inicial(sistema["url"]):
            logging.debug(f"Sistema sem rota registrada no portal: {sistema['nome']} ({sistema['url']})")
            continue

        if paginas:
            sistema["paginas"] = paginas

        navbar.append(sistema)

    # Em ordem alfabética pelo nome exibido, sem diferenciar acentos e maiúsculas
    return sorted(navbar, key=lambda sistema: formatar_nome_sistema(sistema["nome_menu"]))