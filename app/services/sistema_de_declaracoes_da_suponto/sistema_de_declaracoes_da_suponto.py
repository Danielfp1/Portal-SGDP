# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback
from datetime import datetime
# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from playwright.sync_api import sync_playwright
# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.formatacoes_utils import formatar_cpf
################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def inserir_declaracao_service(numero_processo, cpf_servidor, email):
    """
    Serviço para inserir uma declaração.
    """

    print("numero_processo: ", numero_processo)
    print("cpf_servidor: ", cpf_servidor)
    print("email: ", email)

    return {"status": "success", "message": "Declaração inserida com sucesso."}


def buscar_periodos_service(cpf: str) -> list[dict]:
    """
    Serviço para buscar os períodos de vínculos temporários de um servidor.
    """

    with sync_playwright() as playwright:

        # Configura o navegador
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Configura o listener de diálogo
        dialog_listener = None
        def dont_ignore_dialog(dialog):
            nonlocal dialog_listener
            dialog_listener = dialog
        page.on("dialog", dont_ignore_dialog)

        # Faz login no portal
        page.goto("https://portal.go.gov.br/cas/login?TARGET=https%3A%2F%2Fportal.go.gov.br%2Fpas-acesso-app%2Fapp%2F#/apps")
        page.get_by_role("textbox", name="Usuário ou CPF").fill(os.getenv("usuario_Expresso"))
        page.get_by_role("textbox", name="Senha").fill(os.getenv("senha_Expresso"))
        page.get_by_role("button", name=" Entrar").click()
        page.get_by_role("button", name="Pular").click()

        # Acessa a página de consulta de ocorrências
        page.get_by_role("link", name=" RHNet Sistema de Recursos").click()
        page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Cadastro").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consulta Ocorrências").click()

        # Preenche o CPF e consulta
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox").fill(formatar_cpf(cpf))
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()
        page.wait_for_load_state("networkidle")

        # Verifica se houve um alerta
        if dialog_listener:
            message = dialog_listener.message
            dialog_listener.dismiss()
            return {"status": "success", "message": message, "periodos": []}

        # Busca as opções de vínculo
        options = page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"] option")
        count = options.count()
        vinculos = []
        for i in range(1, count):

            # Seleciona a opção de vínculo
            option = options.nth(i)
            text = option.inner_text()

            # Verifica se o cargo é de acerto
            if "ACERTO" in text or "84" in text:
                continue

            # Verifica se o cargo é temporário
            if not "Temp" in text and not "C.T." in text:
                continue

            # Pega os dados da opção de vínculo
            vinculo = option.get_attribute("value")
            data_inicio = text.split(" - ", 1)[0]
            cargo = text.split(" - ", 1)[1]

            # Seleciona a opção de vínculo
            page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"]").select_option(vinculo)
            page.locator("frame[name=\"principal\"]").content_frame.get_by_role("cell", name="Todas Consultar").get_by_role("button").click()
            page.wait_for_load_state("networkidle")
        
            # Busca a data de término do vínculo na tabela de ocorrências. Não é preciso se preocupar com ocorrências de exclusão de funções comissionadas, pois se trata de contratos temporários.
            tabelaOcorrencias = page.locator("frame[name=\"principal\"]").content_frame.locator("[class=\"gridRh\"] tbody")\
                .evaluate('table => Array.from(table.rows).map(row => Array.from(row.cells).map(cell => cell.innerText))')
            exclusoes = [data for data in tabelaOcorrencias if "Exclusao" in data[4]]
            data_fim = exclusoes[-1][6] if exclusoes else None

            # Adiciona os dados do vínculo à lista
            data_inicio = datetime.strptime(data_inicio, "%d/%m/%Y").strftime("%Y-%m-%d")
            data_fim = datetime.strptime(data_fim, "%d/%m/%Y").strftime("%Y-%m-%d") if data_fim else None
            vinculos.append({"vinculo": vinculo, "cargo": cargo, "data_inicio": data_inicio, "data_fim": data_fim})

        # Retorna a lista de vinculos
        return {"status": "success", "message": "Períodos encontrados com sucesso.", "periodos": vinculos}