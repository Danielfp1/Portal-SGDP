import re
import os
import json
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from app.utils.selenium_utils import switch_to_frame
import time
from app.utils.sei_utils import realizar_login, buscar_processo, trocar_unidade, verificar_por_aviso

TARGET_PATTERNS = ['Despacho do Gabinete Nº Manual']
UNIT_SIGLA = 'SEDUC/SUAP-06631'

def abrir_arvore(driver):
    """
    Função que expande a árvore do SEI utilizando JavaScript para contornar
    problemas de visibilidade inicial do elemento.
    """
    try:
        # Garante que estamos no frame da árvore
        driver.switch_to.default_content()
        # O helper switch_to_frame deve estar definido no seu projeto
        # Caso não esteja, use: driver.switch_to.frame("ifrArvore")
        switch_to_frame(driver, (By.NAME, "ifrArvore"))

        # 2. Localiza o botão "Abrir todas as Pastas"
        # Usamos 'presence' pois o Selenium ignora elementos com width/height 0 ou ocultos por CSS no 'visibility'
        botao_expandir = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//*[@title='Abrir todas as Pastas']"))
        )

        # 3. Clique via JavaScript (Ignora restrições de visibilidade/interceptação do Selenium)
        driver.execute_script("arguments[0].click();", botao_expandir)
        
        # Pequena pausa para o DOM renderizar a expansão
        time.sleep(0.8)

    except Exception as e:
        # Log do erro para debug, mas mantém o 'pass' para não travar o processo principal
        print(f"Aviso: Não foi possível expandir a árvore automaticamente: {str(e)}")
        pass
    finally:
        # Sempre retorna ao conteúdo padrão para evitar erros em outras funções
        driver.switch_to.default_content()

def get_eventos_from_tree(driver):
    """Coleta os textos da árvore mantendo a ordem original do SEI."""
    if not _ir_para_frame_arvore(driver):
        return []
        
    # XPath focado em spans que parecem ser documentos (contêm parênteses com o ID SEI)
    xpath = "//span[contains(., '(') and contains(., ')')] | //a[contains(., '(')]"
    elements = driver.find_elements(By.XPATH, xpath)
    
    # Coletamos o texto bruto para manter a unicidade pelo ID SEI (ex: "Portaria... (75573596)")
    eventos = [el.text.strip() for el in elements if el.text.strip()]
    
    # Remove duplicatas mantendo a ordem (o último continua sendo o último)
    eventos_unicos = list(dict.fromkeys(eventos))
    
    print(f"Found {len(eventos_unicos)} unique tree elements.")
    return eventos_unicos

def _ir_para_frame_arvore(driver, timeout=10):
    """Switch to the SEI tree frame 'ifrArvore'."""
    driver.switch_to.default_content()
    try:
        WebDriverWait(driver, timeout).until(EC.frame_to_be_available_and_switch_to_it('ifrArvore'))
        print('Successfully switched to ifrArvore frame (by name)')
        return True
    except TimeoutException:
        try:
            WebDriverWait(driver, timeout).until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'ifrArvore')))
            print('Successfully switched to ifrArvore frame (by ID)')
            return True
        except TimeoutException:
            print('Failed to switch to ifrArvore frame')
            return False

def normalize_text(text):
    if text is None:
        return ''
    text = str(text).strip().lower()
    text = re.sub(r'\s+', ' ', text)
    return text

def encontrar_evento(eventos):
    """Busca o evento, começando pelo final da árvore (mais recente)."""
    print(f"Searching for the latest target event among {len(eventos)} items...")
    
    # O segredo está no reversed(): ele começa a busca pelo último documento da árvore
    for text in reversed(eventos):
        norm_text = normalize_text(text)
        
        # 1. Busca por padrões exatos (Prioridade)
        for pattern in TARGET_PATTERNS:
            if normalize_text(pattern) in norm_text:
                print(f"Latest pattern match found: {text}")
                return text
                
    print("No matching event found.")
    return None

def _extrair_numero_parenteses(texto):
    match = re.search(r'\((\d+)\)', texto)
    if match:
        return match.group(1)
    print(f"No number in parentheses in '{texto}'")
    return None

