import os
import logging
import time
import json

from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError, expect
from datetime import datetime
from itertools import zip_longest

from ...utils.playwright_utils import sync_acessar_rhnet, sync_get_dados_tabela_td
from ...config.requests import requests_session



def portal_atualizar_ocorrencias_individual_service(cpf_servidor: str, vinculo_servidor: int):
    try:
        lista_ocorrencias_rhnet = _bot_buscar_ocorrencias(cpf_servidor=cpf_servidor, vinculo_servidor=vinculo_servidor)
        lista_ocorrencias_rhnet = [{**dic, "identificador": int(dic.get("identificador")), "db": False} for dic in lista_ocorrencias_rhnet]
        lista_ocorrencias_rhnet = sorted(lista_ocorrencias_rhnet, key=lambda dict: dict["identificador"])

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/vinculos",
                                        params={
                                            "vinculo": vinculo_servidor,
                                        },
                                        timeout=300)
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a consulta do id do vínculo do requerimento em questão.")
        data = response.get("data")
        vinculo_id = data.get("vinculos")[0].get("id")

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/ocorrencias",
                                        params={
                                            "vinculo_id": vinculo_id,
                                            "page": -1
                                        },
                                        timeout=300)
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a consulta das ocorrências do id do vínculo do requerimento em questão.")
        data = response.get("data")
        lista_ocorrencias_db = data.get("ocorrencias")

        lista_ocorrencias_db = [{"id_ocorrencia": int(ocorrencia.get("id")), "identificador": int(ocorrencia.get("identificador")), "rubrica": ocorrencia.get("rubrica"), "tipo_de_ocorrencia": ocorrencia.get("tipo_de_ocorrencia"), "grupo_de_ocorrencia": ocorrencia.get("grupo_de_ocorrencia"), "data_da_transacao": datetime.strftime(datetime.strptime(ocorrencia.get("data_da_transacao"), "%a, %d %b %Y %H:%M:%S %Z").date(), "%d/%m/%Y") if ocorrencia.get("data_da_transacao") is not None else "-", "data_de_inicio": datetime.strftime(datetime.strptime(ocorrencia.get("data_de_inicio"), "%a, %d %b %Y %H:%M:%S %Z").date(), "%d/%m/%Y") if ocorrencia.get("data_de_inicio") is not None else "-", "data_de_termino":datetime.strftime(datetime.strptime(ocorrencia.get("data_de_termino"), "%a, %d %b %Y %H:%M:%S %Z").date(), "%d/%m/%Y") if ocorrencia.get("data_de_termino") is not None else "-", "data_de_invalidacao": datetime.strftime(datetime.strptime(ocorrencia.get("data_de_invalidacao"), "%a, %d %b %Y %H:%M:%S %Z").date(), "%d/%m/%Y") if ocorrencia.get("data_de_invalidacao") is not None else "-", "dados_da_invalidacao": ocorrencia.get("dados_da_invalidacao") if ocorrencia.get("dados_da_invalidacao") is not None else "", "db": True} for ocorrencia in lista_ocorrencias_db]
        lista_ocorrencias_db = sorted(lista_ocorrencias_db, key=lambda dict: dict["identificador"])

    except Exception as e:
        logging.error("Service error: portal_atualizar_ocorrencias_individual_service. Erro: %s.", e)
        return {"status": "error", "message": f"Não foi possível atualizar os dados de ocorrências do servidor; CPF do servidor: {cpf_servidor}.", "data": ""}
    else:
        lista_ocorrencias = list(zip_longest(lista_ocorrencias_rhnet, lista_ocorrencias_db))
        lista_identificadores_db = [ocorrencia.get("identificador") for ocorrencia in lista_ocorrencias_db]
        del lista_ocorrencias_rhnet
        del lista_ocorrencias_db

        for ocorrencia in lista_ocorrencias:
            try:
                if ocorrencia[0] is None or ocorrencia[1] is None:
                    dados_nova_ocorrencia = ocorrencia[0] if ocorrencia[1] is None else ocorrencia[1]
                    dados_nova_ocorrencia["vinculo_id"] = vinculo_id

                    if dados_nova_ocorrencia.get("identificador") in lista_identificadores_db: # Em caso de o ZIP não corretamente zipar ocorrências
                        raise RuntimeError("ZIP das ocorrências incorreto.")    # de mesmo identificador juntos na lista_ocorrencias. 
                    else:                                                       # (listas são organizadas em númerico antes do ZIP)
                        tentativa = 0
                        while tentativa < 5:
                            try:
                                response = requests_session.post(os.getenv("API_BASE_URL") + "/api/ocorrencias",
                                                                json=dados_nova_ocorrencia,
                                                                timeout=300)
                                response = response.json()
                                if response.get("status") != "success":
                                    raise ConnectionError(f"Não foi possível realizar a inserção da ocorrência em questão; Identificador: {dados_nova_ocorrencia.get("identificador")}.")
                                tentativa = 5

                            except Exception as e:
                                logging.error(f"Service error: portal_atualizar_ocorrencias_individual_service. Tentativa: {tentativa + 1}; Erro: {str(e)}")
                                tentativa = tentativa + 1
                                if tentativa >= 5:
                                    raise
                                time.sleep(1)
                else:
                    identificador_01 = ocorrencia[0].get("identificador")
                    identificador_02 = ocorrencia[1].get("identificador")
                    if identificador_01 != identificador_02:
                        raise ValueError(f"Os valores dos identificadores das ocorrências não coincidem, atualização das ocorrências \"{identificador_01}\" e \"{identificador_02}\".")
                    else:
                        if {k: v for k, v in ocorrencia[0].items() if k not in ("db", "id_ocorrencia")} == {k: v for k, v in ocorrencia[1].items() if k not in ("db", "id_ocorrencia")}: continue
                        else:
                            tentativa = 0
                            while tentativa < 5:
                                try:
                                    dados_atualizados = ocorrencia[0] if ocorrencia[0].get("db") == False else ocorrencia[1]
                                    dados_atualizados["id_ocorrencia"] = ocorrencia[0].get("id_ocorrencia") if ocorrencia[0].get("id_ocorrencia") else ocorrencia[1].get("id_ocorrencia")
                                    dados_atualizados["vinculo_id"] = vinculo_id

                                    response = requests_session.put(os.getenv("API_BASE_URL") + "/api/ocorrencias",
                                                                    json=dados_atualizados,
                                                                    timeout=300)
                                    response = response.json()
                                    if response.get("status") != "success":
                                        raise ConnectionError(f"Não foi possível realizar a atualização da ocorrência em questão; Identificador: {dados_atualizados.get("identificador")}.")
                                    tentativa = 5

                                except Exception as e:
                                    logging.error(f"Service error: portal_atualizar_ocorrencias_individual_service. Tentativa: {tentativa + 1}; Erro: {str(e)}")
                                    tentativa = tentativa + 1
                                    if tentativa >= 5:
                                        raise
                                    time.sleep(1)
                
            except Exception as e:
                logging.error(f"Service error: portal_atualizar_ocorrencias_individual_service. Tentativa: {tentativa + 1}; Erro: {str(e)}")
                return {"status": "error", "message": f"{str(e)}", "data": ""}
        return {"status": "success", "message": f"Dados das ocorrências do servidor atualizados com sucesso! CPF do servidor: {cpf_servidor}; Vínculo: {vinculo_servidor}.", "data": ""}


