# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões


# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import click, send_keys, clear, switch_to_frame, click_on_invisible_element

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def acessar_rhnet(driver: webdriver.Chrome):
    """
    Acessa o sistema RHNet com uma instância do WebDriver já logada.
    """

    driver.get("https://aplicacoes.expresso.go.gov.br/")
    click(driver, (By.XPATH, '//*[text()="RHNet"]'))
    switch_to_frame(driver, (By.NAME, "principal"))


def consultar_ocorrencias(driver: webdriver.Chrome, cpf: str, vinculo: str = None) -> list:
    """
    Consulta as ocorrências de um funcionário no sistema RHNet.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        cpf (str): CPF do funcionário.
        vinculo (str, optional): Vínculo do funcionário. Se não informado, procura em todos os vínculos.

    Returns:
        list: Lista de ocorrências encontradas.
    """

    # Consulta o CPF
    click(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
    cpf_field = driver.find_element(By.NAME, "CPF")
    send_keys(driver, (By.NAME, "CPF"), cpf)
    click(driver, (By.NAME, 'Consultar'))
    WebDriverWait(driver, 10).until(EC.staleness_of(cpf_field))

    # Consulta o vínculo
    if vinculo:
        select_options = [option.text for option in driver.find_element(By.NAME, "codVinculo").find_elements(By.TAG_NAME, "option") if option.text]
        for i in reversed(range(len(select_options))):

            if not select_options[i]:
                continue

            cpf_field = driver.find_element(By.NAME, "CPF")
            send_keys(driver, (By.NAME, "codVinculo"), select_options[i])
            click(driver, (By.NAME, 'Consultar'))
            WebDriverWait(driver, 10).until(EC.staleness_of(cpf_field))

            if not EC.alert_is_present()(driver):
                break

    return driver

def consultar_ocorrencias_(driver: webdriver, cpf: str, vinculo: str):
    """
    Consulta as ocorrências no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        cpf (str): CPF a ser consultado.

    Returns:
        bool: Indica se a consulta foi realizada com sucesso.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    # Envia o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)

    # Clica no botão de consultar
    click(driver, (By.NAME, 'Consultar'))

    select_vinuclo = driver.find_element(By.NAME, "codVinculo") # Busca o elemento do status
    
    # Percorre as opções do select e seleciona o vinculo desejado
    for option in select_vinuclo.find_elements(By.TAG_NAME, "option"):
        if str(vinculo) in option.text:
            select_vinuclo.send_keys(option.text)
            return True
    
    raise Exception(f"Vínculo {vinculo} não encontrado.")
