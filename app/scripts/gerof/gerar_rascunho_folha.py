# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

import sys, os
from datetime import datetime
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
import pandas as pd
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


def gerar_rascunho_folha(driver, rascunho):

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    
    click(driver, (By.NAME, "txtOrgao"))
    send_keys(driver, (By.NAME, "txtOrgao"), "2401")

    click(driver, (By.NAME, "sequencial"))
    send_keys(driver, (By.NAME, "sequencial"), str(rascunho["SequencialSUP"]))

    click(driver, (By.NAME, "empenho"))
    send_keys(driver, (By.NAME, "empenho"), str(rascunho["Empenho"]))

    click(driver, (By.NAME, "botao1"))

    sem_saldo= driver.find_elements(By.XPATH, "//*[contains(text(), 'Não existem documentos de liquidação com saldo a pagar')]")

    if sem_saldo:
        
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "menu"))
        click(driver, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)
        
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        click(driver, (By.XPATH, '//*[text()="Efetuar Ordem de Pagamento"]'))
        return

    # Cuida dos checkboxes

    natureza_ignoradas= {
        "3.1.90.13.01",
        "3.1.90.11.12",
        "3.1.90.11.18",
        "3.1.90.13.03"
    }

    checkboxes= WebDriverWait(driver, 10).until(EC.presence_of_all_elements_located((By.NAME, "chkSelParcela"))) # BUSCA TODOS OS CHECKBOXES
    for checkbox in checkboxes:
        # linha onde onde o checkbox esta (<tr>)
        linha= checkbox.find_element(By.XPATH, "./ancestor::tr")

        # natureza de despesa
        natureza= linha.find_element(By.XPATH, "./td[4]").text.strip()
        print(f"Natureza encontrada: {natureza}")

        # caso a natureza não estiver na ignoradas então marca a checkbox
        if natureza not in natureza_ignoradas:
            checkbox.click()
            print(f"Marcado: {natureza}")

        else:
            print(f"Ignorado: {natureza}")

    click(driver, (By.NAME, "botao7"))

    # VALOR
    linhas= driver.find_elements(By.XPATH, "//tr[td//input[@type='button' and @value='>>']]")
    for linha in linhas:
        botao= linha.find_element(By.XPATH, ".//input[@type='button' and @value='>>']")
        botao.click()

    click(driver, (By.NAME, "botao7"))

    # preencher as informações do banco
    if rascunho["Banco"] != "-" or rascunho["Agência"] != "-" or rascunho["Conta"] != "-":
        click(driver, (By.NAME, "txtBancoCredito"))
        send_keys(driver, (By.NAME, "txtBancoCredito"), str(rascunho["Banco"]))

        click(driver, (By.NAME, "txtAgenciaCredito"))
        send_keys(driver, (By.NAME, "txtAgenciaCredito"), str(rascunho["Agência"]))
        
        click(driver, (By.NAME, "txtContaCredito"))
        send_keys(driver, (By.NAME, "txtContaCredito"), str(rascunho["Conta"]))

    else:
        click(driver, (By.NAME, "listaCredores"))

    campos_item_despesa = driver.find_elements(By.NAME, "txtCodItemDespesa")

    if rascunho["Histórico"] == "-":

        
        if campos_item_despesa:
            campo_item_despesa = campos_item_despesa[0]
            campo_item_despesa.click()
            campo_item_despesa.send_keys("1")
            click(driver, (By.XPATH, "/html/body/form/center/table[5]/tbody/tr[23]/td[1]/a"))

        else:
            click(driver, (By.XPATH, "/html/body/form/center/table[5]/tbody/tr[22]/td[1]/a"))

    else:
        if campos_item_despesa:
            campo_item_despesa = campos_item_despesa[0]
            campo_item_despesa.click()
            campo_item_despesa.send_keys("1")

        click(driver, (By.NAME, "historico"))
        send_keys(driver, (By.NAME, "historico"), rascunho["Histórico"])


    # INCLUIR RASCUNHO
    click(driver, (By.ID, "botao13"))

    # CAPTURA A MENSAGEM APOS INCLUIR O RASCUNHO
    try:
        alert= WebDriverWait(driver, 3).until(EC.alert_is_present())
        texto= alert.text.strip()
        alert.accept()

        if not texto.endswith("includo com sucesso."):
            print(texto)

    except TimeoutException:
        print("Nenhum alertar encontrado")

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "menu"))
    click(driver, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click(driver, (By.XPATH, '//*[text()="Efetuar Ordem de Pagamento"]'))