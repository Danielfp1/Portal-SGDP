# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import re
import sys
import subprocess
import traceback
from datetime import datetime
import time
import shutil
import json       
import webbrowser

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from playwright.sync_api import sync_playwright, expect
from selenium.webdriver.common.by import By
from selenium.common.exceptions import ElementClickInterceptedException

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.selenium_utils import iniciar_chrome
from app.utils.sei_utils import alterar_documento, anexar_pdf, assinar_documento, buscar_processo, concluir_processo, enviar_email, incluir_documento, reabrir_processo, realizar_login, salvar_documento, trocar_unidade, verificar_por_aviso, verificar_se_processo_esta_aberto

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def inserir_declaracao_service(numero_processo, cpf_servidor, email, nome_servidor, nao_possui_vinculos_temporarios_com_seduc, periodos):
    """
    Serviço para inserir uma declaração.
    """

    with iniciar_chrome() as driver:
        realizar_login(driver)
        try:
            trocar_unidade(driver, "SEDUC/GEFOP-11159")
            buscar_processo(driver, numero_processo)
        except ElementClickInterceptedException:
            verificar_por_aviso(driver)
            trocar_unidade(driver, "SEDUC/GEFOP-11159")
            buscar_processo(driver, numero_processo)
        reabrir_processo(driver)

        if nao_possui_vinculos_temporarios_com_seduc:
            enviar_email(driver, email, "Declaração", "Não possui vínculo temporário com a SEDUC.")
        else:
            numero_ficha_financeira = anexar_pdf(driver, os.path.abspath(os.path.join("tmp", "Sistema de Declarações da SUPONTO", f"ficha_financeira_{cpf_servidor}.pdf")), "Ficha Financeira")
            numero_documento = incluir_documento(driver, "Declaração", "Público", modeloDoc="72597882")
            html = gerar_html_declaracao(nome_servidor, cpf_servidor, periodos)
            alterar_documento(driver, html, """<p style="text-align: right;">Goiânia, data da assinatura eletrônica.</p>""")
            salvar_documento(driver)
            assinar_documento(driver, "Gerente", os.getenv("USUARIO_SEI_GERENTE_GEFOP"), os.getenv("SENHA_SEI_GERENTE_GEFOP"))
            enviar_email(driver, email, "Declaração", "Segue a declaração, conforme solicitada.", f"{numero_documento}")

        concluir_processo(driver)
        if "SEDUC/SUPONTO-22416" in verificar_se_processo_esta_aberto(driver):
            concluir_processo(driver, True, "SEDUC/SUPONTO-22416", numero_processo)
        time.sleep(3)


