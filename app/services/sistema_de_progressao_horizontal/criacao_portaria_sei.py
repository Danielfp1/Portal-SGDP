# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.common.keys import Keys
# import os
# import time
# from bs4 import BeautifulSoup

# def set_ckeditor_content(driver, editor_element, html_content):
#     js_script = """
#         var editor = arguments[0].ckeditorInstance;
#         if (editor) {
#             editor.setData(arguments[1]);
#             console.log('CKEditor content set successfully');
#         } else {
#             console.error('CKEditor instance not found');
#         }
#     """
#     driver.execute_script(js_script, editor_element, html_content)

# def enviar_portaria(processoSEI, numeroPortaria):
#     caminho_arquivo = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')

#     with open(caminho_arquivo, "r", encoding="utf-8") as file:
#         soup = BeautifulSoup(file.read(), 'html.parser')
#         for script in soup(["script", "style"]):
#             script.decompose()
#         html_content = soup.body.decode_contents()

#     browser = webdriver.Chrome()
#     browser.implicitly_wait(10)
#     browser.maximize_window()
#     browser.get('https://sei.go.gov.br')
    
#     browser.find_element(By.ID, 'txtUsuario').send_keys(os.getenv('ACESSO_RHNET'))
#     browser.find_element(By.ID, 'pwdSenha').send_keys(os.getenv('SENHA_RHNET'))
#     select_element = browser.find_element(By.ID, 'selOrgao')
#     for option in select_element.find_elements(By.TAG_NAME, 'option'):
#         if option.text == 'SEDUC':
#             option.click()
#             break
#     browser.find_element(By.ID, 'sbmAcessar').click()

#     browser.execute_script("arguments[0].click()", browser.find_element(By.ID, 'lnkInfraUnidade'))
#     browser.execute_script("arguments[0].click()", browser.find_element(By.XPATH, "//*[text()='SEDUC/SGDP-15916']"))
#     browser.find_element(By.ID, 'txtPesquisaRapida').clear()
#     browser.find_element(By.ID, 'txtPesquisaRapida').send_keys(processoSEI)
#     browser.execute_script("document.getElementById('frmProtocoloPesquisaRapida').submit();")
    
#     browser.switch_to.frame("ifrConteudoVisualizacao")
#     browser.execute_script("arguments[0].click()", browser.find_element(By.CSS_SELECTOR, "[title='Incluir Documento']"))
#     browser.switch_to.frame("ifrVisualizacao")
#     browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, "//*[text()='Portaria']"))

#     browser.find_element(By.ID, "txtNumero").send_keys(numeroPortaria)
#     browser.find_element(By.ID, "txtNomeArvore").send_keys(" - SEDUC")
#     browser.find_element(By.ID, "lblRestrito").click()
    
#     dropdown = WebDriverWait(browser, 10).until(
#         EC.element_to_be_clickable((By.ID, "selHipoteseLegal"))
#     )
#     dropdown.click()
#     option_text = "Outras Hipóteses (Art. 55, III da Instrução Normativa nº 008/2017)"
#     option = WebDriverWait(browser, 10).until(
#         EC.element_to_be_clickable((By.XPATH, f"//select[@id='selHipoteseLegal']/option[text()='{option_text}']"))
#     )
#     option.click()
#     browser.find_element(By.ID, "btnSalvar").click()
#     time.sleep(3)

#     if len(browser.window_handles) > 1:
#         browser.switch_to.window(browser.window_handles[-1])

#     elemento_ementa = browser.find_element(By.CSS_SELECTOR, "[aria-label='ementa']")
#     elemento_ementa.click()
#     elemento_ementa.send_keys(Keys.CONTROL, 'a')
#     elemento_ementa.send_keys(Keys.DELETE)

#     elemento_preambulo = browser.find_element(By.CSS_SELECTOR, "[aria-label='Preâmbulo']")
#     elemento_preambulo.click()
#     elemento_preambulo.send_keys(Keys.CONTROL, 'a')
#     elemento_preambulo.send_keys(Keys.DELETE)

#     elemento_corpo = WebDriverWait(browser, 20).until(
#         EC.presence_of_element_located((By.CSS_SELECTOR, "[aria-label='Corpo do Texto']"))
#     )

#     WebDriverWait(browser, 30).until(
#         lambda driver: driver.execute_script("""
#             var editor = arguments[0].ckeditorInstance;
#             return editor && editor.model && editor.model.document && editor.model.document.getRoot('$root');
#         """, elemento_corpo)
#     )

#     set_ckeditor_content(browser, elemento_corpo, html_content)

#     time.sleep(1)
#     elemento_titular = browser.find_element(By.CSS_SELECTOR, "[aria-label='Nome do titular']")
#     elemento_titular.click()
#     elemento_titular.send_keys(Keys.CONTROL, 'a')
#     elemento_titular.send_keys(Keys.DELETE)
    
#     WebDriverWait(browser, 10).until(
#         EC.element_to_be_clickable((By.CSS_SELECTOR, ".salvar__buttonview"))
#     ).click()

import os
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import time
import json
from selenium.common.exceptions import TimeoutException

