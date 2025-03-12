from app.utils.selenium_utils import iniciar_chrome
from app.utils.sei_utils import realizar_login, trocar_unidade, buscar_processo, incluir_documento, salvar_documento
from selenium.webdriver.common.by import By
import time
import json
import os
from app.config.requests import requests_session
from flask import render_template


def despacho_entrevista_sei (id_processo, processo_sei, id_solicitacao, resultado_entrevista, motivo: str = None):
    """
    Despacha a o resultado da entrevista para o SEI 

    args:
        - candidato: dict com os dados do candidato
        - resultado_entrevista: str com o resultado da entrevista
    
    return:
        - texto do despacho para encaminhamento no email
    """
    try:
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/sistema_do_processo_seletivo_simplificado_consultas_api/solicitacoes_by_processo_id_and_query", params={"processo_id": id_processo})
        response.raise_for_status()
        json = response.json()
    except:
        return render_template('ERRO: Falha no processamento de dados.') 

    Candidatos = json['data']['inscricoes']
    #TODO: Filtrar pelo id da solicitação -> pegar ultima solicitacao da convocação

    html = criar_html_entrevista_sei(Candidato, resultado_entrevista, motivo)
    browser = iniciar_chrome()  
    realizar_login (browser)
    trocar_unidade (browser, "SEDUC/SGDP-15916")
    buscar_processo (browser, processo = processo_sei)
    incluir_documento (browser, tipoDoc = "Despacho", acesso = "Restrito", hipoteseLegal = "Outras Hipóteses (Art. 55, III da Instrução Normativa nº 008/2017)", nomeDoc = "Parecer da entrevista")
    preencher_html(browser, html[0])
    salvar_documento(browser)
    browser.close()
    return html[1]
    

def criar_html_entrevista_sei (Candidato, resultado_entrevista, motivo: str = None) -> str:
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
    #TODO: Adicionar campo data da entrevista no modal
    dataEntrevista = data_entrevista
    html = """<body contenteditable='true' class='cke_editable cke_editable_themed cke_contents_ltr' spellcheck='true' style='height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;'>
    <style>p {margin-bottom: 0; margin-top: 0;} table {width: 85%; border-collapse: collapse; margin-left: auto; margin-right: auto;font-family: Arial; font-size: 8pt;} td {width: 33%; padding: 3px 3px 3px 3px;} body {font-family: Arial; font-size: 8pt;} .centered-paragraph {width: 100%; margin-left:auto; margin-right: auto;}th:nth-child(1), td:nth-child(1) { width: 2%; }th:nth-child(2), td:nth-child(2) { width: 15%; }th:nth-child(3), td:nth-child(3){ width: 10%; }th:nth-child(4), td:nth-child(4) { width: 38%; }th:nth-child(5), td:nth-child(5) { width: 9%; }th:nth-child(6), td:nth-child(6) { width: 8%; }th:nth-child(7), td:nth-child(7) { width: 8%; }@media print {thead { display: table-row-group; }table { page-break-inside: auto; }tbody { page-break-before: auto; }}</style><br>
    """

    html += f"<p style='text-indent: 50px; text-align: justify;'>O presente parecer refere-se à entrevista realizada com o(a) candidato(a) {nomeCandidato}, inscrito(a) sob o número {inscricaoCandidato}, no dia {dataEntrevista}, como parte do processo seletivo conduzido pela Secretaria de Estado de Educação (Seduc)</p>"
    email_texto = f"Prezado(a) {nomeCandidato},\n\n"
    if resultado_entrevista == 'aprovado':
        html += f"<p style='text-indent: 50px; text-align: justify;'>A entrevista, de caráter eliminatório, foi realizada em conformidade com o item 10.2.2 do edital do processo seletivo. O(a) candidato(a) foi considerado(a) apto(a) para prosseguir no processo seletivo e eventual contratação.</p>"
        email_texto += f"Parabéns! Você foi aprovado(a) na entrevista do processo seletivo simplificado da Seduc. Aguarde o próximo contato para a continuidade do processo."
    else:
        html += f"<p style='text-indent: 50px; text-align: justify;'>A entrevista, de caráter eliminatório, foi realizada em conformidade com o item 10.2.2 do edital do processo seletivo. O(a) candidato(a) foi considerado(a) inapto(a) para prosseguir no processo seletivo e eventual contratação. {motivo}</p>"
        email_texto += f"Infelizmente, você não foi aprovado(a) na entrevista do processo seletivo simplificado da Seduc. {motivo}"
    html += "<br><p style='text-align: center;'>Equipe de Avaliação</p>"
    email_texto += "\n\nAtenciosamente,\nEquipe de Avaliação"
    
    return html, email_texto

def preencher_html(browser, html):
    """
    Preenche o html no corpo do documento no SEI
    """
    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Endereçamento-assunto']")
    browser.switch_to.frame(iframe)
    browser.execute_script(f"""
                        var htmlContent = document.body.innerHTML;
                        htmlContent = htmlContent.replace(Assunto:, 'Assunto: Parecer da entrevista');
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