def buscar_periodos_service(cpf: str) -> list[dict]:
    """
    Serviço para buscar os períodos de vínculos temporários de um servidor.
    """
    
    # Verifica se o chromium está instalado e instala se necessário pelo caminho C:\Users\02379883130\AppData\Local\ms-playwright
    if not os.path.exists(f"{os.getenv('USERPROFILE')}\\AppData\\Local\\ms-playwright"):
        
        # Copia de "Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\ms-playwright"
        shutil.copytree(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\ms-playwright", f"{os.getenv('USERPROFILE')}\\AppData\\Local\\ms-playwright")

    with sync_playwright() as playwright:

        # Configura o navegador
        browser = playwright.chromium.launch(headless=False, executable_path=f"{os.getenv('USERPROFILE')}\\AppData\\Local\\ms-playwright\\chromium-1155\\chrome-win\\chrome.exe")
        context = browser.new_context()
        page = context.new_page()

        # Configura o listener de diálogo
        dialog_listener = None
        def dont_ignore_dialog(dialog):
            nonlocal dialog_listener
            dialog_listener = dialog
        page.on("dialog", dont_ignore_dialog)

        pending_request = None
        def on_request(request):
            nonlocal pending_request
            if request.url == "https://srh.go.gov.br/srh/servlet/control?cmd=ConsOcorrencia":
                pending_request = True
        def on_response(response):
            nonlocal pending_request
            if pending_request:
                pending_request = False
        def on_request_finished(request):
            nonlocal pending_request
            if pending_request:
                pending_request = False
        page.on("request", on_request)
        page.on("response", on_response)
        page.on("requestfinished", on_request_finished)
        page.on("requestfailed", on_request_finished)

        # Faz login no portal
        page.goto("https://portal.go.gov.br/cas/login?TARGET=https%3A%2F%2Fportal.go.gov.br%2Fpas-acesso-app%2Fapp%2F#/apps")
        page.get_by_role("textbox", name="Usuário ou CPF").fill(os.getenv("usuario_Expresso"))
        page.get_by_role("textbox", name="Senha").fill(os.getenv("senha_Expresso"))
        page.get_by_role("button", name=" Entrar").click()
        page.get_by_role("button", name="Pular").click()
        page.get_by_role("link", name=" RHNet Sistema de Recursos").click()
                
        # Navega para a página de consulta de ocorrências
        page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Cadastro").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consulta Ocorrências").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox").fill(formatar_cpf(cpf))
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()
        page.wait_for_load_state("networkidle")

        # Verifica se houve um alerta
        if dialog_listener:
            message = dialog_listener.message
            dialog_listener.dismiss()
            return {"status": "success", "message": message, "periodos": []}
        
        # Pega o nome do servidor
        nome_servidor = page.locator("frame[name=\"principal\"]").content_frame.locator("input[name=\"nome\"]").input_value()

        # Busca as opções de vínculo
        options = page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"] option")
        count = options.count()
        vinculos = []
        for i in range(1, count):

            # Seleciona a opção de vínculo
            option = options.nth(i)
            text = option.inner_text()

            # Verifica se o cargo é de acerto
            if "ACERTO" in text or " 84 " in text:
                continue

            # Verifica se o cargo é temporário
            if not "Temp" in text and not "C.T." in text:
                continue

            # Pega os dados da opção de vínculo
            vinculo = option.get_attribute("value")
            if any(v['vinculo'] == vinculo for v in vinculos):
                continue # Pula se esse vínculo já estiver na lista
            
            data_inicio = text.split(" - ", 1)[0]
            cargo = text.split(" - ", 1)[1]
            cargo = re.sub(r'\s*\[\d+\]\s*$', '', cargo).strip()  # regex pra remover qualquer [vínculo] que tem no final do nome

            # Seleciona a opção de vínculo
            try:
                page.locator("frame[name=\"principal\"]").content_frame.locator("select[name=\"codVinculo\"]").select_option(vinculo, timeout=5000)
                page.locator("frame[name=\"principal\"]").content_frame.get_by_role("cell", name="Todas Consultar").get_by_role("button").click()
            except:
                pass
            page.wait_for_load_state("networkidle")
            if pending_request is None or pending_request:
                time.sleep(1)
        
            # Busca a data de término do vínculo na tabela de ocorrências. Não é preciso se preocupar com ocorrências de exclusão de funções comissionadas, pois se trata de contratos temporários.
            tabelaOcorrencias = page.locator("frame[name=\"principal\"]").content_frame.locator("[class=\"gridRh\"] tbody")\
                .evaluate('table => Array.from(table.rows).map(row => Array.from(row.cells).map(cell => cell.innerText))')
            exclusoes = [data for data in tabelaOcorrencias if "Exclusao" in data[4]]
            data_fim = exclusoes[-1][6] if exclusoes else None

            # Adiciona os dados do vínculo à lista
            data_inicio = datetime.strptime(data_inicio, "%d/%m/%Y").strftime("%Y-%m-%d")
            data_fim = datetime.strptime(data_fim, "%d/%m/%Y").strftime("%Y-%m-%d") if data_fim else None
            vinculos.append({"vinculo": vinculo, "cargo": cargo, "data_inicio": data_inicio, "data_fim": data_fim})

        # Busca a ficha financeira
        page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Processamento").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consultar Ficha Financeira").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Ficha Financeira Anual Completa").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="Ano Início:").click()
        while page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="Ano Início:").input_value() != "1900":
            page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="Ano Início:").clear()
            page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="Ano Início:").fill("1900")
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="CPF:").fill(formatar_cpf(cpf))
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()
        page.locator("frame[name=\"principal\"]").content_frame.locator("tbody[id=\"frCadastro:tbpessoasFisicas_data\"] tr").click()
        with page.expect_download() as download_info:
            page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Gerar Relatório").click()
        page.wait_for_load_state("networkidle")
        
        # Limpa o diretório e escreve o novo arquivo no diretório especificado
        save_dir = os.path.join("tmp", session["sistema_atual"]["nome"])
        if os.path.exists(save_dir):
            shutil.rmtree(save_dir)  # Remove todos os arquivos e subpastas
        os.makedirs(save_dir, exist_ok=True)  # Recria o diretório limpo
        with open(download_info.value.path(), 'rb') as source_file:
            file_content = source_file.read()
        save_path = os.path.join(save_dir, f"ficha_financeira_{cpf}.pdf")
        with open(save_path, 'wb') as dest_file:
            dest_file.write(file_content)

        # Abre o PDF
        webbrowser.open(save_path)

        # Retorna a lista de vinculos
        return {"status": "success", "message": "Períodos encontrados com sucesso.", "periodos": vinculos, "nome": nome_servidor}
    

