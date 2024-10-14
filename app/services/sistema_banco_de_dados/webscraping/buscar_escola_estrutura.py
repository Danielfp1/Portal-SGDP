import os
import logging
import time
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.utils.selenium_utils import iniciar_driver
from app.utils.file_utils import remover
from app.utils.goias_360_utils import realizar_login

def __limpa_relatorios_antigos() -> None:
    """
    Remove os relatórios antigos.
    """

    logging.info(f"Removendo relatórios antigos.")

    # Verifica se a pasta temporária existe
    if os.path.exists('tmp'):

        # Itera sobre os arquivos na pasta temporária
        for file in os.listdir("tmp"):

            # Verifica se são os arquivos do RHNet pelo nome
            if file.startswith("Escola Estrutura.xlsx"):
                remover(os.path.join("tmp", file))


def __download_escolas(driver: webdriver.Chrome, relative_path: str) -> None:
    """
    Navega até a página de download do Analítico no sistema Goiás 360.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        None
    """

    logging.info(f"Baixando escolas.")
    driver.find_element(By.CLASS_NAME, 'icone-educacao360').click()
    driver.find_element(By.CLASS_NAME, 'icon-escola').click()
    driver.find_element(By.XPATH, '//*[@id="escola"]/div[1]/div[1]/div/div/div').click()
    
    logging.info(f"Aguardando o carregamento da página.")
    WebDriverWait(driver, 120).until(EC.presence_of_element_located((By.XPATH, '//*[@id="gridEstrutura"]/div[1]/div[1]/div[1]/button[2]'))) # Aguarda o botão de download aparecer
    
    logging.info(f"Realizando o download do arquivo.")
    driver.find_element(By.XPATH, '//*[@id="gridEstrutura"]/div[1]/div[1]/div[1]/button[2]').click()

    logging.info(f"Aguardando o download do arquivo.")
    while not os.path.exists(relative_path):
        time.sleep(1)


def buscar_escola_estrutura() -> dict:
    """
    Busca o arquivo Escola Estrutura.xlsx no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    try:
        # Define o caminho relativo do arquivo
        relative_path = f"tmp/Escola Estrutura.xlsx"

        # Inicializa o driver
        driver = iniciar_driver(download_path=os.path.join(os.getcwd(), "tmp"))
        
        # Realiza o login
        realizar_login(driver, os.getenv("GOIAS_360_USERNAME"), os.getenv("GOIAS_360_PASSWORD"))
        
        # Limpa os relatórios antigos
        __limpa_relatorios_antigos()

        # Baixa o arquivo 
        __download_escolas(driver, relative_path)

        # Finaliza o driver
        driver.quit()
        
        # Retorna uma resposta
        return {"message": "Escola estrutura baixado com sucesso."}
    
    except Exception as e:
        logging.error('Erro ao buscar o Escola Estrutura: ' + str(e) + '\n' + traceback.format_exc())
        return {"error": "Erro ao buscar o Escola Estrutura."}