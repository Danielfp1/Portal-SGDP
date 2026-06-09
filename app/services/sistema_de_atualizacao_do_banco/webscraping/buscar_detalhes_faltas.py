import os
import json
import asyncio
import logging

from playwright.async_api import async_playwright

from ....config.requests import requests_session
from ....utils.playwright_utils import iniciar_chrome, acessar_rhnet, buscar_faltas_rhnet


def atualizar_detalhes_faltas():
    try:
        cargos = {
            "3677": "2024-01-01"
        }
        asyncio.run(_atualizar_detalhes_faltas(cargos))
        for cargo in cargos.keys():
            atualizar_ocorrencias_faltas_invalidadas_service(cargo)
    except Exception as e:
        logging.error("Erro na atualização de detalhes das faltas. Erro: atualizar_detalhes_faltas; %s", e)
        return {"status": "error", "message": "Erro na atualização de detalhes das faltas.", "data": "error"}
    else:
        return {"status": "sucess", "message": "Atualização dos detalhes das faltas realizado com sucesso.", "data": "success"}



async def _atualizar_detalhes_faltas(cargos: dict):
    retry = True
    while retry:
        id_ocorrencia = None
        try:
            async with async_playwright() as playwright:
                page = await iniciar_chrome(playwright=playwright, headless=False)
                await acessar_rhnet(page)
                await page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Cadastro").click()
                await page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consulta Ocorrências").click()

                for cargo, dt_inicio in cargos.items():
                    continuar = True
                    pagina = 1
                    while continuar:
                        detalhes = []
                        response = read_faltas_sem_detalhes(cargo=cargo, dt_inicio=dt_inicio, pagina=pagina, tamanho=100)
                        if not response:
                            continuar = False
                            break
                        total_paginas = int(response.get("total_pagina"))
                        for ocorrencia in response.get("ocorrencias"):
                            if not ocorrencia.get("identificador") or not ocorrencia.get("servidor_cpf"):
                                continue
                            id_ocorrencia = ocorrencia.get("id")
                            data = await buscar_faltas_rhnet(page=page, servidor_cpf=ocorrencia.get("servidor_cpf"), ocorrencia_identificador=ocorrencia.get("identificador"))
                            detalhes.append({"id_ocorrencia": ocorrencia.get("id"), "detalhes_faltas": data})
                        pagina = pagina + 1
                        for detalhe in detalhes:
                            atualizar_faltas_detalhes_service(id_ocorrencia=detalhe.get("id_ocorrencia"), detalhes_faltas=detalhe.get("detalhes_faltas"))
                        if pagina > total_paginas:
                            continuar = False
            retry = False

        except Exception as e:
            logging.error("Erro buscar_detalhes_faltas. Erro: %s", e)
            if id_ocorrencia is not None:
                atualizar_faltas_detalhes_service(id_ocorrencia=id_ocorrencia, detalhes_faltas="erro")


def read_faltas_sem_detalhes(cargo: int, dt_inicio: str = "", pagina: int = 1, tamanho: int = 100):
    """
    Busca os detalhes das ocorrências de faltas lançadas (Dt. de início, dt. de término e nro. faltas).

    Args:
        cargo (int): Qual cargo deve buscar os detalhes da falta (id do cargo).
        dt_inicio (str): A partir de qual data deve detalhar as ocorrências dos cargos.
        pagina (int): Número da página.
        tamanho (int): Tamanho da página.
    """
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_faltas_sem_detalhes",
                                        params={
                                            "cargo": cargo,
                                            "dt_inicio": dt_inicio,
                                            "pagina": pagina,
                                            "tamanho": tamanho
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na busca de faltas sem detalhes.")
    except Exception as e:
        logging.error(f"Erro read_faltas_sem_detalhes. Erro: {e}")
        raise
    else:
        return response["data"]


def atualizar_faltas_detalhes_service(id_ocorrencia: int, detalhes_faltas: list[dict] | dict | str):
    """
    Atualiza os detalhes da ocorrência de falta.

    Args:
        id_ocorrencia (int): Id da ocorrência para atualizar.
        detalhes_faltas (json): Detalhes para incluir/atualizar na ocorrência.
    """
    try:
        id_ocorrencia = int(id_ocorrencia)
        detalhes_faltas = json.dumps(detalhes_faltas)
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/atualizar_faltas_detalhes",
                                        json={
                                            "id_ocorrencia": id_ocorrencia,
                                            "detalhes_faltas": detalhes_faltas
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na atualização de detalhes das faltas.")
    except Exception as e:
        logging.error(f"Erro atualizar_faltas_detalhes_service. Erro: {e}")
        raise
    else:
        return response["data"]


def atualizar_ocorrencias_faltas_invalidadas_service(cargo_id: int):
    """
    Atualiza os detalhes da ocorrência de falta.

    Args:
        cargo_id (int): Id do cargo para fazer a checagem e remover os detalhes da falta, se a falta foi invalidada.
    """
    try:
        cargo_id = int(cargo_id)
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/atualizar_ocorrencias_faltas_invalidadas",
                                        json={
                                            "cargo_id": cargo_id
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na atualização de detalhes das faltas.")
    except Exception as e:
        logging.error(f"Erro atualizar_ocorrencias_faltas_invalidadas_service. Erro: {e}")
        raise
    else:
        return response["data"]