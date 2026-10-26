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
from app.utils.expresso_utils import clear, send_keys, click
from app.utils.rhnet_utils import acessar_rhnet
from app.utils.selenium_utils import click_on_invisible_element
from PyPDF2 import PdfMerger
import glob

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from app.config.socketio import socketio
from flask import session

logging.getLogger('WDM').setLevel(logging.WARNING)

def navigate_to_consultar_ficha_financeira(driver):
    """Navigate to the 'Consultar Ficha Financeira' page"""
    try:
        # Updated XPath to find the element by the text "RHNet"
        # rhnet_xpath = "//h3[normalize-space()='RHNet']"

        # # Wait for it to be clickable
        # rhnet_link = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, rhnet_xpath)))
        # rhnet_link.click()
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
        servidor_button = WebDriverWait(driver, 30).until(EC.visibility_of_element_located((By.XPATH, '//div[text()="Servidor"]')))
        action.move_to_element(servidor_button).perform()
        servidor_button.click()
    except Exception as e:
        logging.error(f"Navigation failed: {e}")
        return False
    return True

def fill_form_and_select_option(driver, cpf_number, option_index=1):
    """Fill the form and select an option from the dropdown"""
    try:
        orgao_textbox = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[1]/td[2]/input[2]'))
        )
        orgao_textbox.clear()
        orgao_textbox.send_keys("309")
    except Exception as e:
        logging.error(f"Órgão textbox not found or visible: {e}")
        return False, option_index
    try:
        cpf_textbox = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[2]/td[2]/input[1]'))
        )
        cpf_textbox.clear()
        cpf_textbox.send_keys(cpf_number)
        time.sleep(1)
    except Exception as e:
        logging.error(f"CPF textbox error: {e}")
        return False, option_index
    while option_index is not None:
        try:
            dropdown_menu = WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[3]/td[2]/select'))
            )
            select = Select(dropdown_menu)
            options = select.options
            if option_index < len(options):
                option = options[option_index]
                try:
                    dropdown_menu = WebDriverWait(driver, 30).until(
                        EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[3]/td[2]/select'))
                    )
                    select = Select(dropdown_menu)
                    select.select_by_index(option_index)
                    time.sleep(1)
                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                    time.sleep(2)
                    cpf_textbox = driver.find_element(By.XPATH, '/html/body/form/center[1]/table/tbody/tr[2]/td[2]/input[1]')
                    if not cpf_textbox.get_attribute('value').strip():
                        if option_index == 1:
                            return False, 2
                        return False, None
                    return True, option_index
                except StaleElementReferenceException:
                    logging.warning("Stale element detected. Retrying...")
                    time.sleep(1)
                    continue
                except Exception as e:
                    logging.error(f"Error selecting option at index {option_index}: {e}")
                    return False, option_index + 1
            logging.warning("No valid options left in the dropdown menu.")
            return False, None
        except Exception as e:
            logging.error(f"Error during dropdown handling: {e}")
            return False, None

def extract_person_info(driver):
    """Extract the person's name from the field to the right of the CPF textbox"""
    try:
        person_name_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[2]/td[2]/input[2]'))
        )
        person_name = person_name_element.get_attribute('value').strip().upper()
        return person_name
    except Exception as e:
        logging.error(f"Person's name not found in the field to the right of the CPF textbox: {e}")
        return None

def extract_vinculo_year_cargo(driver, vinculo):
    """Extract vinculo number, year, and cargo by matching the specific vinculo ID from the dropdown."""
    try:
        # 1. Extrai o ID do vínculo que queremos (ex: 243756) do parâmetro 'vinculo'
        target_id_match = re.search(r'\[(\d+)\]', vinculo)
        if not target_id_match:
            logging.error(f"Não foi possível extrair o ID do parâmetro vinculo: {vinculo}")
            return None, None, None
        
        target_id = target_id_match.group(1)
        target_bracket = f"[{target_id}]"

        # 2. Localiza o dropdown
        second_dropdown_menu = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/form/center[1]/table/tbody/tr[4]/td[2]/select'))
        )
        select_second = Select(second_dropdown_menu)
        options = select_second.options
        
        # 3. Itera pelas opções para encontrar a que contém o ID correto
        found = False
        for option in options:
            if target_bracket in option.text:
                select_second.select_by_visible_text(option.text)
                found = True
                logging.info(f"Vínculo selecionado com sucesso: {option.text}")
                break
        
        if not found:
            logging.error(f"Vínculo com ID {target_bracket} não encontrado no dropdown do RHnet.")
            return None, None, None

        time.sleep(2)

        # 4. Extração dos dados da opção selecionada
        selected_option_text = select_second.first_selected_option.text
        
        # Extrair número do vínculo
        vinculo_match = re.search(r'\[(\d+)\]', selected_option_text)
        vinculo_number = vinculo_match.group(1) if vinculo_match else None
        
        # Extrair ano (da data de início)
        year_match = re.search(r'(\d{2}/\d{2}/(\d{4}))', selected_option_text)
        year = int(year_match.group(2)) if year_match else None
        
        # Extrair cargo
        cargo_match = re.search(r'\d{2}/\d{2}/\d{4} - (.*?(Administrativo|Professor|Analista|C\.|Técnico)[\s\S]*?)\s*\[', selected_option_text)
        cargo = cargo_match.group(1).strip() if cargo_match else None

        if not all([vinculo_number, year, cargo]):
            logging.error(f"Falha na extração parcial: Vínculo={vinculo_number}, Ano={year}, Cargo={cargo}")

        return vinculo_number, year, cargo

    except Exception as e:
        logging.error(f"Erro ao selecionar/extrair vínculo no RHnet: {e}")
        return None, None, None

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

