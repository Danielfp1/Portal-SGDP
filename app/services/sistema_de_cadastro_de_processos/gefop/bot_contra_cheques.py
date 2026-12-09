import os
import re
import math
import time
import base64
import asyncio
import logging
from pathlib import Path

from flask import session
from playwright.async_api import async_playwright, Page, Browser, TimeoutError
from ....utils.playwright_utils import iniciar_chrome, acessar_rhnet
from ....config.requests import requests_session



def _asyncio_run(coroutine):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop=loop)
    try:
        return loop.run_until_complete(future=coroutine)
    finally:
        try:
            loop.run_until_complete(future=loop.shutdown_asyncgens())
            # loop.run_until_complete(future=loop.shutdown_default_executor()) # Se algum dia a versão do Python for atualizada dá para colocar o wait=False como param
        finally:
            asyncio.set_event_loop(None)
            loop.close()


def bot_contracheques_service(request_data: dict):
    try:
        paginas_totais = request_data.get("paginas_totais")
        mes_referencia = request_data.get("mes")
        json_payload = {"mes": mes_referencia, "ano": request_data.get("ano"), "query": request_data.get("query"), "usuario": 0, "status": request_data.get("status"), "page": request_data.get("page"), "page_size": 10, "usuario_logado": session["servidor"]["id"]}

        servidores = list()
        for i in range(paginas_totais):
            json_payload["page"] = i + 1
            response = read_registros_superintendente_gefop(json_payload=json_payload)
            if response.get("status") != "success":
                return {"status": "error", "message": response.get("message"), "data": ""}
            request_data = response.get("data")
            servidores.extend([{"id_registro": data.get("superintendente_id"), "dt_inicio_vinculo": data.get("dt_inicio_vinculo"), "cpf_servidor": data.get("servidor_cpf")} for data in request_data])

        response = _asyncio_run(_buscar_contracheques(servidores=servidores, qtd_abas=math.floor(len(servidores)/10), mes_referencia=mes_referencia))
        if response.get("status") != "success":
            raise RuntimeError(f"Não foi possível buscar o contracheque e salvá-lo; servidor requisitado: {str(response.get("data").get("erro"))}")

    except Exception as e:
        logging.error("Service error: bot_contracheques_service. Erro: %s", e)
        return {"status": "error", "message": f"Erro na execução do bot para a busca e salvamento de dados do contracheque. Erros: {str(response.get("data").get("erro"))}", "data": ""}
    else:
        return {"status": "success", "message": "Execução do bot para a busca e salvamento de dados do contracheque realizado com sucesso!", "data": ""}


async def _buscar_contracheques(servidores: list[dict], qtd_abas: int, mes_referencia: int):
    try:
        dir_path = Path(rf"{os.getenv("DEMONSTRATIVOS_CONTRACHEQUE_PATH")}")
        servidores = [servidores[i::qtd_abas] for i in range(qtd_abas)]

        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="chrome", headless=True)

            results = await asyncio.gather(*(
                _salvar_demonstrativos(dir_path=dir_path, browser=browser, servidores=servidor, mes_referencia=mes_referencia)
                for servidor in servidores)
            )

            bot_contracheques_erros_processamento = list()
            bot_contracheques_sucesso_processamento = list()
            for result in results:
                if len(result.get("processados_erros")) > 0:
                    bot_contracheques_erros_processamento.extend(result.get("processados_erros"))
                else:
                    bot_contracheques_sucesso_processamento.extend(result.get("processados_sucesso"))
            if bot_contracheques_erros_processamento:
                raise RuntimeError(f"Erro na busca do contracheque dos servidores requisitados; servidores: {str(bot_contracheques_erros_processamento)}")

    except Exception as e:
        logging.error("Service error: _buscar_contracheques. Erro: %s", e)
        return {"status": "error", "message": "Erro na busca do contracheque dos servidores requisitados.", "data": [{"sucesso": bot_contracheques_sucesso_processamento, "erro": bot_contracheques_erros_processamento}]}
    else:
        return {"status": "success", "message": "Contracheque dos servidores requisitados buscados e salvos com sucesso!", "data": [{"sucesso": bot_contracheques_sucesso_processamento, "erro": bot_contracheques_erros_processamento}]}


