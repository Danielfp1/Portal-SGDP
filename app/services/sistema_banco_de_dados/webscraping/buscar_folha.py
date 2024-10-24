import os
import logging
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By

from app.utils.selenium_utils import alert_is_present, iniciar_driver
from app.utils.file_utils import remover, unzipar
from app.utils.expresso_utils import realizar_login

from app.services.sistema_banco_de_dados.page_info.page_info import PATH_FOLHA, PATH_ESTAGIARIOS_FOLHA

def _limpa_relatorios_antigos() -> None:
    """
    Remove os relatórios antigos.
    """

    logging.info(f"Removendo relatórios antigos.")

    # Verifica se a pasta temporária existe
    if os.path.exists('tmp'):

        # Itera sobre os arquivos na pasta temporária
        for file in os.listdir("tmp"):

            # Verifica se são os arquivos do RHNet pelo nome
            if file.startswith("ARQUIVO_COMPLETO_309") or file.startswith("ARQUIVO_COMPLETO_PESSOAS_SEM_VINCULO"):
                remover(os.path.join("tmp", file))


def _download_arquivo_completo(driver: webdriver, mes_referencia: str, ano_referencia: str, relative_path: str) -> None:
    """
    Navega até a página do arquivo geral no RHNet e realiza o download.

    Args:
        driver (WebDriver): Instância do WebDriver.
        relative_path (str): Caminho relativo do arquivo a ser baixado.

    Returns:
        None

    Raises:
        Exception: Se ocorrer um erro ao baixar o arquivo
    """

    logging.info(f"Entrando no RHNet.")
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

    logging.info(f"Baixando arquivo completo de servidores.")            
    driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="Servidores"]'))
    driver.get(f"https://srh.go.gov.br/srh/servlet/control?cmd=GerarArquivoCompleto&txtAno={ano_referencia}&txtMes={mes_referencia}&idenOrgao=6&conteudoArquivo=I")

    logging.info(f"Aguardando download do arquivo completo.")
    while os.path.exists(relative_path) is False:

        # Verifica se ocorreu um erro pela presença de um alerta
        if alert_is_present(driver):
            message = driver.switch_to.alert.text
            driver.switch_to.alert.accept()
            raise Exception(f"Erro ao baixar arquivo: {message}")
        
        # Aguarda ao menos 1 segundo por loop para evitar sobrecarregar o sistema
        time.sleep(1)


def _download_arquivo_completo_pessoas_sem_vinculo(driver: webdriver, mes_referencia: str, ano_referencia: str, relative_path: str) -> bool:
    """
    Navega até a página do arquivo geral no RHNet e realiza o download.

    Args:
        driver (WebDriver): Instância do WebDriver.
        relative_path (str): Caminho relativo do arquivo a ser baixado.

    Returns:
        bool: Indica se o download foi bem sucedido.
    """

    logging.info(f"Entrando no RHNet.")
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

    logging.info(f"Baixando arquivo completo de pessoas sem vínculo.")
    driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, '//*[text()="Pessoas Sem Vínculo"]'))
    driver.get(f"https://srh.go.gov.br/srh/servlet/control?cmd=GerarArqCompPessoasSemVinculo&txtAno={ano_referencia}&txtMes={mes_referencia}&idenOrgao=6&conteudoArquivo=I")

    logging.info(f"Aguardando download do arquivo completo.")
    while os.path.exists(relative_path) is False:

        # Verifica se ocorreu um erro pela presença de um alerta
        if alert_is_present(driver):
            message = driver.switch_to.alert.text
            driver.switch_to.alert.accept()
            logging.error(f"Erro ao baixar arquivo: {message}")
            return False
        
        # Aguarda 1 segundo. Evita sobrecarregar o sistema.
        time.sleep(1)

    logging.info(f"Arquivo baixado com sucesso.")
    return True
    

def buscar_folha() -> dict:
    """
    Busca a folha de pagamento do sistema RHNet.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    # Verifica qual arquivo geral será baixado
    mes_referencia = datetime.now().strftime('%m')
    ano_referencia = datetime.now().strftime('%Y')

    # Define os caminhos dos arquivos
    download_filename = f"tmp/ARQUIVO_COMPLETO_309_{mes_referencia}{ano_referencia}.zip"
    download_filename_sem_vinculo = f"tmp/ARQUIVO_COMPLETO_PESSOAS_SEM_VINCULO_309_{mes_referencia}{ano_referencia}.zip"
    unzip_filename = f"tmp/ARQUIVO_COMPLETO_309_{mes_referencia}{ano_referencia}.txt"
    unzip_filename2 = f"tmp/ARQUIVO_COMPLETO_2_309_{mes_referencia}{ano_referencia}.txt"
    unzip_filename_sem_vinculo = f"tmp/ARQUIVO_COMPLETO_PESSOAS_SEM_VINCULO_309_{mes_referencia}{ano_referencia}.txt"

    # Limpa relatórios antigos
    _limpa_relatorios_antigos()

    # Realiza download do arquivo geral de pessoas sem vínculo
    driver = iniciar_driver(download_path=os.path.join(os.getcwd(), "tmp"))
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))
    _download_arquivo_completo_pessoas_sem_vinculo(driver, mes_referencia, ano_referencia, download_filename_sem_vinculo)
    driver.quit()

    # Realiza download do arquivo geral
    driver = iniciar_driver(download_path=os.path.join(os.getcwd(), "tmp"))
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))
    _download_arquivo_completo(driver, mes_referencia, ano_referencia, download_filename)
    driver.quit()

    # Unzipa o arquivo
    unzipar(download_filename, "tmp")
    unzipar(download_filename_sem_vinculo, "tmp")

    # Renomeia o arquivo
    os.rename(unzip_filename, PATH_FOLHA)
    os.rename(unzip_filename_sem_vinculo, PATH_ESTAGIARIOS_FOLHA)

    # Remove arquivos desnecessários trazidos juntos
    os.remove(download_filename)
    os.remove(download_filename_sem_vinculo)
    os.remove(unzip_filename2)

    # Retorna uma resposta
    return {"message": "Folha extraída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}