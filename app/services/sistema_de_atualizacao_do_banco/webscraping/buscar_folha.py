# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import time
from datetime import datetime
import shutil

# Imports de terceiros
from selenium.webdriver.common.by import By

# Imports locais
from app.utils.selenium_utils import alert_is_present, iniciar_chrome
from app.utils.file_utils import remover, unzipar
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo

from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    RELATIVE_PATH,
    PATH_FOLHA, 
    PATH_FOLHA_SEM_VINCULOS
)


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _download_arquivo_completo(mes_referencia: str, ano_referencia: str, relative_path: str) -> None:
    """
    Navega até a página do arquivo geral no RHNet e realiza o download.

    Args:
        relative_path (str): Caminho relativo do arquivo a ser baixado.

    Returns:
        None

    Raises:
        Exception: Se ocorrer um erro ao baixar o arquivo
    """

    # Inicia o driver e realiza o login
    driver = iniciar_chrome(download_path=RELATIVE_PATH)
    driver.maximize_window()
    # realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))
    realizar_login_portal_antigo(driver)

    # Entra no RHNet e navega até a página do arquivo completo
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))     
    driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="Servidores"]'))
    driver.get(f"https://srh.go.gov.br/srh/servlet/control?cmd=GerarArquivoCompleto&txtAno={ano_referencia}&txtMes={mes_referencia}&idenOrgao=6&conteudoArquivo=I")

    # Aguarda o download do arquivo
    while os.path.exists(relative_path) is False:

        # Verifica se ocorreu um erro pela presença de um alerta
        if alert_is_present(driver):
            raise Exception(f"Erro ao baixar arquivo: {driver.switch_to.alert.text}")
        
        # Aguarda ao menos 1 segundo por loop para evitar sobrecarregar o sistema
        time.sleep(1)

    # Finaliza o driver
    driver.quit()


def _download_arquivo_completo_pessoas_sem_vinculo(mes_referencia: str, ano_referencia: str, relative_path: str) -> None:
    """
    Navega até a página do arquivo geral no RHNet e realiza o download.

    Args:
        relative_path (str): Caminho relativo do arquivo a ser baixado.

    Returns:
        None

    Raises:
        Exception: Se ocorrer um erro ao baixar o arquivo
    """

    # Inicia o driver
    with iniciar_chrome(download_path=RELATIVE_PATH) as driver:
        driver.maximize_window()
        # Realiza o login pelo Expresso
        # realizar_login(driver)
        realizar_login_portal_antigo(driver)

        # Entra no RHNet e navega até a página de pessoas sem vínculo
        driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
        driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
        driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="Pessoas Sem Vínculo"]'))
        driver.get(f"https://srh.go.gov.br/srh/servlet/control?cmd=GerarArqCompPessoasSemVinculo&txtAno={ano_referencia}&txtMes={mes_referencia}&idenOrgao=6&conteudoArquivo=I")

        # Aguarda o download do arquivo
        while os.path.exists(relative_path) is False:

            # Verifica se ocorreu um erro pela presença de um alerta
            if alert_is_present(driver):
                raise Exception(f"Erro ao baixar arquivo: {driver.switch_to.alert.text}")
            
            # Aguarda 1 segundo. Evita sobrecarregar o sistema.
            time.sleep(1)

    
    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_folha() -> dict:
    """
    Busca a folha de pagamento do sistema RHNet.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    # Define os caminhos dos arquivos
    mes_referencia = datetime.now().strftime('%m')
    ano_referencia = datetime.now().strftime('%Y')
    download_filename = rf"{RELATIVE_PATH}\ARQUIVO_COMPLETO_309_{mes_referencia}{ano_referencia}.zip"
    download_filename_sem_vinculo = rf"{RELATIVE_PATH}\ARQUIVO_COMPLETO_PESSOAS_SEM_VINCULO_309_{mes_referencia}{ano_referencia}.zip"
    unzip_filename = rf"{RELATIVE_PATH}\ARQUIVO_COMPLETO_309_{mes_referencia}{ano_referencia}.txt"
    unzip_filename2 = rf"{RELATIVE_PATH}\ARQUIVO_COMPLETO_2_309_{mes_referencia}{ano_referencia}.txt"
    unzip_filename_sem_vinculo = rf"{RELATIVE_PATH}\ARQUIVO_COMPLETO_PESSOAS_SEM_VINCULO_309_{mes_referencia}{ano_referencia}.txt"

    logging.info("Baixando folha.")
    _download_arquivo_completo_pessoas_sem_vinculo(mes_referencia, ano_referencia, download_filename_sem_vinculo)
    _download_arquivo_completo(mes_referencia, ano_referencia, download_filename)

    logging.info("Descompactando arquivos.")
    unzipar(download_filename, RELATIVE_PATH)
    unzipar(download_filename_sem_vinculo, RELATIVE_PATH)
    
    logging.info("Substituindo arquivos antigos.")
    shutil.move(unzip_filename, PATH_FOLHA)
    shutil.move(unzip_filename_sem_vinculo, PATH_FOLHA_SEM_VINCULOS)

    # Remove arquivos desnecessários trazidos juntos
    os.remove(download_filename)
    os.remove(download_filename_sem_vinculo)
    os.remove(unzip_filename2)

    logging.info("Folha extraída com sucesso.")
    return {"message": "Folha extraída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}