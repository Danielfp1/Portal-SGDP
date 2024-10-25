# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import os
import logging
import time

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.utils.selenium_utils import iniciar_driver, click
from app.utils.file_utils import remover
from app.utils.goias_360_utils import realizar_login

from app.services.sistema_banco_de_dados.page_info.page_info import RELATIVE_PATH, PATH_ESCOLA_ESTRUTURA

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _download_escolas(download_filename: str) -> None:
    """
    Navega até a página de download do Analítico no sistema Goiás 360.

    Args:
        download_filename (str): Nome padrão do arquivo a ser baixado.

    Returns:
        None
    """

    # Inicializa o driver
    driver = iniciar_driver(download_path=RELATIVE_PATH)
    
    # Realiza o login
    realizar_login(driver, os.getenv("GOIAS_360_USERNAME"), os.getenv("GOIAS_360_PASSWORD"))

    # Navega até a página de download
    click(driver, (By.CLASS_NAME, 'icone-educacao360'))
    click(driver, (By.CLASS_NAME, 'icon-escola'))
    click(driver, (By.XPATH, '//*[@id="escola"]/div[1]/div[1]/div/div/div'))
    click(driver, (By.XPATH, '//*[@id="gridEstrutura"]/div[1]/div[1]/div[1]/button[2]'), retries=120, delay=1)

    # Aguarda o download do arquivo
    while not os.path.exists(download_filename):
        time.sleep(1)

    # Finaliza o driver
    driver.quit()

# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================

def buscar_escola_estrutura() -> dict:
    """
    Busca o arquivo Escola Estrutura.xlsx no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    # Nome padrão do arquivo baixado
    download_filename = f"tmp/Escola Estrutura.xlsx"

    logging.info("Removendo relatórios antigos.")
    remover(PATH_ESCOLA_ESTRUTURA)

    logging.info("Baixando arquivo Escola Estrutura.xlsx.")
    _download_escolas(download_filename)

    logging.info("Renomeando arquivo baixado.")
    os.rename(download_filename, PATH_ESCOLA_ESTRUTURA)
    
    logging.info("Arquivo Escola Estrutura baixado com sucesso.")
    return {"message": "Escola estrutura baixado com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}