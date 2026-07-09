# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import os
import requests
import logging

# GitLab interno onde o instalador é publicado como Generic Package,
# consumido pelo download da navbar do sgdp web (sgdp/app/utils/gitlab_utils.py)
GITLAB_URL = "https://git.educacao.go.gov.br"
PROJECT_ID = "94"
PACKAGE_NAME = "portal-sgdp-installer"


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def headers_api():
    """Monta headers autenticados da API do GitLab; lê o token em cada chamada (após load do .env/.key)."""
    return {"PRIVATE-TOKEN": os.getenv("GITLAB_TOKEN")}


def remover_espacos(texto: str) -> str:
    """Generic Package Registry não aceita espaços na versão nem no nome do arquivo."""
    return texto.replace(" ", ".")


def escolher_arquivo_instalador(arquivos: list) -> dict:
    """Retorna o arquivo .exe do pacote, ou o primeiro se não houver .exe."""
    for arquivo in arquivos:
        if arquivo.get("file_name", "").lower().endswith(".exe"):
            return arquivo
    return arquivos[0]


# =================================================================================================================================================================
# Generic Package Registry
# =================================================================================================================================================================

def upload_exe(caminho: str, versao: str):
    """
    Publica o instalador .exe como Generic Package no GitLab interno.
    Usado pelo script de geração do instalador em produção.
    """
    try:
        versao_pacote = remover_espacos(versao)
        nome_arquivo = remover_espacos(os.path.basename(caminho))

        logging.info(f"Publicando instalador no GitLab (versão {versao_pacote})...")

        upload_url = (
            f"{GITLAB_URL}/api/v4/projects/{PROJECT_ID}/packages/generic/"
            f"{PACKAGE_NAME}/{versao_pacote}/{nome_arquivo}"
        )

        with open(caminho, "rb") as arquivo:
            upload_response = requests.put(
                upload_url,
                headers=headers_api(),
                data=arquivo,
            )

        upload_response.raise_for_status()

        logging.info("Instalador publicado no GitLab com sucesso.")
        return True

    except Exception as e:
        logging.error(f"Falha ao publicar instalador no GitLab: {e}")
        return False


def pegar_versao_mais_recente():
    """Retorna (versao, nome_arquivo, tamanho) do pacote mais recente publicado no GitLab."""
    logging.info("Buscando pacote mais recente no GitLab...")

    url = f"{GITLAB_URL}/api/v4/projects/{PROJECT_ID}/packages"
    params = {
        "package_name": PACKAGE_NAME,
        "order_by": "created_at",
        "sort": "desc",
        "per_page": 1,
    }

    response = requests.get(url, headers=headers_api(), params=params)
    response.raise_for_status()

    pacotes = response.json()

    if not pacotes:
        raise Exception("Nenhum instalador publicado no GitLab.")

    pacote = pacotes[0]
    versao = pacote["version"]

    logging.info(f"Pacote encontrado: {PACKAGE_NAME} {versao} (id={pacote['id']})")

    arquivos_url = f"{GITLAB_URL}/api/v4/projects/{PROJECT_ID}/packages/{pacote['id']}/package_files"
    arquivos_response = requests.get(arquivos_url, headers=headers_api())
    arquivos_response.raise_for_status()

    arquivos = arquivos_response.json()

    if not arquivos:
        raise Exception("Pacote do GitLab sem instalador anexado.")

    arquivo = escolher_arquivo_instalador(arquivos)
    logging.info(
        f"Arquivo selecionado: {arquivo['file_name']} ({arquivo.get('size', 0)} bytes)"
    )

    return versao, arquivo["file_name"], arquivo.get("size", 0)


def download_exe():
    """
    Baixa o instalador da versão mais recente publicada no GitLab para a pasta Downloads do usuário.
    Retorna o caminho local do arquivo salvo.
    """
    if not os.getenv("GITLAB_TOKEN"):
        raise Exception("GITLAB_TOKEN não configurado no ambiente da aplicação")

    try:
        logging.info("Baixando instalador do GitLab...")

        versao, nome_arquivo, _ = pegar_versao_mais_recente()

        download_url = (
            f"{GITLAB_URL}/api/v4/projects/{PROJECT_ID}/packages/generic/"
            f"{PACKAGE_NAME}/{versao}/{nome_arquivo}"
        )

        download = requests.get(download_url, headers=headers_api(), stream=True)
        download.raise_for_status()

        caminho = os.path.join(os.path.expanduser("~/Downloads"), nome_arquivo)

        logging.info(f"Salvando em {caminho}...")

        with open(caminho, "wb") as f:
            for chunk in download.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        logging.info(f"Download concluído: {caminho}")
        return caminho

    except Exception as e:
        logging.error("Não foi possível baixar o instalador: " + str(e))
        raise Exception("Não foi possível baixar o instalador") from e
