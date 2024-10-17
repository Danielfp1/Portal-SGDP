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
    

def click(driver: webdriver, locator: tuple, retries: int = 5, delay: int = 1):
    """
    Clica em um elemento da página.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        retries (int): Número de tentativas para clicar no elemento.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Busca o elemento
            element = driver.find_element(*locator)

            # Clica no elemento
            element.click()

            # Sai do loop
            break
        
        except Exception as e:

            # Incrementa o contador de tentativas
            attempts += 1

            # Loga o erro
            logging.error(f"Erro ao clicar no elemento: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

    # Verifica se o número de tentativas foi excedido
    if attempts == retries:

        # Cria uma exceção para indicar que o elemento não foi encontrado
        raise Exception(f"Não foi possível clicar no elemento {locator} após {retries} tentativas.")


def send_keys(driver: webdriver, locator: tuple, keys: str, retries: int = 5, delay: int = 1):
    """
    Insere texto em um campo de texto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        keys (str): Texto a ser inserido no campo.
        retries (int): Número de tentativas para inserir o texto.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Busca o elemento
            element = driver.find_element(*locator)

            # Insere o texto no campo
            element.send_keys(keys)

            # Sai do loop
            break
        
        except Exception as e:

            # Incrementa o contador de tentativas
            attempts += 1

            # Loga o erro
            logging.error(f"Erro ao inserir texto no campo: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

    # Verifica se o número de tentativas foi excedido
    if attempts == retries:

        # Cria uma exceção para indicar que o elemento não foi encontrado
        raise Exception(f"Não foi possível inserir texto no campo {locator} após {retries} tentativas.")


def clear(driver: webdriver, locator: tuple, retries: int = 5, delay: int = 1):
    """
    Limpa um campo de texto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        retries (int): Número de tentativas para limpar o campo.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Busca o elemento
            element = driver.find_element(*locator)

            # Limpa o campo
            element.clear()

            # Sai do loop
            break
        
        except Exception as e:

            # Incrementa o contador de tentativas
            attempts += 1

            # Loga o erro
            logging.error(f"Erro ao limpar o campo: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

    # Verifica se o número de tentativas foi excedido
    if attempts == retries:

        # Cria uma exceção para indicar que o elemento não foi encontrado
        raise Exception(f"Não foi possível limpar o campo {locator} após {retries} tentativas.")