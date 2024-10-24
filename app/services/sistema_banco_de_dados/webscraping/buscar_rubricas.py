import os
import logging
from datetime import datetime

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.common import exceptions

from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_driver, click, click_on_invisible_element, wait_for_staleness_or_timeout, switch_to_frame, get_table_data, select_option
from app.utils.expresso_utils import realizar_login

# Define o caminho relativo do arquivo
relative_path_grupos_de_rubricas = r'tmp/grupos_de_rubricas.xlsx'
relative_path_rubricas = r'tmp/rubricas.xlsx'


def _extrair_rubricas() -> tuple:
    """
    Extrai as rubricas e grupos de rubricas visíveis no RHNet.

    Returns:
        tuple: Tupla com os grupos de rubricas e rubricas.
    """

    # Inicia o driver
    driver = iniciar_driver()

    # Realiza o login
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

    # Entra no RHNet
    click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

    # Muda para o frame principal
    switch_to_frame(driver, (By.NAME, "principal"))

    # Navega até a página de consulta de rubricas
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Rubrica"]'))

    # Aguarda as rubricas carregarem
    wait_for_staleness_or_timeout(driver, (By.NAME, "txtCodigoGrupoRubrica"))

    # Extrai os grupos de rubricas do select
    select = Select(driver.find_element(By.NAME, "txtCodigoGrupoRubrica"))
    grupos_de_rubricas = [{'id': option.get_attribute("value"), 'descricao': option.text} for option in select.options if option.text]

    # Inicializa a lista de rubricas
    rubricas = []

    # Itera sobre os grupos de rubricas
    for grupo in grupos_de_rubricas:

        # Seleciona o grupo de rubricas
        select_option(driver, (By.NAME, "txtCodigoGrupoRubrica"), option_value=grupo['id'])

        # Confirma
        click(driver, (By.XPATH, "//*[@value='Pesquisar']"))

        try:

            # Aguarda a tabela carregar
            wait_for_staleness_or_timeout(driver, None, driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'), 2)

        except exceptions.NoSuchElementException:

            # Confirma novamente caso o clique anterior não tenha funcionado
            click(driver, (By.XPATH, "//*[@value='Pesquisar']"))

            # Aguarda a tabela carregar
            wait_for_staleness_or_timeout(driver, None, driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'), 2)

        # Extrai as rubricas da tabela do grupo selecionado
        table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'))

        # Itera sobre as linhas da tabela para buscar as rubricas
        for row in table_data:

            # Cria um dicionário com as informações da rubrica
            rubrica = \
            {
                'id': row[1],
                'grupo_rubricas_id': grupo['id'],
                'nome_abreviado': row[2],
                'classe': row[3],
                'tipo': row[4],
                'data_inclusao': datetime.strptime(row[5], "%d/%m/%Y").strftime("%Y-%m-%d"),
                'status': row[6]
            }

            # Adiciona a rubrica à lista
            rubricas.append(rubrica)

    # Retorna os grupos de rubricas e rubricas
    return grupos_de_rubricas, rubricas


def buscar_rubricas() -> dict:
    """
    Inicia o webscraping, extrai as rubricas do sistema RHNet e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Extraindo rubricas.")
    grupos_de_rubricas, rubricas = _extrair_rubricas()

    logging.info("Exportando rubricas para Excel.")
    exportar_para_excel(grupos_de_rubricas, r'tmp/grupos_de_rubricas.xlsx')
    exportar_para_excel(rubricas, r'tmp/rubricas.xlsx')

    logging.info("Rubricas extraídas com sucesso.")
    return {"message": "Rubricas extraídas com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}