import os
import pandas as pd
import locale
import re
from datetime import datetime
from dateutil.relativedelta import relativedelta

# Imports para o Word
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml

def criar_portaria(processo_sei: str, nportaria):
    """
    Função principal que coordena a geração dos dois formatos.
    """
    # 1. Gera o HTML (seu fluxo original)
    salvar_arquivo_html(processo_sei, nportaria)
    
    # 2. Gera o DOCX (fluxo novo)
    gerar_arquivo_docx(processo_sei, nportaria)

# ==========================================
# FLUXO HTML (MANTIDO E CORRIGIDO)
# ==========================================

def salvar_arquivo_html(processo_sei, nportaria):
    caminho_arquivo = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    html_content = criar_html_string(processo_sei, nportaria)
    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        f.write(html_content)

def criar_html_string(SEI: str, nportaria) -> str:
    html = inicio_portaria_html(SEI, nportaria)
    html += tabelas_grupos_html()
    html += finalizacao_portaria_html()
    return re.sub("\n", "", html)

def inicio_portaria_html (SEI, nportaria):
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
        th:nth-child(1), td:nth-child(1) { width: 1%; text-align: center; }  /* Nº ORDEM */
        th:nth-child(2), td:nth-child(2) { width: 12%; text-align: center; } /* CPF */
        th:nth-child(3), td:nth-child(3) { width: 5%; text-align: center; }  /* VÍNCULO */
        th:nth-child(4), td:nth-child(4) { width: 40%; }                    /* NOME SERVIDOR (MAIOR) */
        th:nth-child(5), td:nth-child(5) { width: 8%; text-align: center; }  /* CLASSE ATUAL (MENOR) */
        th:nth-child(6), td:nth-child(6) { width: 5%; text-align: center; }  /* NÍVEL ATUAL */
        th:nth-child(7), td:nth-child(7) { width: 14%; text-align: center; } /* REF ATUAL */
        th:nth-child(8), td:nth-child(8) { width: 15%; text-align: center; } /* NOVA REF */
        @media print {
            thead { display: table-row-group; }
            table { page-break-inside: auto; }
            tbody { page-break-before: auto; }
        }
    </style><br>
    <p style='text-indent: 50px; text-align: right; font-family: Calibri; font-size: 10pt;'>Dispõe sobre a concessão de Progressão por merecimento aos servidores que especifica e dá outras providências.</p><br>
    <p style='text-indent: 50px; text-align: justify;  font-family: Calibri; font-size:12pt;'>A SECRETÁRIA DE ESTADO DA EDUCAÇÃO, no uso de suas atribuições legais que lhe são conferidas, considerando a documentação constante nos autos do processo nº """ + SEI + """, e nos termos do art. 76, da Lei nº 13.909 de 25 de setembro de 2001,</p>
    <br><p style='text-indent: 50px; font-family: Calibri; font-size:12pt;'><b>RESOLVE,</b></p><br>
    <p style='text-indent: 50px; text-align: justify; font-family: Calibri; font-size: 12pt;'>Art. 1º <b>CONCEDER</b> progressão na faixa de vencimentos correspondentes ao nível e classe dos respectivos cargos do quadro geral, aos professores, cujos nomes integram a lista abaixo.</p><br>
    """
    return string_inicio

def tabelas_grupos_html ():
    Registros = pd.read_excel(os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx'), engine='openpyxl') 
    inicio_tabela = """
    <table border='1' style='border: 1px solid black;'>
        <thead>
            <tr style='background-color: #d4d4d4; color: black;'>
                <th>Nº DE ORDEM</th>
                <th>CPF</th>
                <th>VÍNCULO</th>
                <th>NOME SERVIDOR</th>
                <th>CLASSE ATUAL</th>
                <th>NÍVEL FUNCIONAL ATUAL</th>
                <th>NÍVEL FUNCIONAL A PROGREDIR</th>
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
            df_cargo = df_cargo.sort_values(by='nome')
            html = f"<br><br><p style='text-align: center; font-family: Calibri; font-size:12pt'><b>{cargos_extensos.get(i)}</b><br>"
            html = html + inicio_tabela
            
            for dados in df_cargo.itertuples():
                # FIX: We use .split('-')[-1] to remove "P-", "PA-", or "AAE-" 
                # and display only the part after the hyphen (I, II, III, IV, A, T, etc.)
                nivel_limpo = str(dados.cargo).split('-')[-1]
                
                cpf_formatado = f"{dados.cpf[:3]}.***.***-{dados.cpf[12:]}"
                
                html = html + f"""
                <tr>
                    <td style='text-align: center; border: 1px solid black;'>{j}</td>
                    <td style='text-align: center; border: 1px solid black;'>{cpf_formatado}</td>
                    <td style='text-align: center; border: 1px solid black;'>{dados.vinculo}</td>
                    <td style='border: 1px solid black;'>{dados.nome}</td>
                    <td style='text-align: center; border: 1px solid black;'>{nivel_limpo}</td>
                    <td style='text-align: center; border: 1px solid black;'>{dados.referencia_atual}</td>
                    <td style='text-align: center; border: 1px solid black;'>{dados.nova_referencia}</td>
                </tr>"""
                j += 1
            html = html + "</tbody></table>"
            html_tabelas = html_tabelas + html
            
    return html_tabelas

