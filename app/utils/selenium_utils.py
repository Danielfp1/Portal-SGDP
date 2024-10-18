import os
import time
import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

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
    

def click(driver: webdriver, locator: tuple, wait: float = 3, retries: int = 5, delay: int = 1):
    """
    Clica em um elemento da página.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        wait (float): Tempo de espera para o elemento ser clicável.
        retries (int): Número de tentativas para clicar no elemento.
        delay (int): Tempo de espera entre as tentativas.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Aguarda o elemento ser clicável
            WebDriverWait(driver, wait).until(EC.element_to_be_clickable(locator))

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
            logging.error(f"{attempts}ª tentativa: Erro ao clicar no elemento: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

            # Verifica se o número de tentativas foi excedido
            if attempts == retries:

                # Loga o erro
                logging.error(f"Não foi possível clicar no elemento {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())

                # Cria uma exceção para indicar que o elemento não foi encontrado
                raise Exception(f"Não foi possível clicar no elemento {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())


def click_on_invisible_element(driver: webdriver, locator: tuple, retries: int = 5, delay: int = 1):
    """
    Clica em um elemento da página que possui display: none.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        wait (float): Tempo de espera para o elemento ser clicável.
        retries (int): Número de tentativas para clicar no elemento.
        delay (int): Tempo de espera entre as tentativas.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Busca o elemento
            element = driver.find_element(*locator)

            # Clica no elemento
            driver.execute_script("arguments[0].click();", element)

            # Sai do loop
            break
        
        except Exception as e:

            # Incrementa o contador de tentativas
            attempts += 1

            # Loga o erro
            logging.error(f"{attempts}ª tentativa: Erro ao clicar no elemento: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

            # Verifica se o número de tentativas foi excedido
            if attempts == retries:

                # Loga o erro
                logging.error(f"Não foi possível clicar no elemento {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())

                # Cria uma exceção para indicar que o elemento não foi encontrado
                raise Exception(f"Não foi possível clicar no elemento {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())
    

def send_keys(driver: webdriver, locator: tuple, keys: str, wait: float = 3, retries: int = 5, delay: int = 1):
    """
    Insere texto em um campo de texto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        keys (str): Texto a ser inserido no campo.
        wait (float): Tempo de espera para o elemento ser clicável.
        retries (int): Número de tentativas para inserir o texto.
        delay (int): Tempo de espera entre as tentativas.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Aguarda o elemento ser clicável
            WebDriverWait(driver, wait).until(EC.element_to_be_clickable(locator))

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
            logging.error(f"{attempts}ª tentativa: Erro ao inserir texto no campo: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

            # Verifica se o número de tentativas foi excedido
            if attempts == retries:

                # Loga o erro
                logging.error(f"Não foi possível inserir texto no campo {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())

                # Cria uma exceção para indicar que o elemento não foi encontrado
                raise Exception(f"Não foi possível inserir texto no campo {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())


def clear(driver: webdriver, locator: tuple, wait: float = 3, retries: int = 5, delay: int = 1):
    """
    Limpa um campo de texto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        wait (float): Tempo de espera para o elemento ser clicável.
        retries (int): Número de tentativas para limpar o campo.
        delay (int): Tempo de espera entre as tentativas.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Aguarda o elemento ser clicável
            WebDriverWait(driver, wait).until(EC.element_to_be_clickable(locator))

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
            logging.error(f"{attempts}ª tentativa: Erro ao limpar o campo: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

            # Verifica se o número de tentativas foi excedido
            if attempts == retries:

                # Loga o erro
                logging.error(f"Não foi possível limpar o campo {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())

                # Cria uma exceção para indicar que o elemento não foi encontrado
                raise Exception(f"Não foi possível limpar o campo {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())
    

def wait_for_staleness(driver: webdriver, locator: tuple, wait: float = 3, retries: int = 1, delay: int = 1):
    """
    Aguarda até que um elemento fique obsoleto.

    Args:
        driver (WebDriver): Instância do WebDriver.
        locator (tuple): Localizador do elemento.
        wait (float): Tempo de espera para o elemento ficar obsoleto.
        retries (int): Número de tentativas para aguardar o elemento ficar obsoleto.
        delay (int): Tempo de espera entre as tentativas.
    """

    # Inicia o contador de tentativas
    attempts = 0

    # Realiza as tentativas
    while attempts < retries:

        try:

            # Aguarda até que o elemento fique obsoleto
            WebDriverWait(driver, wait).until(EC.staleness_of(driver.find_element(*locator)))

            # Sai do loop
            break
        
        except Exception as e:

            # Incrementa o contador de tentativas
            attempts += 1

            # Loga o erro
            logging.error(f"{attempts}ª tentativa: Erro ao aguardar elemento ficar obsoleto: {e}")

            # Aguarda o tempo de delay antes de tentar novamente
            time.sleep(delay)

            # Verifica se o número de tentativas foi excedido
            if attempts == retries:

                # Loga o erro
                logging.error(f"Não foi possível aguardar elemento ficar obsoleto {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())

                # Cria uma exceção para indicar que o elemento não foi encontrado
                raise Exception(f"Não foi possível aguardar elemento ficar obsoleto {locator} após {retries} tentativas: " + str(e) + "\n" + traceback.format_exc())