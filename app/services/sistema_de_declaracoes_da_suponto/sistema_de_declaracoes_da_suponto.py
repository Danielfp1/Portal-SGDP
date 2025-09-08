# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import re
from datetime import datetime
import time
import shutil    
import webbrowser
import base64

# Imports de terceiros
from flask import session
from playwright.sync_api import sync_playwright, expect
from selenium.webdriver.common.by import By
from selenium.common.exceptions import ElementClickInterceptedException

# Imports locais
from app.config.requests import requests_session
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.selenium_utils import iniciar_chrome

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def inserir_declaracao_service(id, numero_processo, cpf_servidor, email, nome_servidor, periodos):
    """
    Serviço para inserir uma declaração.
    """

    declaracao = inserir_declaracao(numero_processo, cpf_servidor, nome_servidor, periodos)
    # ficha = inserir_ficha(numero_processo, cpf_servidor)
    incluir_documento_bloco(declaracao["data"]["DocumentoFormatado"])
    resultado = atualizar_dados(id, "Inserido no bloco", declaracao["data"]["IdDocumento"], declaracao["data"]["DocumentoFormatado"])
    return resultado


def enviar_email_service(id: int, processo: str, assunto: str, mensagem: str, para: str):
    """
    Serviço para concluir uma declaração de um servidor que não possui vínculo.
    """

    email = enviar_email(processo, assunto, mensagem, para)
    resultado = atualizar_dados(id, "Concluído", email_id=email["data"]["IdDocumento"], numero_email=email["data"]["DocumentoFormatado"])
    return resultado


def inserir_declaracao(numero_processo, cpf_servidor, nome_servidor, periodos):
    """
    Serviço para inserir uma declaração.
    """

    # Abre o layout base da declaração
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\declaracao-de-tempo-de-servico.html", 'r', encoding="utf-8") as file:
        corpo_texto =  file.read()

    # Inverte a ordem dos períodos para que o mais antigo fique em cima
    periodos.reverse()
    
    # Substitui os dados pessoais da pessoa em questão
    lista_vinculos = ""
    for periodo in periodos:
        if periodo["data_fim"]:
            lista_vinculos += f'<li style="margin-left: 100px;">{periodo['cargo']} - De: {datetime.strptime(periodo['data_inicio'], '%Y-%m-%d').strftime('%d/%m/%Y')} a {datetime.strptime(periodo['data_fim'], '%Y-%m-%d').strftime('%d/%m/%Y')}, vínculo [{periodo['vinculo']}].</li>'
        else:
            lista_vinculos += f'<li style="margin-left: 100px;">{periodo['cargo']} - De: {datetime.strptime(periodo['data_inicio'], '%Y-%m-%d').strftime('%d/%m/%Y')} e está ativo(a) desde então, vínculo [{periodo['vinculo']}].</li>'
    corpo_texto = corpo_texto.replace("%LISTA_VINCULOS%", lista_vinculos)
    corpo_texto = corpo_texto.replace("%NOME%", nome_servidor)
    corpo_texto = corpo_texto.replace("%CPF%", cpf_servidor)

    # Requisição para inserir a declaração
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento", json={
        "IdUnidade": 22416,
        "Documento": {
            "IdProcedimento": numero_processo,
            "Tipo": "G",
            "IdSerie":  457,
            "ConteudoSecoes": [
                {
                    "Nome": "Corpo do Texto",
                    "Conteudo": corpo_texto
                },
                {
                    "Nome": "Data",
                    "Conteudo": ""
                }
            ]
        }})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data


def inserir_ficha(numero_processo, cpf_servidor):

    # Lê o conteúdo do arquivo
    with open(os.path.abspath(os.path.join("tmp", "Sistema de Declarações da SUPONTO", f"ficha_financeira_{cpf_servidor}.pdf")), 'rb') as file:
        ficha_financeira = base64.b64encode(file.read()).decode('utf-8')

    # Requisição para inserir a ficha financeira
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento", json={
        "IdUnidade": 22416,
        "Documento": {
            "Tipo": "R",
            "IdProcedimento": numero_processo,
            "IdSerie":  613,
            "Data": datetime.now().strftime("%d/%m/%Y"),
            "Remetente": {
                "Nome": "PSGDP"
            },
            "NomeArquivo": "fichafinanceira.pdf",
            "Conteudo": ficha_financeira
        }})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data


