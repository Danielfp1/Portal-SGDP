# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By

# Imports locais
from app.utils.selenium_utils import click, send_keys

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def realizar_login(driver: webdriver, usuario: str, senha: str) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    try:

        # Acessa a página de login
        driver.get("https://aplicacoes.expresso.go.gov.br/")

        # Envia as credenciais
        send_keys(driver, (By.ID, "usernameUserInput"), usuario)
        send_keys(driver, (By.ID, "password"), senha)

        # Clica no botão de login
        click(driver, (By.XPATH, '//*[text()="Continuar"]'))

        # Retorna True se o login foi realizado com sucesso
        return

    except Exception as e:

        # Loga o erro
        logging.error('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())

        # Retorna False se o login não foi realizado com sucesso
        return False