# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import List

# Imports de terceiros
from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException

# Imports locais
from app.utils.selenium_utils import clear, select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def ocorrencia_modulacoes(processo, cpf, vinculo, tipo_aposentadoria, data_publicacao, portaria):
    """
    Baixa as modulações dos vínculos fornecidos.
    """

    # Inicia o driver
    driver = iniciar_chrome()
    realizar_login_mdl(driver)

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Cadastro de Ocorrências"]'))).click()

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'cphFuncionalidade_btnNovo'))).click()

    # Preenche o CPF
    # cphFuncionalidade_cphCampos_txtServidor_TxtCodigo
    time.sleep(0.5)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo'))).clear()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtServidor_TxtCodigo'))).send_keys(cpf)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()  # Remove o foco do campo de CPF para consultar 
    time.sleep(0.5)
    try:
        # Try to find the multiselect dropdown button
        btn_vinculo = driver.find_element(By.XPATH, "//button[contains(@class, 'multiselect') and contains(@class, 'dropdown-toggle')]")
        
        # If the button says "Selecione", it means there are multiple options and none is selected
        if "Selecione" in btn_vinculo.text:
            btn_vinculo.click() # Open the dropdown
            time.sleep(0.5) # Wait for the dropdown animation
            
            # Find the option that contains the specific 'vinculo' value.
            # Bootstrap multiselect creates a <ul> with labels for each option.
            opcao_vinculo = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, f"//ul[contains(@class, 'multiselect-container')]//label[contains(., '{vinculo}')]"))
            )
            opcao_vinculo.click() # Click the correct vinculo
            
            # Click the button again to close the dropdown menu
            btn_vinculo.click()
            time.sleep(0.5)
            
    except Exception as e:
        # If the button is not found or throws an error, it means the user only has 1 vinculo 
        # and the system auto-selected it. We just pass and continue the execution.
        pass
    # =====================================================================

    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$txtDataInicial$ctl00'))).click()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$txtDataInicial$ctl00'))).send_keys(data_publicacao)

        # name = "ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia"
        # onchange = "javascript:setTimeout('__doPostBack(\'ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia\',\'\')', 0)""

    # Registrar tipo aposentadoria

    mapa_ocorrencia = {
        "Voluntária": "10",
        "Judicial": "12",
        "Compulsória": "11",
        "Invalidez": "9",
        "Incapacidade": "8"
    }
    
    valor_select = mapa_ocorrencia.get(tipo_aposentadoria)

    if not valor_select:
        raise ValueError(f"Tipo de aposentadoria não mapeado ou inválido: {tipo_aposentadoria}")

    # 3. Encontra o elemento Select na tela
    ddl_ocorrencia = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, 'ctl00$ctl00$cphFuncionalidade$cphCampos$ddlOcorrencia'))
    )

    # 4. Usa a classe Select do Selenium para escolher a opção pelo Value
    select = Select(ddl_ocorrencia)
    select.select_by_value(valor_select)

    # 5. IMPORTANTE: Como o select tem um __doPostBack no onchange, 
    # a página vai dar um refresh parcial. Aguardamos 1 segundo para estabilizar.
    time.sleep(1)

    # Final inserir N°/Ano Portaria:
    ano_publicacao = data_publicacao.split('/')[-1]

    value_ano_portaria = f"{portaria}/{ano_publicacao} - {processo}"
    campo_portaria = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_cphCampos_txtNumeroPortaria'))
    )
    campo_portaria.clear()
    campo_portaria.send_keys(value_ano_portaria)

    time.sleep(0.5)

    campo_incluir = WebDriverWait(driver,10).until(
        EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_btnIncluir'))
    )
    campo_incluir.click()

    time.sleep(0.5)
        
    # Tenta fechar modal de erro e pesquisar novamente
    # except ElementClickInterceptedException:
    #     click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
    #     select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])
    #     data_modulacao = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
    #     data_modulacao.clear()
    #     data_modulacao.send_keys(data)
    #     click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
    #     click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))


    # Retorna o nome do arquivo
    return True