import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By

def realizar_login(driver: webdriver.Chrome, usuario: str, senha: str) -> bool:
    """
    Realiza o login no sistema Goiás 360.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    try:
        logging.info("Realizando login pelo Goiás 360.")
        driver.get("https://goias360.educacao.go.gov.br/Login.html")
        driver.find_element(By.ID, "usuario").send_keys(usuario)
        driver.find_element(By.ID, "senha").send_keys(senha)
        driver.find_element(By.XPATH, '//*[@id="login"]/div[1]/div[3]/div/div[2]/div/div[3]/div/input').click()
        return True
    
    except Exception as e:
        logging.error('Erro ao realizar login: ' + str(e) + '\n' + traceback.format_exc())
        return False