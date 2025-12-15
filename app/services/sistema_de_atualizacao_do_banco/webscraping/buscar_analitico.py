# Imports padrões
import os
import logging
import time
from datetime import datetime
import shutil

# Imports de terceiros
from selenium.webdriver.common.by import By


# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros

# Imports locais
from app.utils.selenium_utils import iniciar_chrome, click, click_on_invisible_element, wait_for_staleness_or_timeout
from app.utils.file_utils import remover
from app.utils.goias_360_utils import realizar_login
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import RELATIVE_PATH, PATH_ANALITICO


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _download_analitico(download_filename: str) -> None:
    """
    Navega até a página de download do Analítico no sistema Goiás 360.

    Args:
        download_filename (str): Nome padrão do arquivo a ser baixado.

    Returns:
        None
    """

    # Inicializa o driver
    with iniciar_chrome(download_path=RELATIVE_PATH) as driver:

        # Realiza o login
        realizar_login(driver)

        # Navega até a página de download do analítico
        click(driver, (By.CLASS_NAME, 'icone-educacao360'))
        click(driver, (By.CLASS_NAME, 'icon-estrategia'))
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="C.H. Matriz x C.H. Modulada - Analítico"]'))
        click(driver, (By.XPATH, '//*[@id="cargaHorariaMatrizModuladaAnalitico"]/div/div[2]/div/div[1]/div[1]/div[1]/button[2]'), retries=120, delay=1)

        # Aguarda o download do arquivo
        while not os.path.exists(download_filename):

            # Verifica por modal de erro
            if driver.find_element(By.XPATH, '//*[text()="Ocorreu um erro!"]').is_displayed():
                raise Exception("Erro ao baixar o arquivo analítico.")

            # Aguarda 1 segundo antes da próxima verificação
            time.sleep(1)


# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_analitico() -> dict:
    """
    Busca o arquivo analítico no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """
    
    # Define o caminho de download com nome padrão do arquivo
    download_filename = rf"{RELATIVE_PATH}\C H Matriz x Moduladas - Analitico {datetime.now().strftime('%d-%m-%Y')}.xlsx"

    logging.info("Baixando arquivo analítico.")
    _download_analitico(download_filename)

    logging.info("Substituiindo arquivo antigo.")
    shutil.move(download_filename, PATH_ANALITICO)
    
    logging.info("Download do analítico concluído.")
    return {"message": "Analítico baixado com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    