def realizar_login_rhn(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    # Espera a página carregar: ou já está logado, ou aparece o campo de usuário
    WebDriverWait(driver, 10).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]')),
        EC.presence_of_element_located((By.ID, "usernameUserInput"))))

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
    click(driver, (By.XPATH, '//*[text()="Entrar"]'))

    # Espera o "Sistema de Frequência" aparecer após o login (ou a mensagem de falha)
    WebDriverWait(driver, 30).until(EC.any_of(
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

def automate_RHnet(cpf_number, vinculo, driver=None):
    """Automates RHnet, downloads files to a temp dir, and returns its path."""

    temp_dir_path = None
    
    try:
        if not realizar_login_rhn(driver, exception=False, socket=False):
            raise Exception("LOGIN_FAILED: Credenciais do RHNet (Expresso) inválidas.")
        
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
        
        time.sleep(1)

        if not navigate_to_consultar_ficha_financeira(driver):
            logging.error("Navigation to 'Consultar Ficha Financeira' failed.")
            return None, None, None, None, None
            
        success, next_index = fill_form_and_select_option(driver, cpf_number)
        if not success:
            logging.error("Form filling and option selection failed.")
            success, next_index = fill_form_and_select_option(driver, cpf_number, option_index=next_index)
            if not success:
                logging.error("Failed to select a valid option after retry.")
                return None, None, None, None, None

        person_name = extract_person_info(driver)
        if not person_name:
            logging.error("Failed to extract person's name.")
            return None, None, None, None, None
            
        vinculo_number, year, cargo = extract_vinculo_year_cargo(driver, vinculo)
        if not vinculo_number or not year or not cargo:
            logging.error("Failed to extract vinculo number, year, or cargo.")
            return None, None, None, None, None
        
        click_consultar_button(driver)
        click_checkboxes(driver)
        click_detalhar_button(driver)

        # Pasta temporária só desta execução, para a ficha de um servidor não se misturar com a de outro
        temp_dir_path = tempfile.mkdtemp()

        if not save_document_pages(driver, temp_dir_path):
            logging.error("Failed to save Ficha Financeira pages.")
            shutil.rmtree(temp_dir_path, ignore_errors=True)
            return None, None, None, None, None

    except Exception as e:
        error_msg = str(e)
        logging.error(f"An unexpected error occurred during RHnet automation: {error_msg}")
        
        if temp_dir_path and os.path.exists(temp_dir_path):
            shutil.rmtree(temp_dir_path, ignore_errors=True)
            logging.info(f"Cleaned up temp directory {temp_dir_path} after unexpected error.")
            
        # 3. CORREÇÃO: Se o erro for de login, repassa para a função principal
        # Em vez de retornar "None" silenciosamente.
        if "LOGIN_FAILED" in error_msg:
            raise e
            
        return None, None, None, None, None
    finally:
        print("End RHNet exec")
            
    return person_name, vinculo_number, year, cargo, temp_dir_path

def click_consultar_button(driver):
    """Click the 'Consultar' button"""
    try:
        consultar_button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '/html/body/form/center[2]/input[1]')))
        consultar_button.click()
    except TimeoutException:
        logging.warning("Consultar button not found or not clickable")
    except Exception as e:
        logging.error(f"Error clicking 'Consultar' button: {e}")

def click_checkboxes(driver):
    """Click the checkboxes for the document pages"""
    checkbox_names = ["selReg1", "selReg2", "selReg3"]
    for name in checkbox_names:
        try:
            checkbox = WebDriverWait(driver, 30).until(EC.element_to_be_clickable((By.NAME, name)))
            checkbox.click()
        except Exception as e:
            logging.error(f"Checkbox '{name}' click failed: {e}")

def click_detalhar_button(driver):
    """Click the 'Detalhar' button"""
    try:
        detalhar_button = WebDriverWait(driver, 30).until(EC.element_to_be_clickable((By.XPATH, '/html/body/form/center[3]/input[2]')))
        detalhar_button.click()
        time.sleep(2)
    except Exception as e:
        logging.error(f"Error clicking 'Detalhar' button: {e}")

# Ficha Financeira
def ensure_file_saved(filepath, timeout=10):
    """Ensure the file is saved and not empty"""
    elapsed_time = 0
    while elapsed_time < timeout:
        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            return True
        time.sleep(1)
        elapsed_time += 1
    return False