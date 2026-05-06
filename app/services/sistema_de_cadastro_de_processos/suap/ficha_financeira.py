import glob
import os
import logging
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException, TimeoutException
from PyPDF2 import PdfMerger
import base64
from datetime import datetime
from app.config.requests import requests_session
from flask import session

# Constants
MAX_RETRIES = 3
RETRY_DELAY = 2
DOCUMENT_TREE_REFRESH_DELAY = 10

temp_dir_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Cadastro de Processos\pdf_temp"

def ensure_file_saved(filepath, timeout=10):
    """Ensure the file is saved and not empty"""
    elapsed_time = 0
    while elapsed_time < timeout:
        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            return True
        time.sleep(1)
        elapsed_time += 1
    return False

def merge_pdfs():
    """
    Merges PDFs found in a temp directory and saves the result there.
    Returns the path to the combined PDF.
    """
    temp_dir_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Cadastro de Processos\pdf_temp"

    pdf_files = glob.glob(os.path.join(temp_dir_path, "ficha_financeira_*.pdf"))

    existing_combined_file = os.path.join(temp_dir_path, "ficha_financeira_combined.pdf")

    if os.path.exists(existing_combined_file):
        os.remove(existing_combined_file)
        print(f"Arquivo antigo ficha_financeira_combined.pdf removido.")

    if not pdf_files:
        logging.error(f"No Ficha Financeira PDF files found in {temp_dir_path}")
        return None
    
    pdf_files.sort()
    
    combined_pdf_path = os.path.join(temp_dir_path, "ficha_financeira_combined.pdf")

    merger = PdfMerger()
    try:
        for pdf in pdf_files:
            if ensure_file_saved(pdf):
                merger.append(pdf)
            else:
                logging.warning(f"Could not validate file, skipping: {pdf}")
        
        if len(merger.pages) > 0:
            merger.write(combined_pdf_path)
            logging.info("Ficha Financeira salva.")
            return combined_pdf_path
        else:
            logging.error("No valid pages were merged.")
            return None

    except Exception as e:
        logging.error(f"PDF merge failed: {str(e)}")
        return None
    finally:
        merger.close()

def switch_frame(driver, xpath, reset_to_default=True):
    """Switch to a specific frame with improved handling"""
    if reset_to_default:
        driver.switch_to.default_content()
    try:
        frame_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        driver.switch_to.frame(frame_element)
        time.sleep(0.5)
        return True
    except TimeoutException:
        logging.error(f"Timeout: Could not find frame with XPath {xpath}")
    except NoSuchElementException:
        logging.error(f"Frame with XPath {xpath} not found")
    return False

def click_element(driver, xpath):
    """Click an element with retries"""
    for attempt in range(MAX_RETRIES):
        try:
            element = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath)))
            element.click()
            return True
        except (NoSuchElementException, TimeoutException, StaleElementReferenceException) as e:
            logging.error(f"Attempt {attempt+1} failed to click element with XPath {xpath}: {str(e)}")
            if attempt == MAX_RETRIES - 1:
                logging.error(f"Failed to click element with XPath {xpath} after maximum retries")
            time.sleep(RETRY_DELAY)
    return False

def send_keys_to_element(driver, xpath, keys):
    """Send keys to an element with retries"""
    for attempt in range(MAX_RETRIES):
        try:
            element = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath)))
            element.clear()
            element.send_keys(keys)
            return True
        except (NoSuchElementException, TimeoutException, StaleElementReferenceException) as e:
            logging.error(f"Attempt {attempt+1} failed to send keys to element with XPath {xpath}: {str(e)}")
            if attempt == MAX_RETRIES - 1:
                logging.error(f"Failed to send keys to element with XPath {xpath} after maximum retries")
            time.sleep(RETRY_DELAY)
    return False

def select_dropdown_option(driver, xpath, option_text):
    """Select an option from a dropdown with retries"""
    for attempt in range(MAX_RETRIES):
        try:
            dropdown_element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, xpath)))
            select = Select(dropdown_element)
            select.select_by_visible_text(option_text)
            return True
        except (NoSuchElementException, TimeoutException, StaleElementReferenceException) as e:
            logging.error(f"Attempt {attempt+1} failed to select option '{option_text}' from dropdown with XPath {xpath}: {str(e)}")
            if attempt == MAX_RETRIES - 1:
                logging.error(f"Failed to select option '{option_text}' from dropdown with XPath {xpath} after maximum retries")
            time.sleep(RETRY_DELAY)
    return False

def verify_ficha_in_tree(driver):
    """Verify if Ficha exists in tree using Edital.py's logic"""
    try:
        if not switch_frame(driver, '//*[@id="ifrArvore"]'):
            return False
            
        document_elements = WebDriverWait(driver, 30).until(
            EC.presence_of_all_elements_located((By.XPATH, '//a[contains(@class, "infraArvoreNo")]')))
        
        target_text = "Ficha Financeira"
        matching_elements = [element for element in document_elements if target_text in element.text]
        
        return len(matching_elements) > 0
    except Exception as e:
        logging.error(f"Verification failed: {str(e)}")
        return False
    finally:
        driver.switch_to.default_content()

def upload_Ficha_Financeira(driver, current_date, combined_pdf_path, process_number, idUnidade, bloco_interno, bloco_assinatura):
    """Main upload function with aligned verification logic"""

    try:
        # Monta a string em base 64 a partir do arquivo 
        with open(combined_pdf_path, "rb") as f:
            file_content = f.read()
        base64_string = base64.b64encode(file_content).decode("utf-8")

        payload={
            "IdUnidade": idUnidade,
            "Documento": {
                "Tipo": "R",
                "IdProcedimento": process_number,
                "IdSerie": "933",
                "NomeArvore": "",
                "Data": datetime.now().strftime("%d/%m/%Y"),
                "Descricao": "Documento inserido via API",
                "NivelAcesso": 0,
                "IdHipoteseLegal": "",
                "Remetente": {"Nome": "PSGDP"},
                "NomeArquivo": "ficha_financeira_combined.pdf",
                "Conteudo": base64_string
            }
        }

        response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

        if response.status_code != 200:
            return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

        data_resp = response.json()
        
        if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
            evento = data_resp.get("DocumentoFormatado")
            if not evento and "data" in data_resp and isinstance(data_resp["data"], dict):
                evento = data_resp["data"].get("DocumentoFormatado")
                link_acesso = data_resp["data"].get("LinkAcesso")

            servidor_id = session["servidor"]["id"]

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": process_number, 
                    "evento": evento,
                    "idUnidade": idUnidade,
                    "documento_gerado": f"Contracheque ou Holerite",
                    "conteudo_documento": "",
                    "status": "apostilamento",
                    "link_acesso": link_acesso,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": bloco_assinatura
                }
            )

            return True

        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}
    
    except Exception as final_e:
        logging.error(f"A critical error occurred in upload_Ficha_Financeira: {final_e}")
    

    return False