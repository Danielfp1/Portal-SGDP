import os
import logging

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import UnexpectedAlertPresentException

def iniciar_driver() -> webdriver.Chrome:
    """
    Inicia e configura o WebDriver do Selenium.

    Returns:
        WebDriver: Instância do WebDriver configurado.
    """
    driver = webdriver.Chrome()
    driver.implicitly_wait(5)
    return driver

def realizar_login(driver: webdriver.Chrome, usuario: str, senha: str) -> None:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        usuario (str): Nome de usuário.
        senha (str): Senha do usuário.
    """
    logging.info("Iniciando consulta.")
    driver.get("https://aplicacoes.expresso.go.gov.br/")
    driver.find_element(By.ID, "usernameUserInput").send_keys(usuario)
    driver.find_element(By.ID, "password").send_keys(senha)
    driver.find_element(By.XPATH, '//*[text()="Continuar"]').click()

def buscar_unidades() -> list:
    """
    Busca todas as unidades visíveis no RHNet.

    Returns:
        list: Lista com todas as unidades visíveis no RHNet.
    """

    a = 1/0


    options = webdriver.ChromeOptions()
    options.add_argument('--log-level=ALL')  # Capture all logs

    # Inicializa o driver na página de login do Expresso
    logging.info("Iniciando consulta.")
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(5)
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Realiza o login
    driver.find_element(By.ID, "usernameUserInput").send_keys(os.getenv("EXPRESSO_USERNAME"))
    driver.find_element(By.ID, "password").send_keys(os.getenv("EXPRESSO_PASSWORD"))
    driver.find_element(By.XPATH, '//*[text()="Continuar"]').click()

    # Acessa a página de unidades administrativas
    driver.find_element(By.XPATH, '//*[text()="RHNet"]').click()
    driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
    driver.execute_script('arguments[0].click();', WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Unidades Administrativas"]'))))
    driver.find_element(By.NAME, "orrhCodg").send_keys("309")
    driver.find_element(By.NAME, "pesquisar").click()

    # Extrai as unidades
    unidades = []
    table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
    trs = table.find_elements(By.TAG_NAME, 'tr')
    for tr in trs:
        tds = tr.find_elements(By.TAG_NAME, 'td')
        unidade = {'mdl': tds[1].text, 'nome_folha': tds[2].text, 'municipio': tds[3].text}
        unidades.append(unidade)

    # Busca os detalhes de cada unidade
    for unidade in unidades:
        
        # Reseta flag de sucesso
        sucesso = False

        # Pesquisa unidade
        driver.find_element(By.NAME, "descPesquisa").clear()
        driver.find_element(By.NAME, "descPesquisa").send_keys(unidade['nome_folha'])
        driver.find_element(By.NAME, "pesquisar").click()

        # Consulta unidade
        while not sucesso:
            try:
                table = driver.find_element(By.XPATH, '/html/body/form/div/div[2]/div/div[2]/table/tbody')
                trs = table.find_elements(By.TAG_NAME, 'tr')        
                for tr in trs:
                    tds = tr.find_elements(By.TAG_NAME, 'td')
                    if tds[1].text == unidade['mdl']:
                        tr.find_element(By.TAG_NAME, 'input').click()
                        driver.find_element(By.XPATH, '//*[@value="Consultar"]').click()
                        unidade_superior = driver.find_element(By.NAME, 'codUnidadeAdmSuperior').get_attribute('value')
                        unidade['unidade_superior'] = unidade_superior
                        driver.find_element(By.XPATH, '//*[@value="OK"]').click()
                        sucesso = True
                        break

                if not sucesso:
                    driver.find_element(By.NAME, "descPesquisa").clear()
                    driver.find_element(By.NAME, "pesquisar").click()

            except StaleElementReferenceException:
                pass

            except UnexpectedAlertPresentException:
                driver.find_element(By.NAME, "descPesquisa").clear()
                driver.find_element(By.NAME, "pesquisar").click()

            except Exception:
                driver = iniciar_driver()
                realizar_login(driver, env["EXPRESSO_USER"], env["EXPRESSO_SENHA"])
                navegar_para_unidades(driver)