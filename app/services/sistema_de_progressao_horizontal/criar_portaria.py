import os
from app.config.requests import requests_session
from flask import render_template
import pandas as pd
import locale
from datetime import datetime
from dateutil.relativedelta import relativedelta
import pdfkit

def criar_portaria (processo_sei: str):
    """
    Funcao para criar a portaria no SEI e gerar docx dela.
    """
    criar_docx (processo_sei)

def criar_docx(processo_sei: str):
    caminho_arquivo = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    html_content = criar_html(processo_sei)
    
    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(html_content)

def criar_html(SEI: str) -> str:
    htmlPortaria = ""
    htmlPortaria = htmlPortaria + inicio_portaria (SEI)
    htmlPortaria = htmlPortaria + tabelas_grupos ()
    htmlPortaria = htmlPortaria + finalizacao_portaria ()
    return htmlPortaria

def inicio_portaria (SEI):
    string_inicio = """<body contenteditable='true' class='cke_editable cke_editable_themed cke_contents_ltr cke_show_borders' spellcheck='true' style='height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;'>
    <style>p {margin-bottom: 0; margin-top: 0;} table {width: 100%; border-collapse: collapse; margin-left: auto; margin-right: auto;font-family: Calibri; font-size: 8pt;} td {width: 33%; padding: 3px 3px 3px 3px; border: 1px solid black;} body {font-family: Calibri; font-size: 8pt;} .centered-paragraph {width: 100%; margin-left:auto; margin-right: auto;}th:nth-child(1), td:nth-child(1) { width: 2%; }th:nth-child(2), td:nth-child(2) { width: 15%; }th:nth-child(3), td:nth-child(3){ width: 10%; }th:nth-child(4), td:nth-child(4) { width: 38%; }th:nth-child(5), td:nth-child(5) { width: 9%; }th:nth-child(6), td:nth-child(6) { width: 8%; }th:nth-child(7), td:nth-child(7) { width: 8%; }</style><br><p style='text-align: center;'>
    <p style='text-indent: 50px;'>A SECRETÁRIA DE ESTADO DA EDUCAÇÃO, no uso de suas atribuições legais que lhe são conferidas, considerando a documentação constante nos autos do processo nº """ + SEI + """, e nos termos do Art. 76, da Lei nº 13.909 de 25 de setembro de 2001, regulamentada pelo Decreto nº 5.601/2002, alterada pela Lei nº 17.079/2010 e pela Lei nº 23.068/2024,</p>
    <br><p style='text-indent: 50px;'><b>RESOLVE</b></p>
    """
    return string_inicio

def tabelas_grupos ():
    Registros = pd.read_excel(os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx'), engine='openpyxl') 
    inicio_tabela = "<table border='1'><thead><tr><th>Nº DE ORDEM</th><th>CPF</th><th>VÍNCULO</th><th>NOME SERVIDOR</th><th>CARGO ATUAL</th><th>REFERÊNCIA FUNCIONAL ATUAL</th><th>REFERÊNCIA FUNCIONAL A PROGREDIR</th></tr></thead><tbody>"
    cargos = { 
    1: "P-I", 2: "P-II", 3: "P-III",
    4: "P-IV", 5: "PA-A", 6: "PA-B",
    7: "PA-C", 8: "PA-D", 9: "AAE-T", }
    cargos_extensos = {
    1: "Cargo: Professor - I", 2: "Cargo: Professor - II", 3: "Cargo: Professor - III",
    4: "Cargo: Professor - IV", 5: "Cargo: Professor Assistente A", 6: "Cargo: Professor Assistente B",
    7: "Cargo: Professor Assistente C", 8: "Cargo: Professor Assistente D", 9: "Cargo: Agente Administrativo Educacional Técnico", }
    html_tabelas = ""
    html = ""
    for i in range(1,10):
        j = 1
        df_cargo = Registros[Registros['cargo'] == cargos.get(i)]
        if len(df_cargo) > 0: 
            html = f"<br><br><p style='text-align: center;'><b>{cargos_extensos.get(i)}</b><br>"
            html = html + inicio_tabela
            for dados in df_cargo.itertuples():
                html = html + f"<tr><td>{j}</td><td>{dados.cpf[:3] + ".***.***-" + dados.cpf[12:]}</td><td>156261</td><td>{dados.nome}</td><td>{dados.cargo}</td><td>{dados.referencia_atual}</td><td>{dados.nova_referencia}</td></tr>"
                j += 1
            html = html + "</tbody></table>"
        html_tabelas = html_tabelas + html
        html = ""
    
    return html_tabelas

def finalizacao_portaria ():
    locale.setlocale(locale.LC_TIME, 'pt_BR.utf8')  # Configura para português
    proximo_mes = (datetime.now() + relativedelta(months=1)).strftime("%B") # proximo mes escrito
    proximo_mes_data = datetime.now() + relativedelta(months=1)
    ano_proximo_mes = proximo_mes_data.year # ano escrito

    string_final = f"""<br><p style='text-indent: 50px;'>Art. 2º A progressão de que trata o artigo anterior tem efeitos financeiros sob a remuneração, a partir de 1º de {proximo_mes} de {ano_proximo_mes}.</p>
    <br><p style='text-indent: 50px;'>Art. 3º Esta Portaria inicia sua vigência consoante a data estipulada no Art. 2º do presente.</p>
    <br><p style='text-indent: 50px;'><b>REGISTRE-SE, PUBLIQUE-SE E CUMPRA-SE.</b></p>
    <br><p style='text-indent: 50px;'>GABINETE DA SECRETARIA DE ESTADO DA EDUCAÇÃO, em Goiânia, <b>data da assinatura eletrônica.</b></p>
    <br><p style='text-align: center;'><b>APARECIDA DE FÁTIMA GAVIOLI SORAES PEREIRA</b></p><p style='text-align: center;'>Secretária de Estado de Educação</p><br>
    """
    return string_final