def finalizacao_portaria_html():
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
    <br><p style='text-align: center; font-family: Calibri; font-size:12pt'>Aparecida de Fátima Gavioli Soares Pereira</p><p style='text-align: center;'>Secretária de Estado de Educação</p><br></body>
    """
    return string_final

# ==========================================
# FLUXO DOCX (NOVO)
# ==========================================

def gerar_arquivo_docx(processo_sei, nportaria):
    doc = Document()

    # 1. Ajustar Margens para 1.5cm em todos os lados
    section = doc.sections[0]
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(1.5)
    section.right_margin = Cm(1.5)
    section.page_width = Cm(21) # A4
    section.page_height = Cm(29.7)
    
    # Estilo padrão
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(10)

    # Title
    title1 = doc.add_paragraph("ESTADO DE GOIÁS")
    title1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    title2 = doc.add_paragraph("SECRETARIA DE ESTADO DA EDUCAÇÃO")
    title2.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Pegando a data atual
    hoje = datetime.now()
    meses_maiuculo = ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", 
                      "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]
    
    dia = hoje.day
    mes = meses_maiuculo[hoje.month - 1]
    ano = hoje.year

    # Criando o título 3 dinâmico
    title3 = doc.add_paragraph(f"PORTARIA SEDUC Nº {nportaria}, DE {dia} DE {mes} DE {ano}")
    title3.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 1. Ementa
    ementa = doc.add_paragraph("Dispõe sobre a concessão de Progressão por merecimento aos servidores que especifica e dá outras providências.")
    ementa.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    ementa.paragraph_format.left_indent = Cm(10)

    # 2. Preâmbulo
    doc.add_paragraph()
    pre = doc.add_paragraph(f"A SECRETÁRIA DE ESTADO DA EDUCAÇÃO, no uso de suas atribuições legais... processo nº {processo_sei}, e nos termos do art. 76, da Lei nº 13.909...")
    pre.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pre.paragraph_format.first_line_indent = Cm(1.25)
    pre.style.font.size = Pt(10)

    # 3. Resolve
    res = doc.add_paragraph()
    res.add_run("RESOLVE,").bold = True
    res.paragraph_format.first_line_indent = Cm(1.25)

    # 4. Art 1
    art1 = doc.add_paragraph()
    art1.add_run("Art. 1º ")
    art1.add_run("CONCEDER").bold = True
    art1.add_run(" progressão na faixa de vencimentos correspondentes ao nível e classe dos respectivos cargos do quadro geral, aos professores, cujos nomes integram a lista abaixo.")
    art1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    art1.paragraph_format.first_line_indent = Cm(1.25)

    # 5. Tabelas
    Registros = pd.read_excel(os.path.expanduser(r'~/Desktop/ProgHorizontal.xlsx'), engine='openpyxl')
    cargos = {1: "P-I", 2: "P-II", 3: "P-III", 4: "P-IV", 5: "PA-A", 6: "PA-B", 7: "PA-C", 8: "PA-D", 9: "AAE-T", 10: "AAE-A"}
    cargos_extensos = {1: "Cargo: Professor - I", 2: "Cargo: Professor - II", 3: "Cargo: Professor - III", 4: "Cargo: Professor - IV", 5: "Cargo: Professor Assistente A", 6: "Cargo: Professor Assistente B", 7: "Cargo: Professor Assistente C", 8: "Cargo: Professor Assistente D", 9: "Cargo: Agente Administrativo Educacional Técnico", 10: "Cargo: Agente Administrativo Educacional Apoio"}
    
    # Define widths for the 7 columns that total 18cm (21cm page - 3cm total margins)
    # By making the column narrow, the text inside will automatically wrap (break row)
    widths = (Cm(1.1), Cm(2.7), Cm(1.8), Cm(5), Cm(1.5), Cm(3.1), Cm(3.1))
    
    for i in [5,6,7,8,1,2,3,4,9,10]:
        df_cargo = Registros[Registros['cargo'] == cargos.get(i)]
        if len(df_cargo) > 0:
            df_cargo = df_cargo.sort_values(by='nome')
            
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(cargos_extensos.get(i)).bold = True

            table = doc.add_table(rows=1, cols=7)
            table.style = 'Table Grid'
            table.autofit = False
            
            for idx, col in enumerate(table.columns):
                col.width = widths[idx]
            
            cols = ["Nº", "CPF", "VÍNCULO", "NOME SERVIDOR", "CLASSE ATUAL", "NÍVEL FUNCIONAL ATUAL", "NÍVEL FUNCIONAL A PROGREDIR"]
            for idx, text in enumerate(cols):
                cell = table.rows[0].cells[idx]
                cell.text = text
                cell.width = widths[idx]
                
                # Alinhamento vertical centralizado para o cabeçalho
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                
                # Alinhamento horizontal: Índice 3 justificado, resto centralizado
                if idx == 3:
                    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                else:
                    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

            for j, dados in enumerate(df_cargo.itertuples(), 1):
                row = table.add_row().cells
                row[0].text = str(j)
                row[1].text = f"{dados.cpf[:3]}.***.***-{dados.cpf[12:]}"
                row[2].text = str(dados.vinculo)
                row[3].text = str(dados.nome)
                row[4].text = str(dados.cargo).split('-')[-1]
                row[5].text = str(dados.referencia_atual)
                row[6].text = str(dados.nova_referencia)
                
                for c in range(7):
                    row[c].width = widths[c]
                    
                    # Alinhamento vertical centralizado para as linhas de dados
                    row[c].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    
                    # Alinhamento horizontal: Índice 3 justificado, resto centralizado
                    if c == 3:
                        row[c].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    else:
                        row[c].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            doc.add_paragraph()

    # 6. Finalização
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    prox = datetime.now() + relativedelta(months=1)
    
    doc.add_paragraph()
    f = doc.add_paragraph(f"Art. 2º A progressão de que trata o artigo anterior tem efeitos financeiros sob a remuneração, a partir de 1º de {meses[prox.month-1]} de {prox.year}.")
    f.paragraph_format.first_line_indent = Cm(1.25)

    g = doc.add_paragraph("Art. 3º Esta Portaria inicia sua vigência consoante a data estipulada no Art. 2º do presente.")
    g.paragraph_format.first_line_indent = Cm(1.25)

    # CORREÇÃO: Aplicando negrito de forma nativa do Word em vez de tags HTML
    h = doc.add_paragraph()
    h.add_run("REGISTRE-SE, PUBLIQUE-SE E CUMPRA-SE.").bold = True
    h.paragraph_format.first_line_indent = Cm(1.25)

    # CORREÇÃO: Aplicando negrito de forma nativa do Word em vez de tags HTML
    i = doc.add_paragraph("GABINETE DA SECRETARIA DE ESTADO DA EDUCAÇÃO, em Goiânia, ")
    i.add_run("data da assinatura eletrônica.").bold = True
    i.paragraph_format.first_line_indent = Cm(1.25)

    j = doc.add_paragraph("APARECIDA DE FÁTIMA GAVIOLI SOARES PEREIRA")
    j.alignment = WD_ALIGN_PARAGRAPH.CENTER

    k = doc.add_paragraph("Secretária de Estado de Educação")
    k.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    caminho_docx = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.docx')
    doc.save(caminho_docx)