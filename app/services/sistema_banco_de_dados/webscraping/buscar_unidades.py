import os
import logging

from selenium.webdriver.common.by import By
from selenium.common import exceptions
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from app.utils.pandas_utils import exportar_para_excel
from app.utils.selenium_utils import iniciar_driver, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present
from app.utils.expresso_utils import realizar_login

def __extrair_unidades() -> list:
    """
    Extrai unidades administrativas. visíveis no RHNet.

    Returns:
        list: Lista de dicionários com informações detalhadas das unidades.
    """

    # Iniciando o driver
    driver = iniciar_driver()

    # Realiza login no Expresso
    realizar_login(driver, os.getenv("EXPRESSO_USERNAME"), os.getenv("EXPRESSO_PASSWORD"))

    # Acessa o RHNet
    click(driver, (By.XPATH, '//*[text()="RHNet"]'))

    # Entra no frame principal
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))

    # Clica em Unidades Administrativas
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Unidades Administrativas"]'))

    # Preenche o código do órgão
    send_keys(driver, (By.NAME, "orrhCodg"), "309")

    # Clica em Pesquisar
    click(driver, (By.NAME, "pesquisar"))

    # Aguarda a tabela ser atualizada
    wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"), 2)

    # Extraindo dados da tabela
    table_data = get_table_data(driver, (By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody'))

    # Inicializa lista de unidades
    unidades = []

    # Itera sobre as linhas da tabela
    for row in table_data:
        
        # Limpa o filtro de pesquisa
        clear(driver, (By.NAME, "descPesquisa"), delay=0.1)

        # Procura unidade pelo nome
        send_keys(driver, (By.NAME, "descPesquisa"), row[2], delay=0.1)

        # Clica em Pesquisar
        click(driver, (By.NAME, "pesquisar"), delay=0.1)

        try:

            # Aguarda a tabela ser atualizada
            wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"), 2)

            # Busca unidade
            click(driver, (By.XPATH, f'//*[text()="{row[1]}"]/preceding-sibling::td/input'), delay=0.1, exception=True)

        except (exceptions.UnexpectedAlertPresentException, exceptions.NoSuchElementException) as e:
                
            # Explica possível mensagem de erro no console
            logging.info(f"Tratando erro {e} ao buscar a unidade {row[1]}.")

            # Fecha alerta de erro
            if alert_is_present(driver):
                driver.switch_to.alert.accept()

            # Limpa o filtro
            clear(driver, (By.NAME, "descPesquisa"), delay=0.1)

            # Confirma pesquisa sem filtro
            click(driver, (By.NAME, "pesquisar"), delay=0.1)

            # Aguarda a tabela ser atualizada
            wait_for_staleness_or_timeout(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody"), 2)

            # Busca unidade
            click(driver, (By.XPATH, f'//*[text()="{row[1]}"]/preceding-sibling::td/input'), delay=0.1, exception=True)

        # Clica em Consultar
        click(driver, (By.XPATH, '//*[@value="Consultar"]'), delay=0.1)

        # Inicializa dicionário de unidade
        unidade = \
        {
            'mdl': row[1],
            'nome_folha': row[2],
            'municipio': row[3],
            'unidade_superior': driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')
        }

        # Adiciona unidade à lista
        unidades.append(unidade)

        # Clica em OK
        click(driver, (By.XPATH, '//*[@value="OK"]'), delay=0.1)

    # Encerra o driver
    driver.quit()

    # Retorna lista de unidades
    return unidades


def buscar_unidades() -> dict:
    """
    Função principal do script.

    Realiza a extração de informações das unidades administrativas e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """
    
    logging.info("Extraindo unidade administrativas.")
    unidades = __extrair_unidades()

    logging.info("Exportando unidades para Excel.")
    exportar_para_excel(unidades, r'tmp/unidades.xlsx')

    logging.info("Unidades extraídas com sucesso.")
    return {"message": "Unidades extraídas com sucesso."}