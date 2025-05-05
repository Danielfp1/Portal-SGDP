import os
from flask import render_template
import pandas as pd
import locale
from datetime import datetime
from dateutil.relativedelta import relativedelta
import re

def criar_portaria (processo_sei: str, nportaria):
    """
    Funcao para criar a portaria no SEI e gerar docx dela.
    """
    criar_docx (processo_sei, nportaria)

def criar_docx(processo_sei: str, nportaria):
    caminho_arquivo = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    html_content = criar_html(processo_sei, nportaria)
    
    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(html_content)

def criar_html(SEI: str, nportaria) -> str:
    htmlPortaria = ""
    htmlPortaria = htmlPortaria + inicio_portaria (SEI, nportaria)
    htmlPortaria = htmlPortaria + tabelas_grupos ()
    htmlPortaria = htmlPortaria + finalizacao_portaria ()
    htmlPortaria = re.sub("\n", "", htmlPortaria)
    return htmlPortaria

def inicio_portaria (SEI, nportaria):
    # Definir a localidade para português do Brasil
    locale.setlocale(locale.LC_TIME, "pt_BR.utf8")  # Pode ser "Portuguese_Brazil.1252" no Windows

    # Pegar a data de hoje e formatar
    data_hoje = datetime.today().strftime("%d de %B de %Y")
  # Exemplo de saída: 31 de janeiro de 2025
    string_inicio = """<body contenteditable='true' class='cke_editable cke_editable_themed cke_contents_ltr' spellcheck='true' style='height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;'>
    <style>
        p {margin-bottom: 0; margin-top: 0;}
        table {width: 50%; border-collapse: collapse; margin-left: auto; margin-right: auto; font-family: Calibri; font-size: 10pt;}
        td {padding: 3px 3px 3px 3px;}
        body {font-family: Calibri; font-size: 10pt;}
        .centered-paragraph {width: 100%; margin-left: auto; margin-right: auto;}
        th:nth-child(1), td:nth-child(1) { width: 1%; }  /* Nº DE ORDEM */
        th:nth-child(2), td:nth-child(2) { width: 2%; } /* CPF */
        th:nth-child(3), td:nth-child(3) { width: 1%; }  /* VÍNCULO */
        th:nth-child(4), td:nth-child(4) { width: 15%; } /* NOME SERVIDOR */
        th:nth-child(5), td:nth-child(5) { width: 2%; }  /* DIREITO À PROGRESSÃO */
        th:nth-child(6), td:nth-child(6) { width: 1%; }  /* CARGO ATUAL */
        th:nth-child(7), td:nth-child(7) { width: 5%; }  /* REFERÊNCIA FUNCIONAL ATUAL */
        th:nth-child(8), td:nth-child(8) { width: 5%; }  /* REFERÊNCIA FUNCIONAL A PROGREDIR */
        @media print {
            thead { display: table-row-group; }
            table { page-break-inside: auto; }
            tbody { page-break-before: auto; }
        }
    </style><br>
    <p style='text-indent: 50px; text-align: right; font-family: Calibri; font-size: 10pt;'>Dispõe sobre a concessão de Progressão por merecimento aos servidores que especifica e dá outras providências.</p><br>
    <p style='text-indent: 50px; text-align: justify; font-size:12pt;'>A SECRETÁRIA DE ESTADO DA EDUCAÇÃO, no uso de suas atribuições legais que lhe são conferidas, considerando a documentação constante nos autos do processo nº """ + SEI + """, e nos termos do Art. 76, da Lei nº 13.909 de 25 de setembro de 2001, regulamentada pelo Decreto nº 5.601/2002, alterada pela Lei nº 17.079/2010 e pela Lei nº 23.068/2024,</p>
    <br><p style='text-indent: 50px; font-family: Calibri; font-size:12pt;'><b>RESOLVE,</b></p><br>
    <p style='text-indent: 50px; text-align: justify; font-family: Calibri; font-size: 12pt;'>Art. 1º <b>CONCEDER</b> progressão na faixa de vencimentos correspondentes ao nível e classe dos respectivos cargos do quadro geral, aos professores, cujos nomes integram a lista abaixo.</p><br>
    """
    return string_inicio

