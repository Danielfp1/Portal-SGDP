# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================
import sys, os
from datetime import datetime, date
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) 
import pandas as pd
from pathlib import Path

from time import sleep
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from app.utils.selenium_utils import click, send_keys, switch_to_frame, select_option, find, switch_to_window, iniciar_chrome, get_table_data
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import Select,WebDriverWait
# # ===============================
# # Automações e Funções
# # ===============================

def acessar_menu_orcamento(driver, opcao, campo):

    xpath_opcao = f'//div[normalize-space(.)="{opcao}"]'

    try:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Verifica se o submenu já está aberto
        opcoes = driver.find_elements(By.XPATH, xpath_opcao)

        if not any(elemento.is_displayed() for elemento in opcoes):

            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "menu"))

            try:
                ex_orcamento = WebDriverWait(driver, 5).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, '//*[normalize-space(.)="Ex.Orçamento"]') if elemento.is_displayed()), False))
                ex_orcamento.click()

            except Exception:

                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "ferramenta"))

                janela_a = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, "/html/body/table/tbody/tr[2]/td[3]/a")))
                janela_a.click()
                sleep(1)

                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "menu"))

                ex_orcamento = WebDriverWait(driver, 5).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, '//*[normalize-space(.)="Ex.Orçamento"]') if elemento.is_displayed()), False))
                ex_orcamento.click()

        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        elemento = WebDriverWait(driver, 10).until(lambda d: next((elemento for elemento in d.find_elements(By.XPATH, xpath_opcao) if elemento.is_displayed()), False))

        elemento.click()
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, campo)))

        return True

    except Exception as erro:
        return False


def acessar_consulta_empenhos(driver):
    return acessar_menu_orcamento(driver, "Consulta Elemento SubElemento", "txtCodigoOrgao")


def acessar_migracao_saldo(driver):
    return acessar_menu_orcamento(driver,"Migrar Saldo Entre Elemento SubElemento", "txtCodigoOrgaoOrigem")
        


def consultar_saldos_sequencial(driver, sequencial):

    sequencial= str(int(sequencial))

    send_keys(driver, (By.NAME, "txtCodigoOrgao"), "2401")
    click(driver, (By.XPATH, '//*[@value="Consultar"]'))

    click(driver, (By.NAME, sequencial))
    sleep(1)

    dados= get_table_data(driver, (By.XPATH, "/html/body/form/center/table[2]"))
    dados= dados[1:]

    df_siofi= pd.DataFrame(dados, columns=["Codigo Nat. Despesa", "Elemento", "SubElemento", "Valor", "Saldo Empenhado", "Saldo a Empenhar"], dtype=str)

    return df_siofi



def preparar_transferencia(driver, migracao):

    # recupera os dados da migração
    sequencial= str(int(migracao["sequencial"]))
    de= str(migracao["de"])
    para= str(migracao["para"])
    valor_centavos= migracao["valor_centavos"]

    # valida os codigos e os valores
    if not de.isascii() or not de.isdigit():
        raise ValueError("Natureza de origem inválida.")

    if not para.isascii() or not para.isdigit():
        raise ValueError("Natureza de destino inválida.")
    
    if int(de) == int(para):
        raise ValueError("Origem e destino são iguais.")

    if type(valor_centavos) is not int or valor_centavos <= 0:
        raise ValueError("Valor da migração inválido.")

    valor= f"{valor_centavos // 100}.{valor_centavos % 100:02d}"

    send_keys(driver, (By.NAME, "txtCodigoOrgaoOrigem"), "2401")
    click(driver, (By.XPATH, '//*[@value="Incluir"]'))

    # localiza a tabela de sequenciais
    tabela= WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.XPATH, "/html/body/form/center/table[2]")))
    encontrou_sequencial= False

    for linha in tabela.find_elements(By.TAG_NAME, "tr"):
        
        colunas= linha.find_elements(By.TAG_NAME, "td")
        if not colunas:
            continue

        codigo= colunas[0].text.strip()
        if codigo.isdigit() and int(codigo) == int(sequencial):
            linha.find_element(By.TAG_NAME, "input").click()
            encontrou_sequencial= True
            break

    if not encontrou_sequencial:
        raise ValueError(f"Sequencial {sequencial} não encontrado.")

    # localiza a linha da natureza de origem
    xpath_origem= (
        f'/html/body/form/center/table[3]//tr'
        f'[td[2][normalize-space(.)="{de}"]]'
    )

    WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.XPATH, xpath_origem)))
    send_keys(driver, (By.ID, "txtJustificativa"), "Migração de saldo.", check_value=False)
    click(driver, (By.XPATH, f'{xpath_origem}//input[@type="radio"]'))

    # preenche os valores
    send_keys(driver, (By.XPATH, f"{xpath_origem}/td[6]/input"), valor, check_value=False)
    send_keys(driver, (By.XPATH, f"{xpath_origem}/td[7]/input"), para)

    # teste 

    # avanã para a tela de confirmação
    click(driver, (By.XPATH, '//*[@value="Continuar"]'))
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@value="Confirmar"]')))




def confirmar_transferencia(driver):
    
    botao_confirmar = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "btnConfirmar")))
    botao_confirmar.click()

    try:
        WebDriverWait(driver, 15).until(EC.visibility_of_element_located((By.XPATH, '//*[normalize-space(.)="Migração realizada com sucesso."]')))

    except TimeoutException:
        raise RuntimeError("Resultado da migração não identificado. Confira o SIOFI antes de executar novamente.")

    
    return True