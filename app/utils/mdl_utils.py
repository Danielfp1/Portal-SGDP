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

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def realizar_login(driver: webdriver.Chrome, user: str, senha: str) -> None:
    """
    Realiza o login no sistema MDL (Modulação) usando as credenciais fornecidas.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        user (str): Nome de usuário para o login.
        senha (str): Senha para o login.

    Raises:
        Exception: Se ocorrer um erro ao realizar o login.
    """
    
    try:

        # Acessa a página de login
        driver.get("https://modulacao.educacao.go.gov.br")

        # Envia as credenciais
        driver.find_element(By.ID, "txtLogin").send_keys(user) 
        driver.find_element(By.ID, "txtSenha").send_keys(senha)

        # Clica no botão de login
        driver.find_element(By.ID, 'btnLogon').click()

    except Exception as e:

        # Registra o erro
        raise Exception('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())
