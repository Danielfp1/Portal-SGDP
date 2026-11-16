import os
import re
import time
import logging
import base64
import tempfile
import shutil

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
from app.utils.expresso_utils import clear, realizar_login_portal_antigo, send_keys, click
from app.utils.rhnet_utils import acessar_rhnet
from app.utils.selenium_utils import click_on_invisible_element

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from app.config.socketio import socketio
import datetime
from app.services.sistema_de_documentos_sei.sgdp.bot_mdl import realizar_login_portal_antigo

def automate_RHnet(cpf_number, driver=None, periodo=None, download_folder=None):
    """Automates RHnet, downloads files to a temp dir, and returns its path."""
    # 1. INITIALIZE VARIABLES HERE to prevent UnboundLocalError
    download_folder_extracted = None
    filename = None
    ano_ini = None
    ano_fim = None
    
    try:
        if not realizar_login_rhn(driver):
        # if not realizar_login_portal_antigo(driver):
            logging.error("Login to RHnet failed.")
            # CORREÇÃO: 4 Nones
            return None, None, None, None
        
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        
        time.sleep(1)

        if not navigate_to_consultar_ficha_financeira(driver):
            logging.error("Navigation to 'Consultar Ficha Financeira' failed.")
            # CORREÇÃO: 4 Nones
            return None, None, None, None
            
        download_folder_extracted, filename, ano_ini, ano_fim = fill_form_and_select_option(driver, cpf_number, periodo=periodo, download_folder=download_folder)
        
        if not download_folder_extracted:
            logging.error("Form filling and option selection failed.")
            # CORREÇÃO: 4 Nones
            return None, None, None, None
        
        # if not save_document_pages(driver, download_folder):
        #     logging.error("Failed to save Ficha Financeira pages.")
        #     return None, None, None, None

    except Exception as e:
        logging.error(f"An unexpected error occurred during RHnet automation: {e}")
        if download_folder_extracted and os.path.exists(download_folder_extracted):
            shutil.rmtree(download_folder_extracted)
            logging.info(f"Cleaned up temp directory {download_folder_extracted} after unexpected error.")
        
        # CORREÇÃO: 4 Nones
        return None, None, None, None
        
    finally:
        print("End RHNet exec")
        
    # RETORNO FINAL: Garantindo que as 4 variáveis sejam retornadas no sucesso
    return download_folder_extracted, filename, ano_ini, ano_fim

