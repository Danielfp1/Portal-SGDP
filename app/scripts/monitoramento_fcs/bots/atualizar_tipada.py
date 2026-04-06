from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from ....utils.selenium_utils import iniciar_chrome, click_on_invisible_element, send_keys
from ....utils.rhnet_utils import acessar_rhnet 

global driver

def buscar_tipadas_banco():
    # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/finalizar_atualizacao_base')
    pass

def iniciar_nav_gratificacoes():
    global driver

    if not driver:
        retries = 0
        while retries < 3:
            try:
                driver = iniciar_chrome()
                acessar_rhnet(driver, portal="")
                break
            except:
                if retries != 3:
                    continue
                else:
                    raise NoSuchElementException("Não foi possível inicializar o chrome após 5 tentativas.")

    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Função Comissionada / Gratificação"]'))
    return driver

def atualizar_tipadas_existentes(driver: webdriver, list_tipadas: list):
    for tipada in list_tipadas:
        send_keys(driver, (By.NAME, "filtroGridRH"), tipada["cod_fc"])
        # Nota: Identificar se a tipada possuí variação/porte na checagem do fixo, se possuir ajustar de acordo.
        # A lista das tipadas virão com todas as tipadas (incluíndo as com variações)