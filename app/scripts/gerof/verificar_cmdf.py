# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

import sys, os
from datetime import datetime
from pathlib import Path
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
import pandas as pd
import re
from selenium.common.exceptions import TimeoutException
from openpyxl import load_workbook
from time import sleep
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import click, send_keys, switch_to_frame, select_option, find, switch_to_window, iniciar_chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select,WebDriverWait
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from decimal import Decimal

# # ===============================
# # Automações e Funções
# # ===============================

# sequencias propag
SEQUENCIAS_PROPAG={
    "324", "325", "326", "327",
    "329", "331", "333", "335",
    "337", "343", "459", "462",
    "466", "468", "470", "471"
}

def extrair_valor(elemento, titulo):
    """
        Recebe um WebElement remove o titulo do campo
    """
    texto= elemento.text.strip()
    return texto.replace(titulo, "").strip()


def buscar_grupos_despesas(driver):
    """"
    Busca os grupos de despesa e soma os valores
    solicitados na tabela de liquidações da CMDF.

    Retorna:
    - grupos_despesa: lista de grupos encontrados
    - valor_total: soma dos valores solicitados
    - tipo liquidação: (IR ou IRRF) ou (IN ou INSS) ou (IS ou ISSQN) ou Liquidação
    - sequenciais_propag
    """

    grupos_despesa= []
    # valor_total= Decimal("0.00")
    tipos_despesa= set()
    sequenciais_propag= set()
    formalidade_apropriacao= False
    exercicio= None

    linhas= driver.find_elements(By.XPATH, "//table[contains(@class, 'tabelaReduzida')]//tr[td]")

    for linha in linhas:
        colunas= linha.find_elements(By.TAG_NAME, "td")
        
        if len(colunas) < 13:
            continue

        # grupo de despesa
        grupo= colunas[8].text.strip()
        grupos_despesa.append(grupo)

        # verificar formalidade
        formalidade= colunas[5].text.strip()
        if formalidade.lower() == "apropriação de despesa":
            formalidade_apropriacao= True

    
        # PROPAG EMPENHO E EXERCÍCIO
        empenho= colunas[0].text.strip()
        partes_empenho= empenho.split(".")

        if len(partes_empenho) >= 3:

            # pega o exercicio 
            if exercicio is None:
                exercicio= partes_empenho[0].strip()

            sequencial= partes_empenho[2].strip()
            if sequencial in SEQUENCIAS_PROPAG:
                sequenciais_propag.add(sequencial)


        # Tipo de liquidação
        liquidacao= colunas[2].text.strip()
        siglas = re.findall(r"(?<![A-Z0-9])(?:irrf|ir|inss|issqn|iss|is|IRRF|IR|INSS|IN|ISSQN|ISS|IS)(?![A-Z0-9])", liquidacao)

        if not siglas:
            tipos_despesa.add("Líquido")

        for sigla in siglas:

            if sigla in ("ir", "IR", "irrf", "IRRF"):
                tipos_despesa.add("IRRF")

            elif sigla in ("in", "IN", "inss", "INSS"):
                tipos_despesa.add("INSS")

            elif sigla in ("is", "IS", "iss", "ISS", "issqn", "ISSQN"):
                tipos_despesa.add("ISSQN")

    if not grupos_despesa:
        raise ValueError("Nenhuma liquidação encontrada na CMDF.")    
            
    # busca o valor total
    linha_total= driver.find_element(By.XPATH, "//table[contains(@class, 'tabelaReduzida')]" "//tr[td[normalize-space()='Total']]")
    valor_texto= linha_total.find_element(By.XPATH, "./td[3]").text.strip()
    valor_total = Decimal(valor_texto.replace(".", "").replace(",", "."))


    ordem = ["Líquido", "IRRF", "INSS", "ISSQN"]
    despesa = "/".join(
        tipo for tipo in ordem
        if tipo in tipos_despesa
    )

    print("\n===== DADOS DAS LIQUIDAÇÕES =====")
    print(f"Grupos de despesa: {grupos_despesa}")
    print(f"Valor total solicitado: {valor_total}")
    print(f"Despesa: {despesa}")
    print(f"Sequenciais PROPAG: {sorted(sequenciais_propag)}")
    print(f"Despesa: {formalidade_apropriacao}")
    print(f"Exercicio: {exercicio}")

    return grupos_despesa, valor_total, despesa, sorted(sequenciais_propag), formalidade_apropriacao, exercicio
    

