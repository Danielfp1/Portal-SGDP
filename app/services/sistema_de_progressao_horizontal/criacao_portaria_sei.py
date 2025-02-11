from selenium import webdriver
from selenium.webdriver.common.by import By
from dotenv import load_dotenv
import os
from sqlalchemy import create_engine, text
import time
import json

load_dotenv()
connection_string = os.getenv('DATABASE_URI')
engine = create_engine(connection_string)

def enviar_portaria (processoSEI, numeroPortaria):

    # Caminho do arquivo local (substitua pelo caminho correto)
    caminho_arquivo = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')

    # Ler o conteúdo do arquivo HTML
    with open(caminho_arquivo, "r", encoding="utf-8") as file:
        html_content = file.read()

    html_content = html_content.replace("<br><p style='text-align: center'>ESTADO DE GOIÁS</p>    <p style='text-align: center'>SECRETARIA DE ESTADO DA EDUCAÇÃO</p><br>    <p style='text-align: center'>PORTARIA Nº 0659, de 10 de fevereiro de 2025</p><br>", "")

    browser = webdriver.Chrome()
    browser.implicitly_wait(10)   
    browser.get('https://sei.go.gov.br')
    browser.find_element(By.ID, 'txtUsuario').send_keys(os.getenv('USER'))
    browser.find_element(By.ID, 'pwdSenha').send_keys(os.getenv('PASS'))
    select_element = browser.find_element(By.ID, 'selOrgao')
    for option in select_element.find_elements(By.TAG_NAME, 'option'):
        if option.text == 'SEDUC':
            option.click()
            break
    browser.find_element(By.ID, 'Acessar').click() 
    browser.execute_script("arguments[0].click()", browser.find_element(By.ID, 'lnkInfraUnidade'))
    browser.execute_script("arguments[0].click()", browser.find_element(By.XPATH, "//*[text()='SEDUC/SGDP-15916']"))
    browser.find_element(By.ID, 'txtPesquisaRapida').clear()
    browser.find_element(By.ID, 'txtPesquisaRapida').send_keys(processoSEI)
    browser.execute_script("document.getElementById('frmProtocoloPesquisaRapida').submit();")
    browser.switch_to.frame("ifrVisualizacao")
    browser.execute_script("arguments[0].click()", browser.find_element(By.CSS_SELECTOR, "[title='Incluir Documento']"))

    browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, "//*[text()='Portaria']"))

    browser.find_element(By.ID, "txtNumero").send_keys(numeroPortaria)
    browser.find_element(By.ID, "txtNomeArvore").send_keys(" - SEDUC")
    browser.find_element(By.ID, "lblRestrito").click()
    
    select_element = browser.find_element(By.ID, "selHipoteseLegal")
    for option in select_element.find_elements(By.TAG_NAME, 'option'):
        if option.text == "Outras Hipóteses (Art. 55, III da Instrução Normativa nº 008/2017)":
            option.click()
            break

    browser.find_element(By.ID, "btnSalvar").click()
    time.sleep(3)
    browser.switch_to.window(browser.window_handles[-1])
    #WebDriverWait(browser, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "[title='ementa']")))

    iframe = browser.find_element(By.CSS_SELECTOR, "[title='ementa']")
#    browser.execute_script("arguments[0].click();", iframe)
    browser.switch_to.frame(iframe)
    browser.execute_script("document.body.innerHTML = '';")
    time.sleep(1)
    browser.switch_to.default_content()

    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Preâmbulo']")
#    browser.execute_script("arguments[0].click();", iframe)
    browser.switch_to.frame(iframe)
    browser.execute_script("document.body.innerHTML = '';")
    time.sleep(1)
    browser.switch_to.default_content()
    
    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Corpo do Texto']")
#    browser.execute_script("arguments[0].click();", iframe)
    browser.switch_to.frame(iframe)
    html_certo = json.dumps(html_content)

    browser.execute_script(f"document.body.innerHTML = {html_certo};")

    time.sleep(1)
    browser.switch_to.default_content()
    
    iframe = browser.find_element(By.CSS_SELECTOR, "[title='Nome do titular']")
#    browser.execute_script("arguments[0].click();", iframe)
    browser.switch_to.frame(iframe)
    browser.execute_script("document.body.innerHTML = '';")
    time.sleep(1)
    browser.switch_to.default_content()
    
    
    while browser.find_element(By.CSS_SELECTOR, "[title='Salvar (Ctrl+Alt+S)']").get_attribute("aria-disabled") == "false":
        browser.execute_script("arguments[0].click();", browser.find_element(By.CSS_SELECTOR, "[title='Salvar (Ctrl+Alt+S)']"))
        time.sleep(2)