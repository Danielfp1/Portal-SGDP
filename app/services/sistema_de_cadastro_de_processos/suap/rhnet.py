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
from app.utils.expresso_utils import clear, send_keys, click
from app.utils.selenium_utils import click_on_invisible_element

from selenium import webdriver
from app.config.socketio import socketio

from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo

def _ja_logado_no_rhnet(driver) -> bool:
    """
    Verifica se o driver já está com o RHNet aberto (possui os frames 'menu' e 'principal').
    """
    try:
        driver.switch_to.default_content()
        frames_menu = driver.find_elements(By.NAME, "menu")
        frames_principal = driver.find_elements(By.NAME, "principal")
        return len(frames_menu) > 0 and len(frames_principal) > 0
    except Exception:
        return False


def _ja_logado_no_expresso(driver) -> bool:
    """
    Verifica se o driver já está autenticado no portal Expresso (onde aparece o card 'RHNet' ou 'Sistema de Frequência').
    """
    try:
        driver.switch_to.default_content()
        return len(
            driver.find_elements(
                By.XPATH,
                '//*[text()="RHNet" or text()="Sistema de Frequência"]',
            )
        ) > 0
    except Exception:
        return False


def navigate_to_consultar_ficha_financeira(driver):
    """Navigate to the 'Consultar Ficha Financeira' page"""
    try:
        time.sleep(1)
        driver.switch_to.default_content()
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

def extract_vinculo_number(driver, vinculo):
    """Select the vinculo in the dropdown by its ID and return that ID (the vinculo number)."""
    try:
        # 1. Extrai o ID do vínculo que queremos (ex: 243756) do parâmetro 'vinculo'
        target_id_match = re.search(r'\[(\d+)\]', vinculo)
        if not target_id_match:
            logging.error(f"Não foi possível extrair o ID do parâmetro vinculo: {vinculo}")
            return None
        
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
            return None

        time.sleep(2)

        return target_id

    except Exception as e:
        logging.error(f"Erro ao selecionar o vínculo no RHnet: {e}")
        return None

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

def voltar_e_limpar_ficha_financeira(driver) -> bool:
    """
    A partir do 2º processo do lote no RHNet, clica em 'btCancelar' e em seguida em 'btLimpar'
    no frame 'principal' para voltar diretamente à tela de preenchimento de CPF/Vínculo.
    """
    try:
        driver.switch_to.default_content()
        driver.switch_to.frame("principal")

        # Se estiver na tela de detalhamento da ficha financeira, clica em btCancelar
        botoes_cancelar = driver.find_elements(By.NAME, "btCancelar")
        if botoes_cancelar:
            btn_cancelar = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.NAME, "btCancelar"))
            )
            btn_cancelar.click()
            time.sleep(1)

        # Na tela de consulta, clica em btLimpar para limpar o formulário para o próximo CPF
        botoes_limpar = driver.find_elements(By.NAME, "btLimpar")
        if botoes_limpar:
            btn_limpar = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.NAME, "btLimpar"))
            )
            btn_limpar.click()
            time.sleep(1)

        # Confirma que o campo de Órgão/CPF está presente na tela
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, '/html/body/form/center[1]/table/tbody/tr[1]/td[2]/input[2]')
            )
        )
        return True
    except Exception as e:
        logging.warning(f"Não foi possível voltar via btCancelar/btLimpar ({e}), navegando pelo menu...")
        return navigate_to_consultar_ficha_financeira(driver)


def _alternar_para_aba_rhnet(driver):
    """
    Garante que o driver possua uma 2ª aba dedicada ao RHNet e alterna o foco para ela,
    preservando a 1ª aba (`window_handles[0]`) exclusiva para o SEI.
    """
    handles = driver.window_handles
    if len(handles) < 2:
        driver.switch_to.window(handles[0])
        driver.execute_script("window.open('about:blank', '_blank');")
        WebDriverWait(driver, 10).until(lambda d: len(d.window_handles) >= 2)
        handles = driver.window_handles

    # Verifica se alguma das abas (a partir da 2ª) já está com o RHNet (frames 'menu' e 'principal')
    for h in handles[1:]:
        driver.switch_to.window(h)
        if _ja_logado_no_rhnet(driver):
            return

    # Caso contrário, foca na 2ª aba (ou última aba aberta)
    driver.switch_to.window(handles[-1])


