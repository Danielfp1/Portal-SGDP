import os
import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_driver
from app.utils.expresso_utils import realizar_login


def __extrair_grupos_de_rubricas(driver: webdriver.Chrome) -> list:
    """
    Extrai os grupos de rubricas exibidos no elemento select.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list: Lista de grupos de rubricas.
    """

    logging.info("Navegando para a página de unidades administrativas.")
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    driver.execute_script('arguments[0].click();', WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Rubrica"]'))))

    logging.info("Extraindo grupos de rubricas do Select.")
    selectElement = driver.find_element(By.NAME, "txtCodigoGrupoRubrica")
    optionElements = selectElement.find_elements(By.TAG_NAME, "option")

    # Itera sobre as opções do select para extrair os grupos
    grupos_de_rubricas = []
    for optionElement in optionElements:

        # Ignora a primeira opção vazia
        if optionElement.text == '':
            continue

        # Cria um dicionário com as informações do grupo
        grupo = \
        {
            'id': optionElement.get_attribute("value"),
            'descricao': optionElement.text
        }

        # Adiciona o grupo à lista
        grupos_de_rubricas.append(grupo)

    # Retorna a lista de grupos
    return grupos_de_rubricas


def __extrair_rubricas(driver: webdriver.Chrome, grupo_de_rubricas: list) -> list:
    """
    Extrai informações das rubricas de cada grupo.

    Args:
        driver (WebDriver): Instância do WebDriver.
        grupo_de_rubricas (list): Lista de dicionários dos grupos de rubricas.

    Returns:
        list: Lista de dicionários com informações das rubricas.
    """

    logging.info("Extraindo as rubricas de cada grupo.")

    # Inicializa a lista de rubricas
    rubricas = []

    # Itera sobre os grupos de rubricas
    for grupo in grupo_de_rubricas:

        # Seleciona o grupo de rubricas
        select = Select(driver.find_element(By.NAME, "txtCodigoGrupoRubrica"))
        select.select_by_value(grupo['id'])
        driver.find_element(By.XPATH, "//*[@value='Pesquisar']").click()

        # Extrai as rubricas da tabela do grupo selecionado
        tbody = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
        trs = tbody.find_elements(By.TAG_NAME, "tr")
        for tr in trs:

            # Extrai as informações da linha
            td = tr.find_elements(By.TAG_NAME, "td")

            # Cria um dicionário com as informações da rubrica
            rubrica = \
            {
                'grupo': grupo['id'],
                'codigo': td[1].text,
                'nome_abreviado': td[2].text,
                'classe': td[3].text,
                'tipo': td[4].text,
                'data_inclusao': td[5].text,
                'status': td[6].text
            }

            # Adiciona a rubrica à lista
            rubricas.append(rubrica)
                
    # Retorna a lista de rubricas
    return rubricas


def buscar_rubricas() -> dict:
    """
    Inicia o webscraping, extrai as rubricas do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    try:
        # Inicia o driver
        driver = iniciar_driver()

        # Realiza o login
        realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

        # Extrai as rubricas
        grupos_de_rubricas = __extrair_grupos_de_rubricas(driver)
        rubricas = __extrair_rubricas(driver, grupos_de_rubricas)

        # Exporta os dados para arquivos Excel
        exportar_para_excel(grupos_de_rubricas, r'tmp/grupos_de_rubricas.xlsx')
        exportar_para_excel(rubricas, r'tmp/rubricas.xlsx')

        # Retorna uma resposta
        return {"message": "Rubricas extraídas com sucesso."}
    
    except Exception as e:
        logging.error('Erro ao buscar rubricas: ' + str(e) + '\n' + traceback.format_exc())
        return {"error": "Erro ao buscar rubricas."}