def analisar_cmdf(codigo_fonte, ddr, tipo_receita, tipo_credito, conta_credito, grupos_despesa, sequenciais_propag):
    """
        Analisa a CMDF conforme a fonte

        busca:
        - fonte
        - status
        - problemas encontrados
    """

    codigo_fonte = str(codigo_fonte).strip()
    codigo_fonte = codigo_fonte.replace(":", "").strip()
    
    ddr= str(ddr).strip()
    tipo_receita= str(tipo_receita).strip()
    tipo_credito= str(tipo_credito).strip()

    conta_credito= str(conta_credito).strip()
    conta_credito= conta_credito.lstrip("0")

    digitos_fonte= codigo_fonte[1:3]

    problemas= []

    # ==============
    # PROPAG
    # ==============
    if sequenciais_propag:
        # mantém a identificação da fonte
        
        fontes={
            "50": "100 (50)",
            "54": "108 (54)",
            "55": "116 (55)"
        }

        fonte= fontes.get(digitos_fonte, "OUTRA")

        return{
            "fonte": fonte,
            "status": "PROPAG",
            "problemas":[
                "Sequencial PROPAG econtrado: " + ", ".join(sequenciais_propag)
            ]
        }



    if digitos_fonte in ["54", "55"]:
        
        grupos_unicos= set(grupos_despesa)
        
        if not grupos_despesa or "" in grupos_unicos:
            problemas.append("Não foi possível identificar todos os grupos de despesa.")

        elif len(grupos_unicos) > 1:
            problemas.append(
                f"Grupos de despesa diferentes encontrados: "
                f"{', '.join(sorted(grupos_unicos))}"
            )

    # =================
    # FONTE 100 (50)
    # =================
    if digitos_fonte == "50":
        return{
            "fonte": "100 (50)",
            "status": "VERIFICAR MANUALMENTE",
            "problemas":["Fonte 100 deve ser verificada manualmente."]
        }

    # =================
    # FONTE 108 (54)
    # =================
    elif digitos_fonte == "54":

        if ddr != "":
            problemas.append(f"DDR deveria estar em branco mas esta: {ddr}")

        if not tipo_receita.upper().startswith("RDO"):
            problemas.append(f"Tipo de receita deveria ser RDO mas está: {tipo_receita}")

        if tipo_credito.lower() != "movimento":
            problemas.append(f"Tipo de crédito deveria ser Movimento mas esta: {tipo_credito}")

        if conta_credito != "195057":
            problemas.append(f"Conta de crédito deveria ser 195057 mas esta: {conta_credito}")

        if problemas:
            return{
                "fonte": "108 (54)",
                "status": "VERIFICAR",
                "problemas": problemas
            }

        return{
            "fonte": "108 (54)",
            "status": "CORRETA",
            "problemas": []
        }

    # =================
    # FONTE 116 (55)
    # =================
    elif digitos_fonte == "55":
    
        if ddr != "":
            problemas.append(f"DDR deveria estar em branco mas esta: {ddr}")

        if not tipo_receita.upper().startswith("RDO"):
            problemas.append(f"Tipo de receita deveria ser RDO mas está: {tipo_receita}")

        if tipo_credito.lower() != "movimento":
            problemas.append(f"Tipo de crédito deveria ser Movimento mas esta: {tipo_credito}")

        if conta_credito != "146943":
            problemas.append(f"Conta de crédito deveria ser 146943 mas esta: {conta_credito}")

        if problemas:
            return{
                "fonte": "116 (55)",
                "status": "VERIFICAR",
                "problemas": problemas
            }

        return{
            "fonte": "116 (55)",
            "status": "CORRETA",
            "problemas": []
        }

    # =================
    # OUTRAS FONTES
    # =================
    else:
        return{
            "fonte": "OUTRA",
            "status": "VERIFICAR",
            "problemas": [f"Fonte não prevista na automação: {codigo_fonte}"]
        }