def _clicar_evento_na_arvore(driver, target_text):
    _ir_para_frame_arvore(driver)

    # Secondary fallback: a containing matching span
    xpath_a = f"//a[.//span[contains(normalize-space(.), '{target_text}')]]"
    try:
        a = driver.find_element(By.XPATH, xpath_a)
        driver.execute_script("arguments[0].click();", a)
        print("Clicked <a> containing matching span via JS")
        return
    except NoSuchElementException:
        print(f"Could not locate event with key '{target_text}'")
        raise

def extract_data_from_sei(driver, process_number):
    try:
        if not realizar_login(driver, exception=False):
            raise Exception('Login falhou no SEI. Verifique suas credenciais.')

        verificar_por_aviso(driver)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        eventos = get_eventos_from_tree(driver)

        evento = encontrar_evento(eventos)

        evento_numero = _extrair_numero_parenteses(evento)

        # # Find the "Despacho do Gabinete" document
        # document_elements = WebDriverWait(driver, 10).until(
        #     EC.presence_of_all_elements_located((By.XPATH, '//a[contains(@class, "infraArvoreNo")]'))
        # )

        document_elements = _clicar_evento_na_arvore(driver, evento)

        time.sleep(2)

        # Switch to document content frames (following the working pattern)
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)

        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)

        document_body = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '/html/body'))
        )
        document_text = document_body.text

        # Extract CPF using the same pattern as the working code
        cpf_pattern = r"CPF n[º°]\s*:?\s*(\d{3}\.\d{3}\.\d{3}\s*[-\.]\s*\d{2})"
        cpf_match = re.search(cpf_pattern, document_text, re.IGNORECASE)
        cpf_number = cpf_match.group(1).strip() if cpf_match else None

        if cpf_number:
            cpf_number = cpf_number.replace(" ", "")
            cpf_number = re.sub(r'(\d{3})\.(\d{3})\.(\d{3})[.\-](\d{2})', r'\1.\2.\3-\4', cpf_number)
            if not re.match(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', cpf_number):
                logging.warning(f"CPF format could not be normalized: {cpf_number}")
        else:
            raise Exception("CPF number not found in the document text.")

        driver.switch_to.default_content()
        return cpf_number

    except Exception as e:
        raise Exception(f'SEI extraction failed: {str(e)}')
    
def extract_data_from_sei(driver, process_number):
    try:


        if not realizar_login(driver, exception=False):
            raise Exception('Login falhou no SEI. Verifique suas credenciais.')
        
        trocar_unidade(driver, UNIT_SIGLA)

        verificar_por_aviso(driver)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        eventos = get_eventos_from_tree(driver)

        evento = encontrar_evento(eventos)

        evento_numero = _extrair_numero_parenteses(evento)

        _clicar_evento_na_arvore(driver, evento)

        time.sleep(2)

        # Switch to document content frames (following the working pattern)
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)

        document_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrVisualizacao"]'))
        )
        driver.switch_to.frame(document_iframe)

        document_body = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '/html/body'))
        )
        document_text = document_body.text

        # Extract CPF using the same pattern as the working code
        cpf_pattern = r"CPF n[º°]\s*:?\s*(\d{3}\.\d{3}\.\d{3}\s*[-\.]\s*\d{2})"
        cpf_match = re.search(cpf_pattern, document_text, re.IGNORECASE)
        cpf_number = cpf_match.group(1).strip() if cpf_match else None

        if cpf_number:
            cpf_number = cpf_number.replace(" ", "")
            cpf_number = re.sub(r'(\d{3})\.(\d{3})\.(\d{3})[.\-](\d{2})', r'\1.\2.\3-\4', cpf_number)
            if not re.match(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', cpf_number):
                logging.warning(f"CPF format could not be normalized: {cpf_number}")
        else:
            raise Exception("CPF number not found in the document text.")

        driver.switch_to.default_content()
        return cpf_number

    except Exception as e:
        raise Exception(f'SEI extraction failed: {str(e)}')