def enviar_email(numero_processo: str, assunto: str, mensagem: str, para: str):

    # Requisição para enviar o email
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/enviar_email", json={
        "IdUnidade": 22416,
        "ProtocoloProcedimento": numero_processo,
        "De": "sei-noreply@seduc.go.gov.br",
        "Para": para,
        "CCO": "",
        "Assunto": assunto,
        "Mensagem": mensagem,
        "NivelAcesso": 0})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data


def incluir_documento_bloco(numero_documento):

    # Requisição para retificar a inscrição
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento_bloco", json={
        "IdUnidade": 22416,
        "IdBloco": 1382257,
        "ProtocoloDocumento": numero_documento
    })
    data = response.json()

    # Tenta o segundo bloco caso o primeiro esteja indisponível
    if data["status"] == "error" and "não pode estar disponibilizado." in data["traceback"]:
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento_bloco", json={
            "IdUnidade": 22416,
            "IdBloco": 1674009,
            "ProtocoloDocumento": numero_documento
        })
        data = response.json()

    # Gera um erro no caso de erro
    response.raise_for_status()

    # Retorna a resposta
    return data


def atualizar_dados(id: int, situacao: int, declaracao_id: int = None, numero_declaracao: int = None, ficha_financeira_id: int = None, numero_ficha_financeira: int = None, email_id: int = None, numero_email: int = None):

    # Envia a requisição de atualização
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_declaracoes_da_suponto/atualizar_dados",
                                    json={"id": id,
                                        "situacao": situacao,
                                        "numero_declaracao": numero_declaracao,
                                        "declaracao_id": declaracao_id,
                                        "numero_ficha_financeira": numero_ficha_financeira,
                                        "ficha_financeira_id": ficha_financeira_id,
                                        "email_id": email_id,
                                        "numero_email": numero_email})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data


def buscar_periodos_service(cpf: str) -> list[dict]:
    """
    Serviço para buscar os períodos de vínculos temporários de um servidor.
    """
    
    # Verifica se o chromium está instalado e instala se necessário pelo caminho C:\Users\02379883130\AppData\Local\ms-playwright
    if not os.path.exists(f"{os.getenv('USERPROFILE')}\\AppData\\Local\\ms-playwright"):
        
        # Copia de "Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\ms-playwright"
        shutil.copytree(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\ms-playwright", f"{os.getenv('USERPROFILE')}\\AppData\\Local\\ms-playwright")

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
        vinculos = []
        nome_servidor = ""
        
        if not dialog_listener or dialog_listener.message != "CPF inexistente ou Usuário não pode acessar dados desse CPF":
             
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
                vinculos.insert(0, {"vinculo": vinculo, "cargo": cargo, "data_inicio": data_inicio, "data_fim": data_fim})
        
        else:
            dialog_listener.dismiss()

        page.locator("frame[name=\"menu\"]").content_frame.get_by_text("Processamento").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Consultar Ficha Financeira").click()
        page.locator("frame[name=\"principal\"]").content_frame.get_by_text("Ficha Financeira Anual Completa").click()

        # Garante que o ano início seja 1900
        ano_inicio_box = page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="Ano Início:")
        ano_inicio_box.click()
        while ano_inicio_box.input_value() != "1900":
            ano_inicio_box.clear()
            ano_inicio_box.fill("1900")

        # Preenche o CPF
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("textbox", name="CPF:").fill(formatar_cpf(cpf))
        page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Consultar CPF").click()

        # Seleciona o resultado
        page.locator("frame[name=\"principal\"]").content_frame.locator("tbody[id=\"frCadastro:tbpessoasFisicas_data\"] tr").click()

        # Espera o download do PDF
        with page.expect_download() as download_info:
            page.locator("frame[name=\"principal\"]").content_frame.get_by_role("button", name="Gerar Relatório").click()
        page.wait_for_load_state("networkidle")

        # Limpa o diretório e escreve o novo arquivo no diretório especificado
        save_dir = os.path.join("tmp", session["sistema_atual"]["nome"])
        if os.path.exists(save_dir):
            shutil.rmtree(save_dir)
        os.makedirs(save_dir, exist_ok=True)

        # Salva o PDF baixado
        with open(download_info.value.path(), 'rb') as source_file:
            file_content = source_file.read()
        save_path = os.path.join(save_dir, f"ficha_financeira_{cpf}.pdf")
        with open(save_path, 'wb') as dest_file:
            dest_file.write(file_content)

        # Abre o PDF
        webbrowser.open(save_path)
        
        # Retorna a lista de vinculos
        return {"status": "success", "message": "Períodos encontrados com sucesso.", "periodos": vinculos, "nome": nome_servidor}