def realizar_login_rhn(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    time.sleep(2)

    # Verifica se já estava logado
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    usuario = os.getenv("usuario_Expresso")
    senha = os.getenv("senha_Expresso")

    # Envia o usuário
    clear(driver, (By.ID, "usernameUserInput"))
    send_keys(driver, (By.ID, "usernameUserInput"), usuario)

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), senha)

    # Clica no botão de login
    click(driver, (By.ID, "sign-in-button"))

    WebDriverWait(driver, 30).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))))

    if len(driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')) > 0:
        # Encontra o container de texto rolável e rola até o final (scrollTop = scrollHeight)
        try:
            driver.execute_script("""
                const scrollableDiv = document.querySelector('.texto-termos');
                if (scrollableDiv) {
                    scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                }
            """)
            time.sleep(1) # Pequena pausa para garantir que o evento de scroll seja processado
        except Exception as e:
            print(f"Erro ao rolar os termos de uso: {e}")

        # Clica no botão de acordo
        click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

    # Verifica se o login foi realizado com sucesso
    WebDriverWait(driver, 15).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e a senha e tente novamente."]'))))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def navigate_to_consultar_ficha_financeira(driver):
    """Navigate to the 'Consultar Ficha Financeira' page"""
    try:
        time.sleep(2)
        driver.switch_to.frame("menu")
        processamento_button = WebDriverWait(driver, 30).until(EC.visibility_of_element_located((By.XPATH, '/html/body/div[2]/div[3]')))
        action = ActionChains(driver)
        action.move_to_element(processamento_button).perform()
        processamento_button.click()
        driver.switch_to.default_content()
        driver.switch_to.frame("principal")
        consultar_button = WebDriverWait(driver, 30).until(EC.visibility_of_element_located((By.XPATH, '//div[contains(text(), "Consultar Ficha Financeira")]')))
        action.move_to_element(consultar_button).perform()
        consultar_button.click()
        servidor_button = WebDriverWait(driver, 30).until(EC.visibility_of_element_located((By.XPATH, '//div[text()="Ficha Financeira Anual Completa"]')))
        action.move_to_element(servidor_button).perform()
        servidor_button.click()
    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def fill_form_and_select_option(driver, cpf_number, periodo, download_folder):
    """Fill the form and select an option from the dropdown"""

    anos = re.findall(r'\d{4}', str(periodo))
    
    if anos:
        # Converte para inteiro para encontrar min e max com precisão
        anos_int = [int(a) for a in anos]
        data_ini_value = str(min(anos_int))
        data_fim_value = str(max(anos_int))
    else:
        # Fallback caso a string venha vazia ou sem anos válidos
        data_ini_value = "1900"
        data_fim_value = str(datetime.now().year)

    send_keys(driver, (By.NAME, "frCadastro:txtCpf"), cpf_number) # Não foi possível utilizar send_keys aqui por algum motivo estranho do sistema
    click(driver, (By.XPATH, "//*[text()='Consultar CPF']"))

    if not click(driver, (By.XPATH, '//tbody[@id="frCadastro:tbpessoasFisicas_data"]/tr'), exception=False):
        # 2. RETURN 4 NONEs instead of a single False
        return None, None, None, None

    # =========================================================================
    # 1. Dá um tempo para o modal fechar e o AJAX reconstruir a página principal
    # =========================================================================
    time.sleep(2)

    # Se houver troca de frames (como você tentou no seu except), ative a linha abaixo:
    # driver.switch_to.default_content() 
    # driver.switch_to.frame("principal")

    # =========================================================================
    # 2. Preenchimento 100% via JavaScript (Evita o StaleElementReferenceException)
    # Aqui, o JS procura o elemento e preenche imediatamente. O Python não guarda referências.
    # =========================================================================
    try:
        driver.execute_script(f"""
            var element = document.getElementsByName('frCadastro:anoIni')[0];
            if (element) {{
                element.value = '{data_ini_value}';
                element.dispatchEvent(new Event('input', {{ bubbles: true }}));
                element.dispatchEvent(new Event('change', {{ bubbles: true }}));
            }} else {{
                console.error("Campo anoIni não encontrado");
            }}
        """)

        driver.execute_script(f"""
            var element = document.getElementsByName('frCadastro:anoFim')[0];
            if (element) {{
                element.value = '{data_fim_value}';
                element.dispatchEvent(new Event('input', {{ bubbles: true }}));
                element.dispatchEvent(new Event('change', {{ bubbles: true }}));
            }} else {{
                console.error("Campo anoFim não encontrado");
            }}
        """)
        
    except Exception as e:
        logging.error(f"Erro ao injetar valores de ano via JavaScript: {e}")
        return None, None, None, None

    # Pausa rápida para o sistema reconhecer os inputs antes de clicar em Gerar
    time.sleep(1)

    click(driver, (By.XPATH, "//*[text()='Gerar Relatório']"))

    while True:
        time.sleep(1)
        files = [f for f in os.listdir(download_folder) if f.endswith(".pdf")]
        
        if len(files) == 1:
            break
        
        elif len(files) > 1:
            for f in files:
                os.remove(os.path.join(download_folder, f))
            click(driver, (By.XPATH, "//*[text()='Gerar Relatório']"))
            
        elif len(driver.find_elements(By.XPATH, "//*[text()='* Adicione um ou mais cpfs válidos a LISTA DE CPFs!']")) > 0:
            # 3. RETURN 4 NONEs instead of a single False
            return None, None, None, None

    filename = f"ficha_financeira_anual_{cpf_number}_{data_ini_value}_{data_fim_value}.pdf"
    old_path = os.path.join(download_folder, files[0])
    new_path = os.path.join(download_folder, filename)
    
    os.rename(old_path, new_path)
    
    if os.path.exists(new_path):
        logging.info(f"Arquivo renomeado para: {new_path}")
        return new_path, filename, data_ini_value, data_fim_value
        
    # Safety fallback if rename fails
    return None, None, None, None
    
def save_document_pages(driver, download_dir):
    """Saves each document page as a PDF to the specified directory."""

    for page_number in range(1, 4):
        try:
            time.sleep(0.5)
            result = driver.execute_cdp_cmd('Page.printToPDF', {})
            pdf_data = base64.b64decode(result['data'])
            
            file_name = f'ficha_financeira_{page_number}.pdf'
            file_path = os.path.join(download_dir, file_name)
            
            os.makedirs(download_dir, exist_ok=True)
            time.sleep(0.5)
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"Arquivo antigo {file_name} removido.")

            with open(file_path, 'wb') as f:
                f.write(pdf_data)
            
        except Exception as e:
            logging.error(f"Failed to save page {page_number} using CDP: {e}")
            return False 

        if page_number < 3:
            try:
                recuar_button_xpath = '/html/body/form/center[3]/input[1]'
                recuar_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, recuar_button_xpath))
                )
                old_element_reference = driver.find_element(By.TAG_NAME, 'html')
                recuar_button.click()

                WebDriverWait(driver, 10).until(EC.staleness_of(old_element_reference))
                time.sleep(1)
            
            except Exception as e:
                logging.error(f"Failed to click 'Recuar' button to navigate to page {page_number + 1}: {e}")
                return False
    
    return True 