import logging

from selenium import webdriver
from selenium.webdriver.common.by import By

def realizar_login(driver: webdriver, usuario: str, senha: str) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.
    """

    try:
        logging.info("Iniciando consulta.")
        driver.get("https://aplicacoes.expresso.go.gov.br/")
        driver.find_element(By.ID, "usernameUserInput").send_keys(usuario)
        driver.find_element(By.ID, "password").send_keys(senha)
        driver.find_element(By.XPATH, '//*[text()="Continuar"]').click()
        return True

    except Exception as e:
        logging.error(f"Erro ao realizar login: {e}")
        return False