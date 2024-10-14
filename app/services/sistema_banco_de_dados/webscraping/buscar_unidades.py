import os
import logging
import traceback

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import UnexpectedAlertPresentException

from app.utils.pandas_utils import exportar_para_excel

def __iniciar_driver() -> webdriver.Chrome:
    """
    Inicia o webdriver, realiza o login no Expresso e navega para a página de unidades administrativas.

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

    logging.info("Navegando para página de unidades.")
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    driver.execute_script('arguments[0].click();', WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Unidades Administrativas"]'))))
    driver.find_element(By.NAME, "orrhCodg").send_keys("309")
    driver.find_element(By.NAME, "pesquisar").click()

    return driver


def __extrair_unidades(driver: webdriver.Chrome) -> list:
    """
    Extrai informações sobre as unidades exibidas na tabela.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list: Lista de dicionários contendo informações das unidades.
    """

    logging.info("Extraindo unidades administrativas.")
    unidades = []
    table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
    trs = table.find_elements(By.TAG_NAME, 'tr')

    for tr in trs:
        # Extrai as informações da linha
        tds = tr.find_elements(By.TAG_NAME, 'td')

        # Cria um dicionário com as informações da unidade
        unidade = \
        {
            'mdl': tds[1].text,
            'nome_folha': tds[2].text,
            'municipio': tds[3].text
        }

        # Adiciona unidade à lista
        unidades.append(unidade)

    return unidades


def __extrair_detalhes_unidades(driver: webdriver.Chrome, unidades: list) -> list:
    """
    Extrai detalhes das unidades administrativas.

    Args:
        driver (WebDriver): Instância do WebDriver.
        unidades (list): Lista de dicionários com informações das unidades.

    Returns:
        list: Lista de dicionários com informações detalhadas das unidades.
    """

    logging.info("Consultando detalhes das unidades administrativas.")
    for unidade in unidades:
        # Reseta flag de sucesso
        sucesso = False

        # Pesquisa unidade pelo nome
        driver.find_element(By.NAME, "descPesquisa").clear()
        driver.find_element(By.NAME, "descPesquisa").send_keys(unidade['nome_folha'])
        driver.find_element(By.NAME, "pesquisar").click()

        # Realiza consulta até encontrar a unidade
        while not sucesso:
            try:
                # Itera sobre as linhas da tabela
                table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
                trs = table.find_elements(By.TAG_NAME, 'tr')        
                for tr in trs:

                    # Extrai as informações da linha
                    tds = tr.find_elements(By.TAG_NAME, 'td')

                    # Verifica por múltiplas unidades com o mesmo nome utilizando o código MDL
                    if tds[1].text == unidade['mdl']:
                        tr.find_element(By.TAG_NAME, 'input').click()
                        driver.find_element(By.XPATH, '//*[@value="Consultar"]').click()
                        unidade_superior = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')
                        unidade['unidade_superior'] = unidade_superior
                        driver.find_element(By.XPATH, '//*[@value="OK"]').click()
                        sucesso = True
                        break

                # Se não encontrou a unidade, limpa o campo de pesquisa e tenta novamente
                if not sucesso:
                    driver.find_element(By.NAME, "descPesquisa").clear()
                    driver.find_element(By.NAME, "pesquisar").click()

            except StaleElementReferenceException:
                pass

            except UnexpectedAlertPresentException:
                driver.find_element(By.NAME, "descPesquisa").clear()
                driver.find_element(By.NAME, "pesquisar").click()

            except Exception:
                logging.info("Erro ao consultar unidade. Tentando novamente.")
                driver.quit()
                driver = __iniciar_driver()
                
    return unidades


def buscar_unidades() -> dict:
    """
    Função principal do script.

    Realiza a extração de informações das unidades administrativas e exporta para um arquivo Excel.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    try:
        # Inicia o driver
        driver = __iniciar_driver()

        # Extrai as unidades
        unidades = __extrair_unidades(driver)

        # Extrai detalhes das unidades
        unidades = __extrair_detalhes_unidades(driver, unidades)

        # Finaliza o driver
        driver.quit()

        # Exporta as unidades para um arquivo Excel
        exportar_para_excel(unidades, r'tmp/unidades.xlsx')

        # Retorna uma resposta
        return {"message": "Unidades extraídas com sucesso."}
    
    except Exception as e:
        logging.error('Erro ao buscar unidades: ' + str(e) + '\n' + traceback.format_exc())
        return {"error": "Erro ao buscar unidades."}