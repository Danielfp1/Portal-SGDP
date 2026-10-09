# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

import sys, os
from datetime import datetime
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
import pandas as pd
from selenium.common.exceptions import StaleElementReferenceException
from openpyxl import load_workbook
from time import sleep
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import click, send_keys, switch_to_frame, select_option, find, switch_to_window, iniciar_chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select,WebDriverWait
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC

# # ===================================================
# # Automações
# # ===================================================


def anular_liquidacoes():
    driver= None

    driver= iniciar_chrome()
    driver.maximize_window()
    realizar_login_with_credentials(driver, "matheuslemes", "matheus25")

    driver.switch_to.default_content()
    click(driver, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
    sleep(2) # aumentar depois

    click(driver, (By.XPATH, '//*[text()="Liq.Despesa"]'), delay=2)
    click(driver, (By.XPATH, '//*[text()="Anular Liquidação"]'))

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "menu"))

    click(driver, (By.XPATH, '//*[text()="Liq.Despesa"]'), delay=2)

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click(driver, (By.XPATH, '//*[text()="Anular Liquidação"]'), delay=2)

    df= pd.read_excel(r"C:\Users\02505859108\Downloads\Controle_Anular_Liq.xlsx", "AnularLiq")
    df.columns= df.columns.str.strip()

    liquidacoes= df.to_dict(orient="records")

    for liquidacao in liquidacoes:
        click(driver, (By.NAME, "txtOrgao"))
        send_keys(driver, (By.NAME, "txtOrgao"), "2401")
        click(driver, (By.ID, "btn"))

        seq= str(int(liquidacao["Sequencial"])).zfill(3)
        empenho= str(liquidacao["Empenho"]).strip()

        print("Procurando por sequencial:", seq)
        print("Procurando por empenho:", empenho)

        linhas= driver.find_elements(By.XPATH, "//table//tr[td]")
        encontrou_seq= False

        for linha in linhas:
            col_seq= linha.find_element(By.XPATH, "./td[1]").text.strip()
            if col_seq == seq:
                print("SEQ Encontrado", col_seq)
                linha.find_element(By.XPATH, "./td[1]//a").click()
                encontrou_seq= True
                break

        if not encontrou_seq:
            print (f"SEQ {seq} não encontrado:")
            continue

        # procura o empenho na tela
        elemento_empenho= WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, f"//a[normalize-space()='{empenho}']")))
        elemento_empenho.click()
       
          
anular_liquidacoes()