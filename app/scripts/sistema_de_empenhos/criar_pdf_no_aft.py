# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para lançar os empenhos planilhados pela GEROF no SIOFI."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import xlwings as xw
from sqlalchemy import or_
from dotenv import load_dotenv
from selenium.webdriver.common.by import By

# Imports locais
from app.utils.selenium_utils import iniciar_chrome, click
from app.utils.expresso_utils import realizar_login_with_credentials

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def login_siafic():
    pass

def login_aft():
    pass

def efetuar_empenho():
    pass

if __name__ == "__main__":

    # Carrega as variáveis de ambiente
    load_dotenv()

    # Abre a planilha
    wb = xw.Book(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Matheus GEROF\Transporte.xlsx")
    sheet = wb.sheets['IncluirIPOF.PDF'] 

    # Inicia o driver do Chrome e realiza o login no sistema
    driver = iniciar_chrome()
    # realizar_login_with_credentials(driver, os.getenv("SIOFI_USER"), os.getenv("SIOFI_PASSWORD"))
    # click(driver, (By.XPATH, '//*[text()="SIOFI"]'))
    # click(driver, (By.XPATH, '//*[text()="Ex.Orçamento"]'))
    # click(driver, (By.XPATH, '//*[text()="Efetuar Empenho"]'))

    # Itera sobre as linhas
    i = 1
    while True:
        i += 1

        # Para após a última linha
        if not sheet.range(f'A{i}').value:
            break

        # Ignora linhas já preenchidas
        if sheet.range(f'U{i}').value:
            continue

        # Busca os dados da PDF
        tipo_de_cronograma = sheet.range(f'A{i}').value
        unidade_orcamentaria = sheet.range(f'B{i}').value
        projeto_operacao = sheet.range(f'C{i}').value
        formalidade = sheet.range(f'D{i}').value
        modalidade_licitacao = sheet.range(f'E{i}').value
        tipo_pessoa = sheet.range(f'F{i}').value
        num_processo = sheet.range(f'G{i}').value
        fornecedor = sheet.range(f'H{i}').value
        beneficiario = sheet.range(f'I{i}').value
        portaria = sheet.range(f'J{i}').value
        despacho = sheet.range(f'K{i}').value
        relatorio = sheet.range(f'L{i}').value
        descricao = sheet.range(f'M{i}').value
        valor_total_da_pdf = sheet.range(f'N{i}').value
        parcelas = sheet.range(f'O{i}').value
        incrementar_mes_das_parcelas = sheet.range(f'P{i}').value
        data_de_referencia = sheet.range(f'Q{i}').value
        data_de_desembolso = sheet.range(f'R{i}').value
        sequencia_dotacao = sheet.range(f'S{i}').value
        natureza_despesa = sheet.range(f'T{i}').value

        # Cria a PDF

        # Busca o documento da PDF

        # Salva novamente
        # wb.save()