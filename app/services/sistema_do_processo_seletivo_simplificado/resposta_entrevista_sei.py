from app.utils.selenium_utils import iniciar_chrome
from app.utils.sei_utils import realizar_login, trocar_unidade, buscar_processo, incluir_documento, salvar_documento
from selenium.webdriver.common.by import By
import time
import json
import os
from app.config.requests import requests_session
from flask import render_template

motivos_negativa_entrevista = {
    "Não compareceu" : "Item 10.2.2.3: Será considerado 'Inapto' o candidato que não comparecer à entrevista agendada pela Secretaria de Estado da Educação.",
    "Não compareceu na CRE" : "Item 10.2.2.3: Será considerado 'Inapto' o candidato que não comparecer à Coordenação Regional de Educação, não for aprovado na entrevista ou não comprovar, com documentação original, de acordo com solicitado neste Edital, os requisitos para a contratação.",
    "Requisitos" : "Item 10.2.2.4: Será considerado “Inapto” o candidato que não atender aos requisitos do item 15.5.",
    "Requisitos Contrato" : "Não ter atendido ao disposto no Item 4 - Dos Requisitos para Contratação Temporária.",
    "Documentos inválidos" : "Na situação em restar comprovada, pela Seduc, a utilização de documentos comprobatórios falsos ou inválidos, utilizados pelo candidato para aprovação na Análise Curricular, assim como declaração falsa em qualquer documento, o candidato não será contratado ou terá o seu contrato rescindido a qualquer tempo, sem prejuízo das demais sanções cabíveis.",
    "Não comprovou graduação" : "Item 13.1.5: Não comprovar o requisito previsto para a função temporária escolhida, conforme a tabela constante no subitem 11.9.5 do Edital n.º 020/2024.",
    "Improbidade administrativa" : "Item 16.2: Enquadrar-se nos impedimentos previstos no Decreto Estadual nº 7.587/2012.",
}

def despacho_entrevista_sei (processo_sei, id_solicitacao, resultado_entrevista, motivo: str = None):
    """
    Despacha a o resultado da entrevista para o SEI 

    args:
        - candidato: dict com os dados do candidato
        - resultado_entrevista: str com o resultado da entrevista
    
    return:
        - texto do despacho para encaminhamento no email
    """
    
    try:
        response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_do_processo_seletivo_simplificado/get_solicitacao_by_id", json={"solicitacao_id": id_solicitacao})
        response.raise_for_status()
        json = response.json()
    except:
        return render_template('ERRO: Falha no processamento de dados.') 

    Candidato = json['data']['convocacao']['inscricao']  
    Regiao = json['data']['regiao']['municipio']

    html = criar_html_entrevista_sei(Candidato, Regiao, resultado_entrevista, motivo)
    browser = iniciar_chrome()  
    realizar_login (browser)
    trocar_unidade (browser, "SEDUC/SGDP-15916")
    buscar_processo (browser, processo = processo_sei)
    incluir_documento (browser, tipoDoc = "Despacho", acesso = "Restrito", hipoteseLegal = "Outras Hipóteses (Art. 55, III da Instrução Normativa nº 008/2017)", nomeDoc = "Parecer da entrevista")
    preencher_html(browser, html)
    salvar_documento(browser)
    browser.close()
    return True
    

def criar_html_entrevista_sei (Candidato, Regiao, resultado_entrevista, motivo: str = None) -> str:
    """
    Cria o html com o resultado da entrevista para ser enviado por email

    args:
        - candidato: dict com os dados do candidato
        - resultado_entrevista: str com o resultado da entrevista
    
        return:
        - html do despacho 
    """

    nomeCandidato = Candidato['nome']
    inscricaoCandidato = Candidato['inscricao']
    cre = Regiao['coordenacao_regional']
    html = """<body contenteditable='true' class='cke_editable cke_editable_themed cke_contents_ltr' spellcheck='true' style='height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;'>
    <style>p {margin-bottom: 0; margin-top: 0;} table {width: 85%; border-collapse: collapse; margin-left: auto; margin-right: auto;font-family: Arial; font-size: 10pt;} td {width: 33%; padding: 3px 3px 3px 3px;} body {font-family: Arial; font-size: 10pt;} .centered-paragraph {width: 100%; margin-left:auto; margin-right: auto;}th:nth-child(1), td:nth-child(1) { width: 2%; }th:nth-child(2), td:nth-child(2) { width: 15%; }th:nth-child(3), td:nth-child(3){ width: 10%; }th:nth-child(4), td:nth-child(4) { width: 38%; }th:nth-child(5), td:nth-child(5) { width: 9%; }th:nth-child(6), td:nth-child(6) { width: 8%; }th:nth-child(7), td:nth-child(7) { width: 8%; }@media print {thead { display: table-row-group; }table { page-break-inside: auto; }tbody { page-break-before: auto; }}</style><br>
    """
    if resultado_entrevista == 'Aprovado na entrevista':
        html += f"<p style='text-indent: 50px; text-align: justify;'>A Secretaria de Estado da Educação, informa que, o(a) candidato(a) <b>{nomeCandidato}</b>, inscrição n.º  <b>{inscricaoCandidato}</b>, foi <b>APROVADO</b> no Processo Seletivo Simplificado n.º 020/2024, da Secretaria de Estado da Educação, estando <b>APTO</b> à contratação imediata.</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>Sendo assim, requer que o candidato compareça imediatamente à Coordenação Regional de Educação de {cre}, para apresentação de documentação pertinentes à formalização da contratação com a Secretaria de Estado da Educação.</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>Não havendo nada mais a declarar, encerra o expediente.</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>Goiânia, data da assinatura eletrônica</p>"
    elif resultado_entrevista == 'Reprovado na entrevista':
        html += f"<p style='text-indent: 50px; text-align: justify;'>A Secretaria de Estado da Educação, informa que, o(a) candidato(a) <b>{nomeCandidato}</b>, inscrição n.º  <b>{inscricaoCandidato}</b>, foi <b>REPROVADO</b> no Processo Seletivo Simplificado n.º 020/2024, da Secretaria de Estado da Educação, estando <b>INAPTO</b> à contratação, conforme o item abaixo:</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>- {motivos_negativa_entrevista[motivo]}.</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>Não havendo nada mais a declarar, encerra o expediente.</p>"
        html += f"<p style='text-indent: 50px; text-align: justify;'>Goiânia, data da assinatura eletrônica</p>"
    
    return html

def preencher_html(browser, html):
    """
    Preenche o html no corpo do documento no SEI
    """
    browser.switch_to.default_content()
    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Endereçamento-assunto']")
    browser.switch_to.frame(iframe)
    browser.execute_script(f"""
                        var htmlContent = document.body.innerHTML;
                        htmlContent = htmlContent.replace(/Assunto:/g, 'Assunto: Parecer da entrevista');
                        document.body.innerHTML = htmlContent;
                        """)
    time.sleep(1)
    browser.switch_to.default_content()

    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Corpo do Texto']")
    browser.switch_to.frame(iframe)
    html_certo = json.dumps(html)
    browser.execute_script(f"document.body.innerHTML = {html_certo};")
    time.sleep(1)
    browser.switch_to.default_content()

    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Data do Documento']")
    browser.switch_to.frame(iframe)
    browser.execute_script(f"document.body.innerHTML = '';")
    time.sleep(1)
    browser.switch_to.default_content()

    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Nome e cargo/função do servidor']")
    browser.switch_to.frame(iframe)
    browser.execute_script(f"document.body.innerHTML = '';")
    time.sleep(1)
    browser.switch_to.default_content()
