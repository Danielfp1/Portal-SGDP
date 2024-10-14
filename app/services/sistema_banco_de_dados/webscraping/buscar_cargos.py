import os
import logging
import traceback

from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from app.utils.pandas_utils import exportar_para_excel

def __iniciar_driver() -> webdriver.Chrome:
    """
    Inicia o webdriver, realiza o login no Expresso e navega para a página de grupos de cargos.

    Returns:
        WebDriver: Instância do WebDriver configurado.
    """

    logging.info("Iniciando driver.")
    driver = webdriver.Chrome()
    driver.implicitly_wait(5)

    logging.info("Iniciando login.")
    driver.get("https://aplicacoes.expresso.go.gov.br/")
    driver.find_element(By.ID, "usernameUserInput").send_keys(os.getenv("EXPRESSO_USERNAME"))
    driver.find_element(By.ID, "password").send_keys(os.getenv("EXPRESSO_PASSWORD"))
    driver.find_element(By.XPATH, '//*[text()="Continuar"]').click()

    logging.info("Navegando para a página de grupos de cargos.")
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    driver.execute_script("arguments[0].click();", driver.find_elements(By.XPATH, '//*[text()="Cargo"]')[1])
    driver.find_element(By.NAME, 'consultarGC').click()
    driver.switch_to.window(driver.window_handles[-1])

    return driver


def __extrair_grupos_cargos(driver: webdriver.Chrome) -> list:
    """
    Extrai informações sobre os grupos de cargos exibidos na tabela.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list: Lista de dicionários contendo informações dos grupos de cargos.
    """

    logging.info("Extraindo grupos de cargos.")
    grupos_de_cargos = []
    table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
    rows = table.find_elements(By.TAG_NAME, "tr")

    # Itera sobre as linhas da tabela
    for row in rows:
        # Extrai as informações da linha
        cells = row.find_elements(By.TAG_NAME, "td")

        # Cria um dicionário com as informações do grupo
        grupo = \
        {
            'id': int(cells[1].text),
            'descricao': cells[2].text,
            'tipo': cells[3].text,
            'categoria_trabalhador': cells[4].text,
            'unidade_de_pagamento': cells[5].text,
            'tipo_de_contrato_de_trabalho': cells[6].text,
            'regime_previdencia': cells[7].text,
            'status': cells[8].text
        }

        # Adiciona o grupo à lista
        grupos_de_cargos.append(grupo)

    # Fecha a janela de consulta
    driver.close()
    driver.switch_to.window(driver.window_handles[0])
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

    # Retorna a lista de grupos de cargos
    return grupos_de_cargos


def __consultar_cargos(driver: webdriver.Chrome, grupo: dict) -> list:
    """
    Consulta os cargos pertencentes a um grupo específico.

    Args:
        driver (WebDriver): Instância do WebDriver.
        grupo (dict): Dicionário contendo informações do grupo de cargos.

    Returns:
        list: Lista de dicionários contendo informações dos cargos.
    """

    logging.info(f"Consultando cargos para o grupo ID {grupo['id']}.")
    cargos = []
    driver.find_element(By.NAME, 'consultarGC').click()

    # Busca o grupo na janela de consulta
    driver.switch_to.window(driver.window_handles[-1])
    driver.find_element(By.NAME, 'filtroGridRh').send_keys(grupo['id'])

    # Itera sobre as linhas da tabela até encontrar o grupo
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')))
    table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
    rows = table.find_elements(By.TAG_NAME, "tr")
    for row in rows:
        cells = row.find_elements(By.TAG_NAME, "td")
        if cells[1].text == str(grupo['id']):
            cells[0].find_element(By.TAG_NAME, "input").click()
            break

    # Consulta os cargos do grupo
    driver.find_element(By.XPATH, '/html/body/form/center/input[1]').click()
    driver.switch_to.window(driver.window_handles[0])
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    Select(driver.find_element(By.NAME, 'txtSituacao')).select_by_visible_text('Todos')
    driver.find_element(By.XPATH, '/html/body/form/div/center/input').click()

    # Itera sobre as linhas da tabela de cargos
    tbody = driver.find_element(By.XPATH, '/html/body/form/div[2]/div[2]/div/div[2]/table/tbody')
    rows = tbody.find_elements(By.TAG_NAME, "tr")
    for row in rows:
        # Extrai as informações da linha
        cells = row.find_elements(By.TAG_NAME, "td")

        # Ignora linhas sem dados
        if cells[0].text == 'Nenhum registro disponível.':
            continue

        # Cria um dicionário com as informações do cargo
        cargo = \
        {
            'id': int(cells[1].text),
            'grupo_cargos_id': grupo['id'],
            'descricao': cells[2].text,
            'estrutura_salarial': cells[4].text,
            'jornada_de_trabalho': cells[5].text,
            'simbolo': cells[6].text,
            'data_de_extincao': datetime.strptime(cells[7].text, '%d/%m/%Y').strftime('%Y-%m-%d') if cells[7].text != '-' else None
        }

        # Adiciona o cargo à lista
        cargos.append(cargo)

    # Limpa o grupo
    driver.find_element(By.XPATH, '/html/body/form/center/input[2]').click()

    # Retorna a lista de cargos
    return cargos


def buscar_cargos():
    """
    Função principal do script.

    Inicia o webscraping, extrai os grupos de cargos e os cargos, e exporta os dados para arquivos Excel.
    """

    try:
        # Inicia o driver
        driver = __iniciar_driver()

        # Extrai os grupos de cargos
        grupos_de_cargos = __extrair_grupos_cargos(driver)

        # Consulta os cargos de cada grupo
        cargos = []
        for grupo in grupos_de_cargos:
            cargos.extend(__consultar_cargos(driver, grupo))

        # Exporta os dados para arquivos Excel
        driver.quit()
        exportar_para_excel(grupos_de_cargos, r'tmp/grupos_de_cargos.xlsx')
        exportar_para_excel(cargos, r'tmp/cargos.xlsx')

        # Retorna uma resposta
        return {"message": "Cargos extraídos com sucesso."}
    
    except Exception as e:
        logging.error('Erro ao buscar cargos: ' + str(e) + '\n' + traceback.format_exc())
        return {"error": "Erro ao buscar cargos."}