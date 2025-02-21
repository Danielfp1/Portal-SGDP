# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback
from datetime import datetime
import time
import shutil
import json

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from playwright.sync_api import sync_playwright, expect

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def mudar_unidade_sei_playwright(page, unidade):
    """
    Função para mudar a unidade no SEI.
    """

    if page.locator("#lnkInfraUnidade").first.text_content() != unidade:
        page.evaluate("""document.querySelector("#lnkInfraUnidade").click();""")
        page.locator("#divInfraAreaTabela").get_by_text(unidade).click()


def buscar_processo_sei_playwright(page, numero_processo):
    """
    Função para buscar um processo no SEI.
    """

    page.get_by_role("textbox", name="Pesquisar...").fill(numero_processo)
    page.get_by_role("img", name="Pesquisa Rápida").click()
    

def inserir_declaracao_service(numero_processo, cpf_servidor, email, nome_servidor, nao_possui_vinculos_temporarios_com_seduc, periodos):
    """
    Serviço para inserir uma declaração.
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

        # Faz login no SEI
        page.goto("https://sei.go.gov.br/sei/modulos/goias/login-sei/MdGoiasLoginSEI.php?acao=md_goias_login_SEI&sigla_orgao_sistema=GOVERNADORIA&sigla_sistema=SEI&infra_url=L3NlaS8=")
        page.get_by_role("textbox", name="Usuário").fill(os.getenv("usuario_SEI"))
        page.get_by_role("textbox", name="Senha").fill(os.getenv("senha_SEI"))
        page.locator("#selOrgao").select_option("6")
        page.get_by_role("button", name="ACESSAR").click()

        try:

            # Aguarda o login
            expect(page.get_by_role("textbox", name="Pesquisar...")).to_have_count(1)

            # Tenta fechar a janela de aviso, se houver
            if page.locator("iframe[name=\"modal-frame\"]").is_visible():
                page.get_by_role("img", name="Fechar janela (ESC)").click()

            mudar_unidade_sei_playwright(page, "SEDUC/GEFOP-11159")
            buscar_processo_sei_playwright(page, numero_processo)
            page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_role("link", name="Enviar Processo").click()
            page.evaluate("""document.querySelector("#selUnidades").appendChild(new Option("11159", "SEDUC/GEFOP-11159 - GERÊNCIA DE FOLHA DE PAGAMENTO E REGISTROS FUNCIONAIS"));""")

        except:

            # Tenta fechar a janela de aviso, se houver
            if page.locator("iframe[name=\"modal-frame\"]").is_visible():
                page.get_by_role("img", name="Fechar janela (ESC)").click()

            # Muda de unidade
            if page.locator("#lnkInfraUnidade").first.text_content() != "SEDUC/GEFOP-11159":
                page.evaluate("""document.querySelector("#lnkInfraUnidade").click();""")
                page.locator("#divInfraAreaTabela").get_by_text("SEDUC/GEFOP-11159").click()

            # Abre uma declaração no processo
            page.get_by_role("textbox", name="Pesquisar...").fill(numero_processo)
            page.get_by_role("img", name="Pesquisa Rápida").click()

        
        # Inclui um documento
        try:
            page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_role("link", name="Incluir Documento").click()
        except:

            # Envia o processo para a GEFOP
            mudar_unidade_sei_playwright(page, "SEDUC/SUPONTO-22416")
            buscar_processo_sei_playwright(page, numero_processo)
            page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_role("link", name="Incluir Documento").click()
            page.locator("id=ancUnidadesTramitacao").click()

        page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_role("link", name="Declaração", exact=True).click()
        page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_text("Documento Modelo").click()
        page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.locator("#txtProtocoloDocumentoTextoBase").fill("65890704")
        page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.get_by_text("Público").click()
        with page.expect_popup() as page1_info:
            page.locator("iframe[name=\"ifrVisualizacao\"]").content_frame.locator("#divInfraBarraComandosInferior").get_by_role("button", name="Salvar").click()
        page1 = page1_info.value

        # Substitui alguns valores na página
        html = """<body contenteditable="true" class="cke_editable cke_editable_themed cke_contents_ltr cke_show_borders" spellcheck="true" style="height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;"><style>p {margin-bottom: 0; margin-top: 0;} table {width: 100%; border-collapse: collapse; margin-left: auto; margin-right: auto;} td {width: 33%; padding: 3px 3px 3px 3px; border: 1px solid black;} body {font-family: Calibri; font-size: 11pt;} .centered-paragraph {width: 100%; margin-left:auto; margin-right: auto;}</style><br>
                    <p style="text-indent: 50px;">Declaramos para os devidos fins que, %NOME%, inscrito(a) no CPF sob nº %CPF%, prestou serviços nesta Pasta, em regime Contrato Temporário, anteriormente regida pela Lei nº 13.664, de 27 de julho de 2000, atualmente revogada pela Lei nº 20.918, de 21 de dezembro de 2020, pelo período compreendido:</p>
                    %PERIODOS%
                    <br><br>
                    <br>
                    <p style="text-align: center;"><b>TÂNIA CRISTINA ARAÚJO DA SILVA SOUZA</b></p>
                    <p style="text-align: center;">Gerente da Folha de Pagamento e Registros Funcionais</p>
                    <br>
                    <p style="text-align: right;">Goiânia, data da assinatura eletrônica.</p>
                </body>
        """
        html = html.replace("%NOME%", nome_servidor)
        html = html.replace("%CPF%", cpf_servidor)
        contratos = "<ul>"
        for periodo in periodos:
            data_inicio = datetime.strptime(periodo["data_inicio"], "%Y-%m-%d").strftime("%d/%m/%Y")
            data_fim = datetime.strptime(periodo["data_fim"], "%Y-%m-%d").strftime("%d/%m/%Y") if periodo["data_fim"] else ""
            if not periodo["data_fim"]:
                contratos = contratos + f"""<p>• {periodo["cargo"]} - {data_inicio}.</p>
                <p>Estando ativo(a) no cargo de {periodo["cargo"]}, desde {data_inicio}.</p>"""
            else:
                contratos = contratos + f"""<li>{periodo["cargo"]} - {data_inicio} a {data_fim}.</li>"""
        html = html.replace("%PERIODOS%", contratos + "</ul>")
        element = page1.locator('[title="Corpo do Texto"]')
        element.evaluate(f"element => element.setAttribute('srcdoc', {json.dumps(html)})")

        # Espera para salvar corretamente
        time.sleep(2)

        # Salva a declaração
        page1.get_by_role("button", name="Salvar").click()

        # Busca o número do documento no título da página
        numero_documento =  page1.title().split(" - ")[1]

        # Assina o documento
        page1.get_by_role("button", name="Assinar").click()
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Assinante:").click()
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Assinante:").fill("")
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Assinante:").press("CapsLock")
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Assinante:").fill("TANIA CRISTIN")
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("link", name="TANIA CRISTINA ARAUJO DA SILVA SOUZA (taniacristina)").click()
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_label("Cargo / Função:").select_option("Gerente")
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Senha").click()
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("textbox", name="Senha").fill("●●●●●6")
        page1.locator("iframe[name=\"modal-frame\"]").content_frame.get_by_role("button", name="Assinar").click()
        page1.wait_for_event("close")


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
        save_path = os.path.join(save_dir, download_info.value.suggested_filename)
        with open(save_path, 'wb') as dest_file:
            dest_file.write(file_content)

        # Retorna a lista de vinculos
        return {"status": "success", "message": "Períodos encontrados com sucesso.", "periodos": vinculos, "nome": nome_servidor}