def _bot_buscar_ocorrencias(cpf_servidor: str, vinculo_servidor: int):
    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="chrome", headless=True)
                page = sync_acessar_rhnet(browser=browser)
                rhnet_frame_menu = page.locator("frame[name=\"menu\"]")
                rhnet_frame_principal = page.locator("frame[name=\"principal\"]")

                rhnet_frame_menu.content_frame.get_by_text("Cadastro").click()
                rhnet_frame_principal.content_frame.get_by_text("Consulta Ocorrências").click()
                rhnet_frame_principal.content_frame.locator("input[name=\"CPF\"]").fill(cpf_servidor)
                rhnet_frame_principal.content_frame.get_by_text("Consultar CPF").click()
                select_vinculo = rhnet_frame_principal.content_frame.locator("select[name=\"codVinculo\"]")
                expect(select_vinculo).to_be_visible(timeout=15_000)

                if (select_vinculo.is_enabled(timeout=5_000)):
                    select_vinculo.select_option(value=vinculo_servidor)
                    rhnet_frame_principal.content_frame.locator("input[type=\"button\"][name=\"Consultar\"][value=\"Consultar\"]").click()
                    expect(rhnet_frame_principal.content_frame.locator("input[name=\"filtroGridRh\"]")).to_be_visible(timeout=15_000)

                table_locator = rhnet_frame_principal.content_frame.locator("table[class=\"gridRh\"]").nth(1)
                lista_ocorrencias = sync_get_dados_tabela_td(page=page, table_locator=table_locator)
                lista_ocorrencias = [{"identificador": data[1], "rubrica": data[2], "tipo_de_ocorrencia": data[3], "grupo_de_ocorrencia": data[4], "data_da_transacao": data[5], "data_de_inicio": data[6], "data_de_termino": data[7], "data_de_invalidacao": data[8], "dados_da_invalidacao": data[9]} for data in lista_ocorrencias]

            except Exception as e:
                logging.error("Service error: _bot_buscar_ocorrencias. Erro: %s.", e)
            finally:
                page.close()
                browser.close()
                p.stop()

    except Exception as e:
        logging.error("Service error: _bot_buscar_ocorrencias. Erro: %s.", e)
        raise RuntimeError("Não foi possível executar a busca de ocorrências no RHNet pelo bot do PlayWright")
    else:
        return lista_ocorrencias
