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
from app.utils.selenium_utils import send_keys, click

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def realizar_login(driver: webdriver.Chrome, usuario: str, senha: str) -> None:
    """
    Realiza o login no sistema Goiás 360.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.

    Raises:
        Exception: Se ocorrer um erro ao realizar o login.
    """

    try:

        # Acessa a página de login
        driver.get("https://goias360.educacao.go.gov.br/Login.html")

        # Envia as credenciais
        send_keys(driver, (By.ID, "usuario"), usuario)
        send_keys(driver, (By.ID, "senha"), senha)

        # Clica no botão de login
        click(driver, (By.XPATH, '//*[@id="login"]/div[1]/div[3]/div/div[2]/div/div[3]/div/input'))
    
    except Exception as e:

        # Registra o erro
        raise Exception('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())