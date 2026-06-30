# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import os
import requests
import logging

# Repositório do Github (https://github.com/SGDP-TI/Portal-SGDP) onde o instalador é publicado nas releases
OWNER = "SGDP-TI"
REPO = "Portal-SGDP"


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def headers_api():
    """Monta headers da API GitHub; lê o token em cada chamada (após load do .env/.key)."""
    return {
        "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}",
        "Accept": "application/vnd.github+json",
    }


def headers_download():
    """Headers para baixar o binário de um asset em repositório privado."""
    return {
        "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}",
        "Accept": "application/octet-stream",
    }


# =================================================================================================================================================================
# Releases
# =================================================================================================================================================================

def upload_exe(caminho: str, versao: str):
    """
    Cria uma release no GitHub e anexa o instalador .exe.
    Usado pelo script de geração do instalador em produção.
    """
    try:
        versao_tag = "v" + versao.replace(" ", ".")
        nome = "Portal-SGDP " + versao_tag

        logging.info(f"Publicando instalador no GitHub (versão {versao_tag})...")

        release_response = requests.post(
            f"https://api.github.com/repos/{OWNER}/{REPO}/releases",
            headers=headers_api(),
            json={
                "tag_name": versao_tag,
                "name": nome,
                "draft": False,
                "prerelease": False,
                "generate_release_notes": False,
            },
        )

        release_response.raise_for_status()
        release = release_response.json()

        logging.info(f"Release criada: {nome}")

        upload_url = release["upload_url"].split("{")[0]
        nome_arquivo = os.path.basename(caminho)

        logging.info(f"Enviando arquivo {nome_arquivo}...")

        with open(caminho, "rb") as arquivo:
            upload_response = requests.post(
                f"{upload_url}?name={nome_arquivo}",
                headers={
                    **headers_api(),
                    "Content-Type": "application/octet-stream",
                },
                data=arquivo,
            )

        upload_response.raise_for_status()

        logging.info("Instalador publicado no GitHub com sucesso.")
        return True

    except Exception as e:
        logging.error(f"Falha ao publicar release no GitHub: {e}")
        return False


def download_exe():
    """
    Baixa o instalador da release mais recente para a pasta Downloads do usuário.
    Retorna o caminho local do arquivo salvo.
    """
    if not os.getenv("GITHUB_TOKEN"):
        raise Exception("GITHUB_TOKEN não configurado no ambiente da aplicação")

    try:
        logging.info("Baixando instalador do GitHub...")

        asset = pegar_versao_mais_recente()

        download = requests.get(
            asset["url"],
            headers=headers_download(),
            stream=True,
            allow_redirects=True,
        )

        download.raise_for_status()

        caminho = os.path.join(
            os.path.expanduser("~/Downloads"),
            asset["name"]
        )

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


def pegar_versao_mais_recente():
    """Retorna o primeiro asset da release mais recente (instalador .exe)."""
    try:
        logging.info("Buscando release mais recente no GitHub...")

        url = f"https://api.github.com/repos/{OWNER}/{REPO}/releases/latest"

        response = requests.get(url, headers=headers_api())
        response.raise_for_status()

        release = response.json()

        logging.info(f"Release encontrada: {release['tag_name']}")

        return release["assets"][0]
    except Exception as e:
        logging.error("Não foi possível pegar a url da versão mais recente: " + str(e))
        raise Exception("Não foi possível pegar a url da versão mais recente") from e
