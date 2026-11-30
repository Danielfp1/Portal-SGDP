# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime
import re

# Imports de terceiros
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common import exceptions
from sqlalchemy import or_

# Imports locais
from app.utils.formatacoes_utils import mes_para_numero
from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_SALARIO_MINIMO

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def _extrair_salario_minimo() -> list:
    """
    Extrai o salário mínimo visível no RHNet.

    Returns:
        list: Lista de dicionários com o salário mínimo.
    """

    # Inicia o driver
    with iniciar_chrome() as driver:
        driver.maximize_window()
        # Realiza o login
        realizar_login(driver)
        # realizar_login_portal_antigo(driver)

        # Navega para a página de estruturas salariais
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))
        switch_to_frame(driver, (By.NAME, "principal"))
        click_on_invisible_element(driver, (By.XPATH ,'//*[text()="Contribuição Previdenciária"]'))
        
        # Seleciona a última faixa do inss
        tabela = driver.find_element(By.XPATH, "/html/body/form/center/div/div[2]/div/div[2]/table")
        linhas = tabela.find_elements(By.TAG_NAME, "tr")[1:]
        for linha in linhas[::-1]:
            colunas = linha.find_elements(By.TAG_NAME, "td")
            if colunas[2].text == ' INSS':
                colunas[0].find_element(By.TAG_NAME, "input").click()
                break
        click(driver, (By.NAME, "Consultar"))
        click(driver, (By.XPATH ,'//*[text()="Atualizar Alíquotas de Contribuição Social da Previdência"]'))
        
        # Entra no modal
        driver.switch_to.window(driver.window_handles[1])
        tabela = driver.find_element(By.XPATH, "/html/body/form/center/div/div[2]/div/div[2]/table")
        linhas = tabela.find_elements(By.TAG_NAME, "tr")[1:]
        for linha in linhas:
            colunas = linha.find_elements(By.TAG_NAME, "td")
            if colunas[1].text == '1':
                salario_minimo = colunas[2].text
                break

        # Retorna o valor encontrado
        return [{"vencimento": salario_minimo}]
    
    
# ==================================================================================================================================================================
# Função principal
# ==================================================================================================================================================================


def buscar_salario_minimo() -> dict:
    """
    Inicia o webscraping, extrai o salário mínimo do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo salário mínimo.")
    salario_minimo = _extrair_salario_minimo()

    logging.info("Exportando salário mínimo para Excel.")
    exportar_para_excel(salario_minimo, PATH_SALARIO_MINIMO)
    
    logging.info("Salário mínimo extraído com sucesso.")
    return {"message": "Salário mínimo extraído com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}