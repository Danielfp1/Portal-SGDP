import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By

def realizar_login(driver: webdriver.Chrome, user: str, senha: str) -> bool:
    """
    Realiza o login no sistema MDL (Modulação) usando as credenciais fornecidas.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        user (str): Nome de usuário para o login.
        senha (str): Senha para o login.

    Returns:
        bool: Indica se o login foi realizado com sucesso
    """
    
    try:
        logging.info("Realizando login pelo MDL.")
        driver.get("https://modulacao.educacao.go.gov.br")
        driver.find_element(By.ID, "txtLogin").send_keys(user) 
        driver.find_element(By.ID, "txtSenha").send_keys(senha)
        driver.find_element(By.ID, 'btnLogon').click()
        return True

    except Exception as e:
        logging.error('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())
        return False