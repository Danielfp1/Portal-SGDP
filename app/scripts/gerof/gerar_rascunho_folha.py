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

def esperar_tela_siafic(driver):
    
    def tela_pronta(driver):
        
        try:
            elemento= driver.find_element(By.XPATH, '//*[normalize-space(text())="Ex.Financeira"]')
            
            if not elemento.is_displayed():
                return False

            # pega o centro do elemento
            retangulo= elemento.rect
            x= retangulo["x"] + (retangulo["width"] / 2)
            y= retangulo["y"] + (retangulo["height"] / 2)

            # verifica qual elemento esta realmente por cima
            elemento_no_ponto= driver.execute_script(
                """
                    return document.elementFromPoint(
                        arguments[0],
                        arguments[1]
                    );
                """,
                x,
                y
            )

            # se o propio elemento estiver no ponto ou algum filho o loading ja saiu
            return driver.execute_script(
                """
                    return arguments[0] === arguments[1] || arguments[0].contains(arguments[1]);
                """,
                elemento,
                elemento_no_ponto
            )

        except Exception:
            return False
    WebDriverWait(driver, 60).until(tela_pronta)

def voltar_efetuar_op(driver):

    """
        Função para voltar para a tela de gerar rascunho
    """
    try:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "menu"))

        try:
            # tenta localizar o Ex.Financeira
            ex_financeira = WebDriverWait(driver, 5).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, '//*[normalize-space(.)="Ex.Financeira"]') if elemento.is_displayed() ), False))
            ex_financeira.click()

        except Exception:
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "ferramenta"))

            janela_a= WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, "/html/body/table/tbody/tr[2]/td[3]/a")))
            janela_a.click()
            sleep(1)

            # tenta clicar novamente no Ex.Financeira
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "menu"))
            ex_financeira = WebDriverWait(driver, 5).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, '//*[normalize-space(.)="Ex.Financeira"]') if elemento.is_displayed() ), False))
            ex_financeira.click()

        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        efetuar_op= WebDriverWait(driver, 10).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, '//div[normalize-space(.)="Efetuar Ordem de Pagamento"]') if elemento.is_displayed()), False))
        efetuar_op.click()

        # confirma se abriu 
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "txtOrgao")))

        return True

    except Exception as erro:
        # print(f">>> Erro ao voltar para Efetuar OP: {type(erro).__name__: {erro}}")
        return False


def gerar_rascunho_folha(driver, rascunho):

    sleep(0.5)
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
    historico= rascunho["Histórico"]

    if sem_saldo:
        
        voltar_efetuar_op(driver)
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

        if not checkbox.is_enabled():
            voltou= voltar_efetuar_op(driver)
            if not voltou:
                return "erro_navegacao"

            return "pular"

        # caso a natureza não estiver na ignoradas então marca a checkbox 
        if natureza not in natureza_ignoradas:
            checkbox.click()

        else:
            raise(f"Ignorado: {natureza}")

    click(driver, (By.NAME, "botao7"))
    # VALOR
    linhas= driver.find_elements(By.XPATH, "//tr[td//input[@type='button' and @value='>>']]")
    for linha in linhas:
        botao= linha.find_element(By.XPATH, ".//input[@type='button' and @value='>>']")
        botao.click()
    
    click(driver, (By.NAME, "botao7"))
    sleep(1)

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

    if pd.isna(historico) or historico == "-":

        if campos_item_despesa:
            campo_item_despesa = campos_item_despesa[0]
            campo_item_despesa.click()
            campo_item_despesa.send_keys("1")
            click(driver, (By.XPATH, "/html/body/form/center/table[5]/tbody/tr[23]/td[1]/a"))

        else:
            click(driver, (By.XPATH, "/html/body/form/center/table[5]/tbody/tr[22]/td[1]/a"))

        if pd.notna(rascunho["CONVÊNIO Nº"]): 
            click(driver, (By.NAME, "historico"))
            send_keys(driver, (By.NAME, "historico"), (Keys.CONTROL, Keys.END), check_value= False ,clear_field= False)
            send_keys(driver,(By.NAME, "historico"), f" CONVÊNIO  Nº {rascunho["CONVÊNIO Nº"]} ASSINADO E PUBLICADO.", check_value= False, clear_field= False)

        if pd.notna(rascunho["TERMO DE COLABORAÇÃO Nº"]):
            click(driver, (By.NAME, "historico"))
            send_keys(driver, (By.NAME, "historico"), (Keys.CONTROL, Keys.END), check_value= False ,clear_field= False)
            send_keys(driver,(By.NAME, "historico"), f" TERMO DE COLABORAÇÃO Nº {rascunho["TERMO DE COLABORAÇÃO Nº"]} ASSINADO E PUBLICADO.", check_value= False, clear_field= False)

    else:
        if campos_item_despesa:
            campo_item_despesa = campos_item_despesa[0]
            campo_item_despesa.click()
            campo_item_despesa.send_keys("1")

        click(driver, (By.NAME, "historico"))
        send_keys(driver, (By.NAME, "historico"), rascunho["Histórico"])


    # INCLUIR RASCUNHO
    click(driver, (By.ID, "botao13"))
    sleep(0.2)
    # CAPTURA A MENSAGEM APOS INCLUIR O RASCUNHO
    try:
        alert= WebDriverWait(driver, 3).until(EC.alert_is_present())
        texto= alert.text.strip()
        alert.accept()
        if not texto.endswith("includo com sucesso."):
            raise(texto)

    except TimeoutException:
        pass

    sleep(0.5)
    voltou= voltar_efetuar_op(driver)
    if not voltou:
        return "erro_navegacao"