def enviar_portaria(processoSEI, numeroPortaria, html_path=None):
    # # Default HTML path if not provided
    if html_path is None:
        html_path = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')

    # Read and clean HTML
    with open(html_path, 'r', encoding='utf-8') as file:
        soup = BeautifulSoup(file.read(), 'html.parser')
        for script in soup.find_all('script'):
            script.decompose()
        html_content = str(soup.body)

    # Initialize Selenium WebDriver
    browser = webdriver.Chrome()
    browser.implicitly_wait(10)
    browser.maximize_window()
    browser.get('https://sei.go.gov.br')

    # Login
    browser.find_element(By.ID, 'txtUsuario').send_keys(os.getenv('ACESSO_RHNET'))
    browser.find_element(By.ID, 'pwdSenha').send_keys(os.getenv('SENHA_RHNET'))
    select_element = browser.find_element(By.ID, 'selOrgao')
    for option in select_element.find_elements(By.TAG_NAME, 'option'):
        if option.text == 'SEDUC':
            option.click()
            break
    browser.find_element(By.ID, 'sbmAcessar').click()

    # Navigate to the correct unit and process
    browser.execute_script("arguments[0].click()", browser.find_element(By.ID, 'lnkInfraUnidade'))
    browser.execute_script("arguments[0].click()", browser.find_element(By.XPATH, "//*[text()='SEDUC/SGDP-15916']"))
    browser.find_element(By.ID, 'txtPesquisaRapida').clear()
    browser.find_element(By.ID, 'txtPesquisaRapida').send_keys(processoSEI)
    browser.execute_script("document.getElementById('frmProtocoloPesquisaRapida').submit();")

    # Switch frames and add a new document
    browser.switch_to.frame("ifrConteudoVisualizacao")
    browser.execute_script("arguments[0].click()", browser.find_element(By.CSS_SELECTOR, "[title='Incluir Documento']"))
    browser.switch_to.frame("ifrVisualizacao")
    browser.execute_script("arguments[0].click();", browser.find_element(By.XPATH, "//*[text()='Portaria']"))

    # Fill in document details
    browser.find_element(By.ID, "txtNumero").send_keys(numeroPortaria)
    browser.find_element(By.ID, "txtNomeArvore").send_keys(" - SEDUC")
    browser.find_element(By.ID, "lblRestrito").click()

    dropdown = WebDriverWait(browser, 10).until(
        EC.element_to_be_clickable((By.ID, "selHipoteseLegal"))
    )
    dropdown.click()
    option_text = "Outras Hipóteses (Art. 55, III da Instrução Normativa nº 008/2017)"
    option = WebDriverWait(browser, 10).until(
        EC.element_to_be_clickable((By.XPATH, f"//select[@id='selHipoteseLegal']/option[text()='{option_text}']"))
    )
    option.click()
    browser.find_element(By.ID, "btnSalvar").click()
    time.sleep(3)

    # Handle potential new window
    if len(browser.window_handles) > 1:
        browser.switch_to.window(browser.window_handles[-1])
        browser.maximize_window()
        
    url_teste = browser.current_url
    browser.close()
    browser.switch_to.window(browser.window_handles[0])
    # browser.new_window('tab')
    # browser.switch_to.window(browser.window_handles[-1])

    browser.get(url_teste)

    # Clear existing content in ementa and preambulo
    elemento_ementa = browser.find_element(By.CSS_SELECTOR, "[aria-label='ementa']")
    elemento_ementa.click()
    elemento_ementa.send_keys(Keys.CONTROL, 'a')
    elemento_ementa.send_keys(Keys.DELETE)

    elemento_preambulo = browser.find_element(By.CSS_SELECTOR, "[aria-label='Preâmbulo']")
    elemento_preambulo.click()
    elemento_preambulo.send_keys(Keys.CONTROL, 'a')
    elemento_preambulo.send_keys(Keys.DELETE)

    # Insert HTML content into CKEditor
    elemento_corpo = browser.find_element(By.CSS_SELECTOR, "[aria-label='Corpo do Texto']")
    elemento_corpo.click()
    elemento_corpo.send_keys(Keys.CONTROL, 'a')
    elemento_corpo.send_keys(Keys.DELETE)

    e_corpo = WebDriverWait(browser, 15).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "[aria-label='Corpo do Texto']"))
    )

    browser.execute_script("""
        arguments[0].scrollIntoView();
        arguments[0].focus();
        arguments[0].innerHTML = arguments[1];
        arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
    """, e_corpo, html_content)
    
    elemento_titular = browser.find_element(By.CSS_SELECTOR, "[aria-label='Nome do titular']")
    elemento_titular.click()
    elemento_titular.send_keys(Keys.CONTROL, 'a')
    elemento_titular.send_keys(Keys.DELETE)

    actions = ActionChains(browser)
    actions.move_to_element(elemento_titular)
    actions.key_down(Keys.CONTROL)
    actions.key_down(Keys.ALT)
    actions.send_keys('s')
    actions.key_up(Keys.ALT)
    actions.key_up(Keys.CONTROL)
    actions.perform()

    browser.get('https://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&acao_origem=protocolo_pesquisa_rapida&id_protocolo=76529760&infra_sistema=100000100&infra_unidade_atual=15916&infra_hash=92ea1b59942a78195fcdb27515127fc644196500c1aba7e9e43d536bb111b1b1')

    

    browser.quit()