def gerar_html_declaracao(nome_servidor: str, cpf_servidor: str, periodos: list[dict]) -> str:
    """
    Gera o HTML da declaração no novo formato especificado
    """
    periodos = sorted(periodos, key=lambda x: x["data_inicio"])
    
    html = """
    <body contenteditable="true" class="cke_editable cke_editable_themed cke_contents_ltr cke_show_borders" spellcheck="true" style="height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1);">
        <style>
            body {font-family: Times; font-size: 11pt;} 
            .Texto_Justificado_Recuo_Primeira_Linha {
                text-align: justify;
                text-indent: 50px;
                margin-bottom: 0;
                margin-top: 0;
            }
        </style>
        <div style="border: 1px solid #000; margin-left: auto; margin-right: 30px; text-align: center; max-width: 350px;">
            <div style="font-size: 18px">01.409.705/0001-20</div>
            <div style="font-size: 14px">SECRETARIA DE ESTADO DA EDUCAÇÃO</div>
            <div style="font-size: 14px">5ª Avenida nº 212, Qd. 71 Lt. 10 – Setor Leste Vila Nova</div>
            <div style="font-size: 14px;">Goiânia – GO – CEP: 64.643-030 GOIÂNIA - GO</div>
        </div>
        <br />
        <br />
        <br />
        <br />
        <p class="Texto_Justificado_Recuo_Primeira_Linha">
            Declaramos para os devidos fins que, %NOME%, inscrito(a) no CPF sob nº %CPF%, prestou serviços nesta Pasta, em regime Contrato Temporário, anteriormente regida pela Lei nº 13.664, de 27 de julho de 2000, atualmente revogada pela Lei nº 20.918, de 21 de dezembro de 2020, pelo período compreendido:
        </p>
        %PERIODOS%
        <br/>
        <p style="text-align: center">TÂNIA CRISTINA ARAÚJO DA SILVA SOUZA</p>
        <p style="text-align: center; font-size: 14px">Gerente da Folha de Pagamento e Registros Funcionais</p>
        <br/>
        <sup>Nota:</sup>
        <ul>
            <li>
                <sup style="font-size: 12px">
                A Gerência de Folha de Pagamento e Registros Funcionais da Secretaria de Estado da Educação de Goiás, informa que esta declaração não comprova desempenho de função de magistério, principalmente função de regência de classe, sendo necessário que o(a) interessado(a) requeira declaração de desempenho da função específica junto à Unidade Escolar em que desempenhou suas atividades laborais.
                </sup>
            </li>
        </ul>
    </body>
    """
    
    # Substitui os placeholders básicos
    html = html.replace("%NOME%", nome_servidor)
    html = html.replace("%CPF%", cpf_servidor)
    
    # Gera os períodos formatados
    periodos_html = []
    for periodo in periodos:
        data_inicio = datetime.strptime(periodo["data_inicio"], "%Y-%m-%d").strftime("%d/%m/%Y")
        data_fim = datetime.strptime(periodo["data_fim"], "%Y-%m-%d").strftime("%d/%m/%Y") if periodo["data_fim"] else ""
        vinculo = periodo["vinculo"]
        
        if data_fim:
            periodo_html = f'<p class="Texto_Justificado_Recuo_Primeira_Linha">• {periodo["cargo"]}, no período de: {data_inicio} a {data_fim}, vínculo [{vinculo}].</p>'
        else:
            periodo_html = f'<p class="Texto_Justificado_Recuo_Primeira_Linha">• {periodo["cargo"]}, no período de: {data_inicio}, e está ativo(a) desde então, vínculo [{vinculo}].</p>'
        
        periodos_html.append(periodo_html)
    
    html = html.replace("%PERIODOS%", "\n".join(periodos_html))
    
    return html