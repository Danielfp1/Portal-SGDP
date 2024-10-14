import os
import time
import logging

from selenium import webdriver

def iniciar_driver(download_path: str = None, headless: bool = False) -> webdriver.Chrome:
    """
    Inicia o WebDriver.

    Args:
        download_path (str): Caminho onde os arquivos serão baixados.
        headless (bool): Indica se o navegador será iniciado em modo headless.

    Returns:
        WebDriver: Instância do WebDriver configurado.
    """

    # Configura as opções do WebDriver
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized") # Inicia o navegador maximizado

    # Configura o WebDriver para iniciar em modo headless
    if headless:
        options.add_argument("--headless")
    
    # Configura as opções de download do WebDriver
    if download_path:
        options.add_experimental_option('prefs', {
            "download.default_directory": download_path,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True
        })

    # Inicia o WebDriver
    driver = webdriver.Chrome(options=options)

    # Configura o tempo de espera implícito
    driver.implicitly_wait(3)

    # Retorna o WebDriver configurado
    return driver


def alert_is_present(driver: webdriver) -> bool:
    """
    Verifica se um alerta está presente na página.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        bool: Indica se um alerta está presente.
    """

    try:
        
        # Tenta acessar o alerta. Se não existir, uma exceção será lançada
        driver.switch_to.alert

        # Retorna True se o alerta estiver presente
        return True
    
    except:

        # Retorna False se o alerta não estiver presente
        return False