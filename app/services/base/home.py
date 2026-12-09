# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports locais
from app.config.requests import requests_session

# =================================================================================================================================================================
# Imagens do carrossel da página inicial
# =================================================================================================================================================================

def listar_imagens_carrossel_service() -> dict:
    """
    Busca na API as imagens do carrossel, sem o conteúdo, e se o usuário pode alterá-las.
    """

    try:
        return requests_session.get(f"{os.getenv('API_BASE_URL')}/api/home/listar_imagens_carrossel").json()

    except Exception as e:
        logging.error(f"Erro ao listar as imagens do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível carregar as imagens da página inicial."}


def buscar_imagem_carrossel_service(imagem_id: int) -> dict:
    """
    Busca na API o tipo e o conteúdo em base64 de uma imagem do carrossel.
    """

    try:
        return requests_session.get(f"{os.getenv('API_BASE_URL')}/api/home/buscar_imagem_carrossel/{imagem_id}").json()

    except Exception as e:
        logging.error(f"Erro ao buscar a imagem {imagem_id} do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível carregar a imagem."}


def gravar_imagem_carrossel_service(descricao: str, mime_type: str, conteudo: str, data_fim: str) -> dict:
    """
    Envia para a API uma imagem nova do carrossel.
    """

    try:
        return requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/home/gravar_imagem_carrossel",
            json={"descricao": descricao, "mime_type": mime_type, "conteudo": conteudo, "data_fim": data_fim},
        ).json()

    except Exception as e:
        logging.error(f"Erro ao gravar a imagem do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível gravar a imagem."}


def remover_imagem_carrossel_service(imagem_id: int) -> dict:
    """
    Pede à API a remoção de uma imagem do carrossel.
    """

    try:
        return requests_session.post(f"{os.getenv('API_BASE_URL')}/api/home/remover_imagem_carrossel", json={"imagem_id": imagem_id}).json()

    except Exception as e:
        logging.error(f"Erro ao remover a imagem {imagem_id} do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível remover a imagem."}


def mover_imagem_carrossel_service(imagem_id: int, direcao: str) -> dict:
    """
    Pede à API para subir ou descer uma imagem uma posição no carrossel.
    """

    try:
        return requests_session.post(f"{os.getenv('API_BASE_URL')}/api/home/mover_imagem_carrossel", json={"imagem_id": imagem_id, "direcao": direcao}).json()

    except Exception as e:
        logging.error(f"Erro ao mover a imagem {imagem_id} do carrossel: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Não foi possível mudar a ordem da imagem."}
