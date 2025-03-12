# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões


# Imports de terceiros
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import click, send_keys, clear, switch_to_frame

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