def tabelas_grupos ():
    Registros = pd.read_excel(os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx'), engine='openpyxl') 
    Registros['proxima_data_progressao'] = pd.to_datetime(Registros['proxima_data_progressao'], errors='coerce')
    inicio_tabela = """
    <table border='1' style='border: 1px solid black;'>
        <thead>
            <tr style='background-color: #d4d4d4; color: black;'>
                <th>Nº DE ORDEM</th>
                <th>CPF</th>
                <th>VÍNCULO</th>
                <th>NOME SERVIDOR</th>
                <th>DIREITO À PROGRESSÃO</th>
                <th>CARGO ATUAL</th>
                <th>REFERÊNCIA FUNCIONAL ATUAL</th>
                <th>REFERÊNCIA FUNCIONAL A PROGREDIR</th>
            </tr>
        </thead>
        <tbody>
    """
    cargos = { 
    1: "P-I", 2: "P-II", 3: "P-III",
    4: "P-IV", 5: "PA-A", 6: "PA-B",
    7: "PA-C", 8: "PA-D", 9: "AAE-T", 
    10: "AAE-A"}
    cargos_extensos = {
    1: "Cargo: Professor - I", 2: "Cargo: Professor - II", 3: "Cargo: Professor - III",
    4: "Cargo: Professor - IV", 5: "Cargo: Professor Assistente A", 6: "Cargo: Professor Assistente B",
    7: "Cargo: Professor Assistente C", 8: "Cargo: Professor Assistente D", 9: "Cargo: Agente Administrativo Educacional Técnico", 
    10: "Cargo: Agente Administrativo Educacional Apoio"}
    ordem_cargos =[5,6,7,8,1,2,3,4,9,10]
    # Percorrendo todos os cargos e criando as tabelas caso existe ao menos uma pessoa
    html_tabelas = ""
    html = ""
    for i in ordem_cargos:
        j = 1
        df_cargo = Registros[Registros['cargo'] == cargos.get(i)]
        if len(df_cargo) > 0: 
            df_cargo = df_cargo.sort_values(by='nome')  # Sort alphabetically by name
            html = f"<br><br><p style='text-align: center; font-family: Calibri; font-size:12pt'><b>{cargos_extensos.get(i)}</b><br>"
            html = html + inicio_tabela
            for dados in df_cargo.itertuples():
                html = html + f"<tr><td style='text-align: center; border: 1px solid black;'>{j}</td><td style='text-align: center; border: 1px solid black;'>{dados.cpf[:3] + '.***.***-' + dados.cpf[12:]}</td><td style='text-align: center; border: 1px solid black;'>{dados.vinculo}</td><td style='border: 1px solid black;'>{dados.nome}</td><td style='text-align: center; border: 1px solid black;'>{dados.proxima_data_progressao.strftime('%d/%m/%Y') if pd.notnull(dados.proxima_data_progressao) else ''}</td><td style='text-align: center; border: 1px solid black;'>{dados.cargo}</td><td style='text-align: center; border: 1px solid black;'>{dados.referencia_atual}</td><td style='text-align: center; border: 1px solid black;'>{dados.nova_referencia}</td></tr>"
                j += 1
            html = html + "</tbody></table>"
        html_tabelas = html_tabelas + html
        html = ""
    return html_tabelas

def finalizacao_portaria ():
    # Lista dos meses em português
    meses = [
        "janeiro", "fevereiro", "março", "abril", "maio", "junho",
        "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
    ]

    # Proximo mês e ano
    proximo_mes_data = datetime.now() + relativedelta(months=1)
    proximo_mes = meses[proximo_mes_data.month - 1]  # Usando o mês correto da lista
    ano_proximo_mes = proximo_mes_data.year  # ano escrito


    string_final = f"""<br><p style='text-indent: 50px;  font-family: Calibri; font-size:12pt; text-align: justify;'>Art. 2º A progressão de que trata o artigo anterior tem efeitos financeiros sob a remuneração, a partir de 1º de {proximo_mes} de {ano_proximo_mes}.</p>
    <br><p style='text-indent: 50px; font-family: Calibri; font-size:12pt'>Art. 3º Esta Portaria inicia sua vigência consoante a data estipulada no Art. 2º do presente.</p>
    <br><p style='text-indent: 50px; font-family: Calibri; font-size:12pt'><b>REGISTRE-SE, PUBLIQUE-SE E CUMPRA-SE.</b></p>
    <br><p style='text-indent: 50px; font-family: Calibri; font-size:12pt'>GABINETE DA SECRETARIA DE ESTADO DA EDUCAÇÃO, em Goiânia, <b>data da assinatura eletrônica.</b></p>
    <br><p style='text-align: center; font-family: Calibri; font-size:12pt'>Prof.ª APARECIDA DE FÁTIMA GAVIOLI SORAES PEREIRA</p><p style='text-align: center;'>Secretária de Estado de Educação</p><br></body>
    """
    return string_final