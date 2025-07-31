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
    sheet = wb.sheets['IncluirEMPENHO'] 

    # Inicia o driver do Chrome e realiza o login no sistema
    driver = iniciar_chrome()
    realizar_login_with_credentials(driver, os.getenv("SIOFI_USER"), os.getenv("SIOFI_PASSWORD"))
    click(driver, (By.XPATH, '//*[text()="SIOFI"]'))
    click(driver, (By.XPATH, '//*[text()="Ex.Orçamento"]'))
    click(driver, (By.XPATH, '//*[text()="Efetuar Empenho"]'))

    # Itera sobre as linhas
    i = 1
    while True:
        i += 1

        # Para após a última linha
        if not sheet.range(f'A{i}').value:
            break

        # Ignora linhas já preenchidas
        if sheet.range(f'F{i}').value:
            continue

        # Busca os dados do empenho
        num_pdf = sheet.range(f'A{i}').value
        exercicio = sheet.range(f'B{i}').value
        orgao = sheet.range(f'C{i}').value
        declaracao = sheet.range(f'D{i}').value
        tipo_empenho = sheet.range(f'E{i}').value

        # Lança e salva o número do empenho

        # Busca o documento do empenho

        # Salva novamente
        # wb.save()