from datetime import datetime
import os
import logging
import time
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.utils.selenium_utils import iniciar_driver, click
from app.utils.file_utils import remover
from app.utils.goias_360_utils import realizar_login

from app.services.sistema_banco_de_dados.page_info.page_info import PATH_ESCOLA_ESTRUTURA

def _limpa_relatorios_antigos() -> None:
    """
    Remove os relatórios antigos.
    """

    logging.info(f"Removendo relatórios antigos.")
    if os.path.exists(PATH_ESCOLA_ESTRUTURA):
        os.remove(PATH_ESCOLA_ESTRUTURA)


def _download_escolas(driver: webdriver.Chrome, download_filename: str) -> None:
    """
    Navega até a página de download do Analítico no sistema Goiás 360.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        None
    """

    logging.info(f"Baixando escolas.")
    click(driver, (By.CLASS_NAME, 'icone-educacao360'))
    click(driver, (By.CLASS_NAME, 'icon-escola'))
    click(driver, (By.XPATH, '//*[@id="escola"]/div[1]/div[1]/div/div/div'))
    
    logging.info(f"Aguardando o carregamento da página.")
    WebDriverWait(driver, 120).until(EC.presence_of_element_located((By.XPATH, '//*[@id="gridEstrutura"]/div[1]/div[1]/div[1]/button[2]'))) # Aguarda o botão de download aparecer
    
    logging.info(f"Realizando o download do arquivo.")
    click(driver, (By.XPATH, '//*[@id="gridEstrutura"]/div[1]/div[1]/div[1]/button[2]'))

    logging.info(f"Aguardando o download do arquivo.")
    while not os.path.exists(download_filename):
        time.sleep(1)
    logging.info(f"Download concluído.")


def buscar_escola_estrutura() -> dict:
    """
    Busca o arquivo Escola Estrutura.xlsx no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    # Define o caminho relativo do arquivo
    download_filename = f"tmp/Escola Estrutura.xlsx"

    # Inicializa o driver
    driver = iniciar_driver(download_path=os.path.join(os.getcwd(), "tmp"))
    
    # Realiza o login
    realizar_login(driver, os.getenv("GOIAS_360_USERNAME"), os.getenv("GOIAS_360_PASSWORD"))
    
    # Limpa os relatórios antigos
    _limpa_relatorios_antigos()

    # Baixa o arquivo 
    _download_escolas(driver, download_filename)

    # Finaliza o driver
    driver.quit()

    # Renomeia o arquivo
    os.rename(download_filename, PATH_ESCOLA_ESTRUTURA)
    
    # Retorna uma resposta
    return {"message": "Escola estrutura baixado com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}