def verificar_cmdf(driver, cmdf, data_hoje, unidade):
    """
        Verifica uma CMDF e retorna
        o resultado da análise.
    """

    abriu_cmdf= False
    propag= "Não"
    try:
        print(f"\nProcessando CMDF: {cmdf}")

        elemento_cmdf= WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, f"//td/a[normalize-space()='{cmdf}']")))
        elemento_cmdf.click()
        abriu_cmdf= True

        # BUSCA OS DADOS NECESSARIOS DA TELA
        elemento_fonte= driver.find_element(By.XPATH, "//*[contains(text(), 'Fonte de Recurso')]/parent::*")
        elemento_ddr= driver.find_element(By.XPATH, "//*[contains(text(), 'DDR')]/parent::*")
        elemento_tipo_receita= driver.find_element(By.XPATH, "//*[contains(text(), 'Tipo de receita para pagamento')]/parent::*")
        elemento_tipo_credito= driver.find_element(By.XPATH, "//*[contains(text(), 'Tipo de Crédito')]/parent::*")
        elemento_conta_credito= driver.find_element(By.XPATH, "//*[contains(text(), 'Conta de crédito')]/parent::*")
        elemento_fila= driver.find_element(By.XPATH, "//*[contains(text(), 'Fila Ordem Cronológica')]/parent::*")
        elemento_apropriacao= driver.find_element(By.XPATH, "//*[contains(text(), 'Apropriação de Despesa')]/parent::*")

        # corrige os valores recebidos
        codigo_fonte= extrair_valor(elemento_fonte, "Fonte de Recurso")
        codigo_fonte = codigo_fonte.replace(":", "").strip()
        codigo_fonte= codigo_fonte.split(" - ")[0].strip()
        ddr= extrair_valor(elemento_ddr, "DDR (Disponibilidade por Destinação de Recurso):")
        tipo_receita= extrair_valor(elemento_tipo_receita, "Tipo de receita para pagamento:")
        tipo_credito= extrair_valor(elemento_tipo_credito, "Tipo de Crédito:")
        conta_credito= extrair_valor(elemento_conta_credito, "Conta de crédito:")
        fila= extrair_valor(elemento_fila, "Fila Ordem Cronológica")
        fila = fila.replace(":", "", 1).strip()
        apropriacao_despesa= extrair_valor(elemento_apropriacao, "Apropriação de Despesa:").strip().lower()


        print("\n===== DADOS DA CMDF =====")
        print(f"CMDF: {cmdf}")
        print(f"Código fonte: {codigo_fonte}")
        print(f"DDR: {ddr}")
        print(f"Tipo receita: {tipo_receita}")
        print(f"Tipo crédito: {tipo_credito}")
        print(f"Conta crédito: {conta_credito}")
        print(f"Fila cronológica: {fila}")



        # buscar grupos de despesa e valor total
        grupos_despesa, valor_total, despesa, sequenciais_propag, formalidade_apropriacao, exercicio= buscar_grupos_despesas(driver)

        print("\n===== VALORES DA CMDF =====")
        print(f"CMDF: {cmdf}")
        print(f"Grupos encontrados: {grupos_despesa}")
        print(f"Valor total solicitado: R$ {valor_total:,.2f}")

        # chama a função pra analisar:
        resultado= analisar_cmdf(codigo_fonte, ddr, tipo_receita, tipo_credito, conta_credito, grupos_despesa, sequenciais_propag)

        # verifica a apropriação de despesa (não depende da fonte)
        if formalidade_apropriacao and apropriacao_despesa == "não":
            resultado["problemas"].append("Apropriação de Despesa não bate com a tabela")
            resultado["status"] = "VERIFICAR"

        if sequenciais_propag:
            propag= "Sim"
        
        print(f"\nCMDF: {cmdf}")
        print(f"Fonte: {resultado['fonte']}")
        print(f"Status: {resultado['status']}")

        for problema in resultado["problemas"]:
            print(f" - {problema}")

        partes_cmdf= cmdf.split(".")
        numero_cmdf= partes_cmdf[2]
        tipo = tipo_receita.split(" - ")[0].strip()

        

        # lista para gerar a tabela no html e gerar o excel
        resultado_cmdf= {

            # dadost utilizados para o HTML
            "CMDF": cmdf,
            "Código Fonte": codigo_fonte,
            "Fonte Identificada": resultado["fonte"],
            "Status": resultado["status"],
            "Problemas": " | ".join(resultado["problemas"]),

            #dados utilizados para o excel
            "Data": data_hoje,
            "Exercício": exercicio,
            "Nº da CMDF": numero_cmdf,
            "Unidade": unidade,
            "Tipo": tipo,
            "Fila": fila,
            "Valor": valor_total,
            "Despesa": despesa,
            "Propag": propag
        }

        print(resultado_cmdf)
        return resultado_cmdf

    finally:
        if abriu_cmdf:
            driver.back()
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "principal"))
            


