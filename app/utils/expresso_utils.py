import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By

from app.utils.selenium_utils import click, send_keys

def realizar_login(driver: webdriver, usuario: str, senha: str) -> None:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.
    """

    try:

        # Acessa a página de login
        driver.get("https://aplicacoes.expresso.go.gov.br/")

        # Envia as credenciais
        send_keys(driver, (By.ID, "usernameUserInput"), usuario)
        send_keys(driver, (By.ID, "password"), senha)

        # Clica no botão de login
        click(driver, (By.XPATH, '//*[text()="Continuar"]'))

    except Exception as e:

        # Loga o erro
        logging.error('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())

        # Registra o erro
        raise Exception('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())