def automate_RHnet(cpf_number, vinculo, driver=None):
    """Automates RHnet, downloads files to a temp dir, and returns its path."""

    temp_dir_path = None
    
    try:
        # Alterna para a Aba 2 (dedicada ao RHNet), mantendo a Aba 1 intacta no SEI
        _alternar_para_aba_rhnet(driver)

        # 1º processo do lote: realiza login no Expresso, entra no RHNet e navega até Consultar Ficha Financeira -> Servidor
        if not _ja_logado_no_rhnet(driver):
            if not _ja_logado_no_expresso(driver):
                if not realizar_login(driver, exception=False, socket=False):
                # if not realizar_login_portal_antigo(driver, exception=False, socket=False):
                    raise Exception("LOGIN_FAILED: Credenciais do RHNet (Expresso) inválidas.")

            abas_antes = set(driver.window_handles)
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            time.sleep(1)

            # Caso o clique em RHNet abra uma nova aba extra, fecha a aba intermediária do portal Expresso e fica na do RHNet
            abas_novas = [h for h in driver.window_handles if h not in abas_antes]
            if abas_novas:
                aba_rhnet = abas_novas[-1]
                aba_sei = driver.window_handles[0]
                for h in list(driver.window_handles):
                    if h not in (aba_sei, aba_rhnet):
                        try:
                            driver.switch_to.window(h)
                            driver.close()
                        except Exception:
                            pass
                driver.switch_to.window(aba_rhnet)

            if not navigate_to_consultar_ficha_financeira(driver):
                logging.error("Navigation to 'Consultar Ficha Financeira' failed.")
                return None, None, None
        else:
            # 2º processo em diante: apenas clica em btCancelar e btLimpar para voltar à tela de CPF/Vínculo
            if not voltar_e_limpar_ficha_financeira(driver):
                logging.error("Failed to reset 'Consultar Ficha Financeira' screen.")
                return None, None, None

        success, next_index = fill_form_and_select_option(driver, cpf_number)
        if not success:
            logging.error("Form filling and option selection failed.")
            # Só tenta de novo se ainda houver outra opção no dropdown
            if next_index is not None:
                success, next_index = fill_form_and_select_option(driver, cpf_number, option_index=next_index)
            if not success:
                logging.error("Failed to select a valid option after retry.")
                return None, None, None

        person_name = extract_person_info(driver)
        if not person_name:
            logging.error("Failed to extract person's name.")
            return None, None, None

        vinculo_number = extract_vinculo_number(driver, vinculo)
        if not vinculo_number:
            logging.error("Failed to select the vinculo.")
            return None, None, None

        # Às vezes o RHNet já mostra a lista com o Detalhar depois de escolher o vínculo, sem o Consultar: aí segue direto.
        # Sem Detalhar, a tela não é a da ficha: para antes de imprimir outra coisa como ficha financeira
        click_consultar_button(driver)
        click_checkboxes(driver)
        if not click_detalhar_button(driver):
            return None, None, None

        # Pasta temporária só desta execução, para a ficha de um servidor não se misturar com a de outro
        temp_dir_path = tempfile.mkdtemp()

        if not save_document_pages(driver, temp_dir_path):
            logging.error("Failed to save Ficha Financeira pages.")
            shutil.rmtree(temp_dir_path, ignore_errors=True)
            return None, None, None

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

        return None, None, None
    finally:
        print("End RHNet exec")

    return person_name, vinculo_number, temp_dir_path

def click_consultar_button(driver):
    """Click the 'Consultar' button. Devolve False se o clique falhar (a tela pode já estar na lista com o Detalhar)"""
    try:
        consultar_button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '/html/body/form/center[2]/input[1]')))
        consultar_button.click()
        return True
    except TimeoutException:
        logging.warning("Consultar button not found or not clickable")
    except Exception as e:
        logging.error(f"Error clicking 'Consultar' button: {e}")
    return False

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
    """Click the 'Detalhar' button. Devolve False se o clique falhar"""
    try:
        detalhar_button = WebDriverWait(driver, 30).until(EC.element_to_be_clickable((By.XPATH, '/html/body/form/center[3]/input[2]')))
        detalhar_button.click()
        time.sleep(2)
        return True
    except Exception as e:
        logging.error(f"Error clicking 'Detalhar' button: {e}")
        return False