def gerar_excel_cmdf(resultados_cmdf):
    """
    Gera uma planilha Excel com os resultados das CMDFs.
    """

    # cria a planilha
    wb= Workbook()
    ws= wb.active
    ws.title= "CMDFs"

    # cabeçalhos da planilha
    cabecalhos=[
        "Data",
        "Exercício",
        "Nº da CMDF",
        "Unidade",
        "Tipo",
        "Fonte",
        "Fila",
        "Valor",
        "Despesa",
        "Propag"
    ]

    ws.append(cabecalhos)

    #adiciona os registros
    for registro in resultados_cmdf:

        data= datetime.strptime(registro["Data"], "%d/%m/%Y")
        valor= registro.get("Valor")
        
        ws.append([
            data,
            int(registro["Exercício"]),
            int(registro["Nº da CMDF"]),
            registro["Unidade"],
            registro["Tipo"],
            registro["Código Fonte"],
            registro["Fila"],
            float(valor) if valor is not None else None,
            registro.get("Despesa", ""),
            registro["Propag"]
        ])

    # formata os cabeçalhos
    for celula in ws[1]:
        celula.fill= PatternFill("solid", fgColor="156082")
        celula.font= Font(bold= True, color="FFFFFF")
        celula.alignment= Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height= 15

    # larura das colunas
    larguras={
        "A": 15,
        "B": 12,
        "C": 15,
        "D": 12,
        "E": 12,
        "F": 16,
        "G": 75,
        "H": 18,
        "I": 24,
        "J": 12
    }

    for coluna, largura in larguras.items():
        ws.column_dimensions[coluna].width= largura

    # formatação dos dados
    for linha in ws.iter_rows(min_row=2, max_row=ws.max_row):
        
        linha[0].number_format= "DD/MM/YYYY"
        linha[7].number_format= '#,##0.00'

        for celula in linha:
            celula.alignment= Alignment(vertical="center")


    if ws.max_row > 1:
        
        tabela= Table(displayName="TabelaCMDFs", ref=f"A1:J{ws.max_row}")

        estilo= TableStyleInfo(
            name= "TableStyleMedium2",
            showFirstColumn= False,
            showLastColumn= False,
            showRowStripes= True,
            showColumnStripes= False
        )

        tabela.tableStyleInfo= estilo
        ws.add_table(tabela)

    # congela o cabeçalho
    ws.freeze_panes= "A2"
    
    arquivo = BytesIO()
    wb.save(arquivo)
    arquivo.seek(0)

    return arquivo