async def _salvar_demonstrativos(dir_path: str, browser: Browser, servidores: list[dict], mes_referencia: int):
    try:
        lista_sucesso = list()
        lista_erros = list()

        context = await browser.new_context()
        page = await context.new_page()
        page = await acessar_rhnet(page=page)

        rhnet_menu_frame = page.locator("frame[name=\"menu\"]").content_frame
        rhnet_principal_frame = page.locator("frame[name=\"principal\"]").content_frame

        for servidor in servidores:
            file = dir_path/f"demonstrativo_{mes_referencia}_{servidor.get("id_registro")}.pdf"
            if file.is_file():
                continue

            continuar = True
            tentativa = 1
            while continuar:
                try:
                    await rhnet_menu_frame.get_by_text("Processamento").click(timeout=5000)
                    await rhnet_principal_frame.get_by_text("Gerar Folha Pagamento").click(timeout=5000)
                    await rhnet_principal_frame.get_by_text("Gerar Demonstrativo de Pagamento On-Line").click(timeout=5000)

                    await rhnet_principal_frame.get_by_role("radio").first.click(timeout=5000)
                    await rhnet_principal_frame.locator("input[name=\"txtCPF\"]").fill(servidor.get("cpf_servidor"))
                    await rhnet_principal_frame.get_by_role("button", name="Consultar").click(timeout=5000)
                    
                    await rhnet_principal_frame.locator("select[name=\"txtCargoAtividade\"]").click(timeout=5000)
                    await rhnet_principal_frame.locator("select[name=\"txtCargoAtividade\"]").select_option(await rhnet_principal_frame.locator("select[name=\"txtCargoAtividade\"]").locator("option", has_text=re.compile(rf"^{re.escape(servidor.get("dt_inicio_vinculo"))}")).first.get_attribute("value"))
                    await rhnet_principal_frame.locator("input[name=\"mesReferencia\"]").evaluate("""(el, newValue) => {el.value = newValue;el.dispatchEvent(new Event("input", { bubbles: true }));el.dispatchEvent(new Event("change", { bubbles: true }));}""", str(mes_referencia))
                    await rhnet_principal_frame.get_by_role("button", name="OK").click(timeout=5000)

                    await rhnet_principal_frame.get_by_text("DEMONSTRATIVO DE PAGAMENTO DE").wait_for(timeout=15000)
                    # await page.locator("frame[name=\"cabecalho\"]").content_frame.get_by_role("cell").evaluate("el => el.remove()")
                    await page.pdf(path=file, format="A4", print_background=True)
                    # servidor["screenshot"] = base64.b64encode(await page.screenshot(type="jpeg", quality=75)).decode("UTF-8")

                except Exception as e:
                    logging.error(f"Tentativa: {tentativa}; id_superintendente: {servidor.get("id_registro")}")
                    logging.error("%s", e)
                    tentativa = tentativa + 1
                    time.sleep(1)
                else:
                    lista_sucesso.append(servidor)
                    continuar = False

    except Exception as e:
        logging.error("Erro no processamento do bot de demonstrativos. Erro: %s", e)
        lista_erros.append(servidor)
    return {"processados_sucesso": lista_sucesso, "processados_erros": lista_erros}


def read_registros_superintendente_gefop(json_payload: dict) -> dict:
    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_cadastro_de_processos/listar_processos_gefop',
                                        json=json_payload,
                                        timeout=300)
        response = response.json()

        if response["status"] != "success":
            raise ConnectionError(response["message"])
        data = response["data"]

    except Exception as e:
        logging.error("Service error: read_registros_superintendente_gefop. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível ler os registros do superintendente, da GEFOP.", "data": ""}
    else:
        return {"status": "success", "message": "Registros do superintendente, da GEFOP, recuperados com sucesso!", "data": data}


def visualizar_pdf_contra_cheques_service(id_registro: int, mes_referencia: int, dt_inicio_vinculo: str, cpf_servidor: str) -> dict:
    try:
        dir_path = Path(rf"{os.getenv("DEMONSTRATIVOS_CONTRACHEQUE_PATH")}")
        id_registro = int(id_registro)
        mes_referencia = int(mes_referencia)

        pdf_contracheque_path = dir_path/f"demonstrativo_{mes_referencia}_{id_registro}.pdf"

        if not pdf_contracheque_path.is_file():
            response = _asyncio_run(_buscar_contracheques(servidores=[{"id_registro": id_registro, "dt_inicio_vinculo": dt_inicio_vinculo, "cpf_servidor": cpf_servidor}], qtd_abas=1, mes_referencia=mes_referencia))
            if response.get("status") != "success":
                raise RuntimeError(f"Não foi possível buscar o contracheque e salvá-lo; servidor requisitado: {cpf_servidor}")

        with open(pdf_contracheque_path, "rb") as file:
            pdf_contracheque_bytes = file.read()

            if not pdf_contracheque_bytes.startswith(b"%PDF-"):
                raise ValueError("O arquivo lido não corresponde a um PDF.")

        data = base64.b64encode(pdf_contracheque_bytes).decode("utf-8")

    except Exception as e:
        logging.error("Service error: visualizar_pdf_contra_cheques_service. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível ler os dados do PDF de contracheque.", "data": ""}
    else:
        return {"status": "success", "message": "Dados do PDF de contracheque recuperados com sucesso!", "data": data}
