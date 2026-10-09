# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

import sys, os
import time
import json
import unicodedata
import requests
import base64
from datetime import datetime
from pathlib import Path
from PyPDF2 import PdfMerger
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
import pandas as pd
from selenium.common.exceptions import StaleElementReferenceException
from openpyxl import load_workbook
from time import sleep
from decimal import Decimal, ROUND_HALF_UP
from app.utils.selenium_utils import click, send_keys, switch_to_frame, select_option, find, switch_to_window, iniciar_chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select,WebDriverWait
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from app.utils.exceptions import ErroAoGerarDareLiquido, ErroGarantirReceitaAberta,ErroRenomearPDF,ErroPreencherContribuinte, ErroGerarDaresEconomia

# # =================================================================================================================================================================
# # FUNÇÕES GERAIS
# # =================================================================================================================================================================

PASTA_DOWNLOAD= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Dares\Download Dares")
PASTA_BASE_DARE= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Dares\Dares")

def preencher_contribuinte_dare(driver, processo):

    # CNPJ
    click(driver, (By.NAME, "frmEmissao:apContribuinte:txtNumeroCPFCNPJ"))
    campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:txtNumeroCPFCNPJ")
    campo.send_keys(processo["CNPJ"])    

    # Razão Social
    click(driver, (By.ID, "frmEmissao:apContribuinte:txtNomeRazaoSocial"))
    send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtNomeRazaoSocial"), processo["Nome"])
    
    # CEP
    campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:txtCEP")
    campo.click()
    campo.send_keys(Keys.CONTROL, "A") # seleciona tudo digitado no campo
    campo.send_keys(Keys.BACKSPACE)
    campo.send_keys(processo["CEP"])

    # Logradouro
    click(driver, (By.ID, "frmEmissao:apContribuinte:txtLogradouro"))
    send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtLogradouro"), processo["Logradouro"])

    # Número
    click(driver, (By.ID, "frmEmissao:apContribuinte:txtNumero"))
    send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtNumero"), processo["Número"], check_value=False)

    # Complemento
    click(driver, (By.ID, "frmEmissao:apContribuinte:txtComplemento"))
    send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtComplemento"), processo["Complemento"])

    # Setor (Bairro)
    click(driver, (By.ID, "frmEmissao:apContribuinte:txtBairro"))
    send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtBairro"), processo["Bairro"])

    # Estado
    estado= processo["Estado"].upper()
    click(driver, (By.NAME, "frmEmissao:apContribuinte:txtEstado_editableInput"))
    xpath_estado= f"//li[contains(@class,'ui-selectonemenu-item') and normalize-space(.)='{estado}']"
    opcao_estado= WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath_estado)))
    driver.execute_script("arguments[0].click();", opcao_estado)

    # Municipio
    campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:acpMunicipio_input")
    campo.clear()
    campo.send_keys(processo["Município"].upper())
    sleep(1)
    campo.send_keys(Keys.ENTER)

    click(driver, (By.ID, "frmEmissao:btnContinueBaixo"), delay=5)
    driver.switch_to.window(driver.window_handles[-1])
    driver.switch_to.default_content()

def esperar_pdf(pdf_anterior, timeout=60):
    inicio= time.time()

    while time.time() - inicio < timeout:
        pdf_novo= set(PASTA_DOWNLOAD.glob("*.pdf"))
        novos= list(pdf_novo - pdf_anterior)
        baixando= list(PASTA_DOWNLOAD.glob("*.crdownload")) + list(PASTA_DOWNLOAD.glob("*.part"))

        if novos and not baixando:
            return max(novos, key=lambda p: p.stat().st_ctime)
        sleep
    raise TimeoutError("PDF não encontrado")


def renomear_pdf(pdf_novo, nome_novo, pasta_destino):
    try:
        novo_caminho= pasta_destino / nome_novo
        pdf_novo.rename(novo_caminho)
        return novo_caminho

    except ErroRenomearPDF as e:
        print(f"Erro: {e}")


def garantir_receita_aberta(driver, timeout=20):

    wait= WebDriverWait(driver, timeout)
    try:
        driver.switch_to.default_content()

        for _ in range(5):
            try:
                aba= wait.until(EC.element_to_be_clickable((By.ID, "frmEmissao:apReceitaEstadual:tabTributos")))
                if aba.get_attribute("aria-expanded") == "true":
                    break
                aba.click()
                sleep(1)

            except StaleElementReferenceException:
                sleep(1)

        for _ in range(5):
            try:
                raiz= wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="frmEmissao:apReceitaEstadual:treeReceita_node_0"]/div')))
                if raiz.get_attribute("aria-expanded") == "true":
                    break
                raiz.click()
                sleep(1)

            except StaleElementReferenceException:
                sleep(1)

    except ErroGarantirReceitaAberta as e:
        print(f"Erro: {e}")


