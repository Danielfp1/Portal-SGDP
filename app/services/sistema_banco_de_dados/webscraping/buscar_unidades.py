import os
import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common import exceptions

from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_driver, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data
from app.utils.expresso_utils import realizar_login


def __prepara_driver() -> webdriver.Chrome:
    """
    Inicializa o WebDriver e realiza o login no sistema Expresso.

    Returns:
        WebDriver: Instância do WebDriver.
    """

    logging.info("Iniciando o driver.")
    driver = iniciar_driver()

    logging.info("Realizando login no sistema Expresso.")
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

    logging.info("Navegando para página de unidades.")
    click(driver, (By.XPATH, '//*[text()="RHNet"]'))
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Unidades Administrativas"]'))
    send_keys(driver, (By.NAME, "orrhCodg"), "309")
    click(driver, (By.NAME, "pesquisar"))

    return driver


def __extrair_detalhes_unidades(driver: webdriver.Chrome) -> list:
    """
    Extrai unidades administrativas. visíveis no RHNet.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list: Lista de dicionários com informações detalhadas das unidades.
    """

    logging.info("Extraindo dados da tabela.")
    table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'))

    for row in table_data:
        print(row)

    # for unidade in unidades:

    #     # Pesquisa unidade pelo nome
    #     clear(driver, (By.NAME, "descPesquisa"))
    #     send_keys(driver, (By.NAME, "descPesquisa"), unidade['nome_folha'])
    #     click(driver, (By.NAME, "pesquisar"))

    #     # Aguarda a tabela ser atualizada
    #     wait_for_staleness(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"))

    #     # Realiza consulta até encontrar a unidade
    #     while True:

    #         try:

    #             # Reencontra a tabela a cada unidade ou quando ocorre erro
    #             table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
    #             trs = table.find_elements(By.TAG_NAME, 'tr')   

    #             # Itera sobre as linhas da tabela
    #             for tr in trs:

    #                 # Extrai as informações da linha
    #                 tds = tr.find_elements(By.TAG_NAME, 'td')

    #                 # Verifica por múltiplas unidades com o mesmo nome utilizando o código MDL
    #                 if tds[1].text == unidade['mdl']:

    #                     # Consulta detalhes da unidade
    #                     click(driver, (By.TAG_NAME, 'input'))
    #                     click(driver, (By.XPATH, '//*[@value="Consultar"]'))
    #                     unidade_superior = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')
    #                     unidade['unidade_superior'] = unidade_superior
    #                     click(driver, (By.XPATH, '//*[@value="OK"]'))
    #                     break

    #         # Reinicia a consulta se ocorrer erro
    #         except Exception as e:
    #             logging.error(f"Erro ao consultar unidade: {e}. Tentando novamente.")
    #             driver.quit()
    #             driver = __prepara_driver()

    # # Retorna lista de unidades com detalhes       
    # return unidades


def buscar_unidades() -> dict:
    """
    Função principal do script.

    Realiza a extração de informações das unidades administrativas e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """
        
    logging.info("Preparando o driver.")
    driver = __prepara_driver()

    logging.info("Extraindo unidade administrativas.")
    unidades = __extrair_detalhes_unidades(driver, unidades)

    logging.info("Fechando o driver.")
    driver.quit()

    logging.info("Exportando unidades para Excel.")
    exportar_para_excel(unidades, r'tmp/unidades.xlsx')

    logging.info("Unidades extraídas com sucesso.")
    return {"message": "Unidades extraídas com sucesso."}