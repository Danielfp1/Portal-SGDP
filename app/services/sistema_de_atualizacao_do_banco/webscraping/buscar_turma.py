# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import os
import logging
import time
import shutil
from datetime import datetime
from selenium.webdriver.common.by import By

from app.utils.selenium_utils import iniciar_chrome, click
from app.utils.goias_360_utils import realizar_login
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import RELATIVE_PATH, PATH_TURMA


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _download_turma(download_filename: str) -> None:
    """
    Navega até a página de download de Quantitativo Alunos Por Turma no Goiás 360.

    Args:
        download_filename (str): Nome do arquivo baixado.
    """
    with iniciar_chrome(download_path=RELATIVE_PATH) as driver:
        # Realiza o login
        realizar_login(driver)

        # Navegação conforme os seletores do Goiás 360 (Módulo Estratégia)
        click(driver, (By.CLASS_NAME, 'icone-educacao360'))
        click(driver, (By.CLASS_NAME, 'icon-estrategia'))
        click(driver, (By.XPATH, '/html/body/div[4]/div[4]/div[6]/a/div/div[1]'))
        
        # Botão de Exportar Excel no grid
        click(driver, (By.XPATH, '/html/body/div[3]/div/div[2]/div/div[1]/div[1]/div[1]/button[2]'), retries=120, delay=1)

        # Aguarda o término do download no diretório temporário
        while not os.path.exists(download_filename):
            time.sleep(1)


# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================

def buscar_turma() -> dict:
    """
    Baixa o arquivo Turma.xlsx (Quantitativo Alunos Por Turma) no sistema Goiás 360.

    Returns:
        dict: Mensagem de sucesso e data/hora da atualização.
    """
    download_filename = rf"{RELATIVE_PATH}\Quantitativo Alunos Por Turma.xlsx"

    logging.info("Iniciando download do arquivo Turma.xlsx no Goiás 360.")
    _download_turma(download_filename)

    logging.info("Substituindo arquivo antigo.")
    shutil.move(download_filename, PATH_TURMA)

    logging.info("Arquivo Turma baixado com sucesso.")
    return {
        "message": "Turma baixado com sucesso.",
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }