import os
import logging
import time
from datetime import datetime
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
            if file.startswith("C H Matriz x Moduladas"):
                remover(os.path.join("tmp", file))


def __download_analitico(driver: webdriver.Chrome, relative_path: str) -> None:
    """
    Navega até a página de download do Analítico no sistema Goiás 360.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        None
    """

    logging.info(f"Baixando arquivo analítico.")
    driver.find_element(By.CLASS_NAME, 'icone-educacao360').click()
    driver.find_element(By.CLASS_NAME, 'icon-estrategia').click()
    driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="C.H. Matriz x C.H. Modulada - Analítico"]'))

    logging.info(f"Aguardando o carregamento da página.")
    WebDriverWait(driver, 120).until(EC.presence_of_element_located((By.XPATH, '//*[@id="cargaHorariaMatrizModuladaAnalitico"]/div/div[2]/div/div[1]/div[1]/div[1]/button[2]'))) # Aguarda o botão de download aparecer
    
    logging.info(f"Realizando o download do arquivo.")
    driver.find_element(By.XPATH, '//*[@id="cargaHorariaMatrizModuladaAnalitico"]/div/div[2]/div/div[1]/div[1]/div[1]/button[2]').click()
    
    logging.info(f"Aguardando o download do arquivo.")
    while not os.path.exists(relative_path):
        time.sleep(1)


def buscar_analitico() -> dict:
    """
    Busca o arquivo analítico no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    try:
        # Define o caminho relativo do arquivo
        relative_path = f"tmp/C H Matriz x Moduladas - Analitico {datetime.now().strftime('%d-%m-%Y')}.xlsx"

        # Inicializa o driver
        driver = iniciar_driver(download_path=os.path.join(os.getcwd(), "tmp"))
        
        # Realiza o login
        realizar_login(driver, os.getenv("GOIAS_360_USERNAME"), os.getenv("GOIAS_360_PASSWORD"))
        
        # Limpa os relatórios antigos
        __limpa_relatorios_antigos()

        # Baixa o arquivo analítico
        __download_analitico(driver, relative_path)

        # Finaliza o driver
        driver.quit()
        
        # Retorna uma resposta
        return {"message": "Analítico baixado com sucesso."}
    
    except Exception as e:
        logging.error('Erro ao buscar o arquivo analítico: ' + str(e) + '\n' + traceback.format_exc())
        return {"error": "Erro ao buscar o arquivo analítico."}