def clicar_js(driver, xpath, tentativas=5):

    for _ in range(tentativas):

        try:
            opcao= WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath)))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcao)
            driver.execute_script("arguments[0].click();", opcao)
            return

        except Exception:
            sleep(1)
    raise Exception(f"Não foi possível clicar no xpath: {xpath}")

def gerar_dare(driver, data_vencimento_dare, valor, processo, pasta_destino):

    janela_principal= driver.current_window_handle
    garantir_receita_aberta(driver)

    driver.switch_to.default_content()

    if processo["Codigo"] == 4367:
        clicar_js(driver, '//span[contains(text(),"4367 - IMPOSTO DE RENDA RETIDO NAS FONTES SOBRE OUTROS RENDIMENTOS - PESSOA JURÍDICA")]')
        clicar_js(driver, '//span[contains(text(),"401 - IRRF S/ NOTAS FISCAIS")]')
        clicar_js(driver, '//span[contains(text(),"401 - IRRF S/ NOTAS FISCAIS")]/ancestor::li[1]//span[contains(text(),"40 - Instantâneo")]')

    click(driver, (By.XPATH, '//*[text()="Continue"]'), delay=2)

    click(driver, (By.NAME, "frmEmissao:acInfoDocumento:cbMes_editableInput"),delay=0.5)
    data= processo["Mês"]
    mes= f"{data.month:02d}"
    ano= str(data.year)

    meses_extenso={
        "01": "Janeiro", "02": "Fevereiro", "03": "Março",
        "04": "Abril", "05": "Maio", "06": "Junho",
        "07": "Julho", "08": "Agosto", "09": "Setembro",
        "10": "Outubro", "11": "Novembro", "12": "Dezembro"
    }

    mes_texto= meses_extenso[mes]
    click(driver, (By.NAME, "frmEmissao:acInfoDocumento:cbMes_editableInput"), delay=0.5)
    xpath_mes = f"//li[contains(@class, 'ui-selectonemenu-item') and normalize-space(.)='{mes_texto}']"

    opcao_mes= WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath_mes)))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcao_mes)
    driver.execute_script("arguments[0].click();", opcao_mes)

    send_keys(driver, (By.NAME, "frmEmissao:acInfoDocumento:txtAno_editableInput"), ano)

    data_vencimento= data_vencimento_dare

    data_ven= find(driver, (By.ID, "frmEmissao:acInfoDocumento:cdDataVencimento_input"))
    driver.execute_script("arguments[0].removeAttribute('readonly')", data_ven)
    data_ven.send_keys(data_vencimento)

    data_ven= find(driver, (By.ID, "frmEmissao:acInfoDocumento:cdDataPagamento_input"))
    driver.execute_script("arguments[0].removeAttribute('readonly')", data_ven)
    data_ven.send_keys(data_vencimento)

    # Valor
    valor= f"{float(processo["Valor"]):,.2f}".replace(",","X").replace(".", ",").replace("X", ".")
    send_keys(driver, (By.ID, "frmEmissao:acInfoDocumento:txtValorOriginal"), valor)

    # Histórico
    send_keys(driver, (By.ID, "frmEmissao:acInfoDocumento:txtInformacoesComplementares"), processo["Histórico"], check_value=False)

    # Baixar PDFs
    janela_antes= set(driver.window_handles) 
    click(driver, (By.ID, "frmEmissao:btnGerarBaixo"))
    WebDriverWait(driver, 10).until(lambda d: len(set(d.window_handles)-janela_antes) > 0) # Espera surgir a Janela nova
    janela_pdf= list(set(driver.window_handles) - janela_antes)[0]
    driver.switch_to.window(janela_pdf) # Muda para janela do PDF

    driver.switch_to.frame(driver.find_element(By.TAG_NAME, "iframe"))

    pdf_anterior= set(PASTA_DOWNLOAD.glob("*.pdf")) # guarda os pdfs existentes
    click(driver, (By.ID, "open-button")) # baixa o PDF
    sleep(5)

    # Renomea o PDF
    try:
        pdf_novo= esperar_pdf(pdf_anterior) # pega o ultimo pdf baixado
        renomear_pdf(pdf_novo, f"Dare_INSS_{processo["PROCESSO"]}.pdf", pasta_destino)

    finally:
        driver.switch_to.default_content() # volta pro HTML principal
        for janela in driver.window_handles:
            if janela != janela_principal:
                driver.switch_to.window(janela)
                driver.close()

        driver.switch_to.window(janela_principal)

    click(driver, (By.XPATH, '//*[text()="Novo DARE"]'), delay=2)
    WebDriverWait(driver, 10).until(EC.presence_of_all_elements_located((By.XPATH, '//*[contains(text(),"Selecione a Apuração da Receita")]')))