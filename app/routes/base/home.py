# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import base64
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, Response, flash, render_template, request, session

# Imports locais
from app.config.requests import requests_session
from app.services.base.home import (
    listar_imagens_carrossel_service,
    buscar_imagem_carrossel_service,
    gravar_imagem_carrossel_service,
    remover_imagem_carrossel_service,
    mover_imagem_carrossel_service,
)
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

    # Busca na API as imagens do carrossel, sem o conteúdo; se falhar, o carrossel mostra o logo da SEDUC
    imagens = listar_imagens_carrossel_service()
    if imagens["status"] == "error":
        flash(imagens["message"], "error")

    # Renderiza a página inicial
    return render_template("base/home/home.html", calendarios=calendarios, imagens=imagens.get("data", []), pode_editar=imagens.get("pode_editar", False))

# =================================================================================================================================================================
# Imagens do carrossel da página inicial
# =================================================================================================================================================================

@home_page.route("/home/imagem_carrossel/<int:imagem_id>")
@login_requerido()
def imagem_carrossel(imagem_id: int):
    """
    Devolve uma imagem do carrossel. O navegador guarda a imagem por um dia, porque ela não muda depois de gravada.
    """

    try:
        imagem = buscar_imagem_carrossel_service(imagem_id)
        if imagem["status"] == "error":
            return imagem, 404

        return Response(base64.b64decode(imagem["conteudo"]), mimetype=imagem["mime_type"], headers={"Cache-Control": "private, max-age=86400"})

    except Exception as e:
        logging.error(f"Erro ao mostrar a imagem {imagem_id} do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível mostrar a imagem."}, 500


@home_page.route("/home/gravar_imagem_carrossel", methods=["POST"])
@login_requerido()
def gravar_imagem_carrossel():
    """
    Grava uma imagem nova no fim do carrossel. A API confere se o usuário é administrador do Sistema de Acessos.
    """

    try:
        return gravar_imagem_carrossel_service(
            descricao=request.json.get("descricao"),
            mime_type=request.json.get("mime_type"),
            conteudo=request.json.get("conteudo"),
            data_fim=request.json.get("data_fim"),
        )

    except Exception as e:
        logging.error(f"Erro ao gravar a imagem do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível gravar a imagem."}


@home_page.route("/home/remover_imagem_carrossel", methods=["POST"])
@login_requerido()
def remover_imagem_carrossel():
    """
    Remove uma imagem do carrossel. A API confere se o usuário é administrador do Sistema de Acessos.
    """

    try:
        return remover_imagem_carrossel_service(imagem_id=request.json.get("imagem_id"))

    except Exception as e:
        logging.error(f"Erro ao remover a imagem do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível remover a imagem."}


@home_page.route("/home/mover_imagem_carrossel", methods=["POST"])
@login_requerido()
def mover_imagem_carrossel():
    """
    Sobe ou desce uma imagem uma posição no carrossel. A API confere se o usuário é administrador do Sistema de Acessos.
    """

    try:
        return mover_imagem_carrossel_service(imagem_id=request.json.get("imagem_id"), direcao=request.json.get("direcao"))

    except Exception as e:
        logging.error(f"Erro ao mover a imagem do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível mudar a ordem da imagem."}