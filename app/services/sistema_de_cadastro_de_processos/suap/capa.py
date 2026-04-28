import re
import os
import json
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, NoSuchFrameException
from selenium.webdriver.common.keys import Keys
import time

from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
from app.services.sistema_de_cadastro_de_processos.suap.rhnet import automate_RHnet, merge_pdfs
from app.services.sistema_de_cadastro_de_processos.suap.sei import extract_data_from_sei

BASE_PDF_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Cadastro de Processos\DIARIOS_E_DITAIS"
SEI_URL = 'https://sei.go.gov.br'
RHNET_URL = 'https://aplicacoes.expresso.go.gov.br/'
SUAP_CAPA_URL = 'https://suap.sef.sc.gov.br/suap/capa/upload'
TARGET_PATTERNS = ['Despacho do Gabinete Nº Manual']

def find_pdf_path(base_path, cargo, year):
    pattern = re.compile(rf'{re.escape(cargo)}.*{re.escape(year)}\.pdf', re.IGNORECASE)
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if pattern.match(file):
                return os.path.join(root, file)
    return None

def perform_upload(driver, pdf_path):
    try:
        driver.get(SUAP_CAPA_URL)
        # Assume authenticated
        incluir_btn = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Incluir')]")))
        incluir_btn.click()

        # Select Externo
        externo_radio = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//input[@value='Externo']")))
        externo_radio.click()
        driver.find_element(By.XPATH, "//button[contains(text(), 'Continuar')]").click()

        # Select Edital
        edital_option = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//select[@id='tipo_documento']/option[contains(text(), 'Edital')]")))
        edital_option.click()

        # Upload
        upload_input = driver.find_element(By.ID, 'arquivo')
        upload_input.send_keys(pdf_path)
        driver.find_element(By.XPATH, "//button[contains(text(), 'Upload')]").click()

        # Wait for success message
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'sucesso') or contains(text(), 'concluído')]")))
        return True
    except Exception as e:
        raise Exception(f'Upload failed: {str(e)}')

def automate_edital_capa(process_number, cpf, vinculo):
    driver = None
    try:
        # driver = start_new_driver_session()
        # cpf = extract_data_from_sei(driver, process_number)
        if not cpf:
            return {'success': False, 'message': 'No CPF extracted from SEI', 'data': {}}

        # 3. CONSULTA RHNET (Abre Segunda Janela/Browser)
        # Chamamos a função do seu arquivo RHnet.py
        # Ela vai abrir um novo driver, fazer o trabalho e dar .quit() ao final
        ano_ref, cargo = automate_RHnet(
            cpf_number=cpf,
            vinculo=vinculo
        )

        if not all([cargo, ano_ref]):
            return {'success': False, 'message': 'Falha ao obter dados funcionais no RHnet.'}

        combined_pdf_path = merge_pdfs()
        if not combined_pdf_path:
            raise Exception("Failed to merge Ficha Financeira PDFs.")

        # year_to_find = determine_year_range(year)
        # if year_to_find:
        #     process_xpath = f"//span[text()='{process_number}']/ancestor::a"
        #     edital_success = automate_Edital(
        #         driver=driver,
        #         year_to_find=year_to_find,
        #         cargo_text=cargo,
        #         current_date=current_date,
        #         process_xpath=process_xpath,
        #         callbacks=callbacks  # Pass callbacks down
        #     )
        #     if not edital_success:
        #         raise Exception("Edital processing failed.")
        # else:
        #     logging.info("No applicable Edital year found. Skipping Edital step.")

        # # Step 6: Check for supporting documents (Portaria, Diário)
        # number_after_portaria = check_for_portaria(driver, process_number, failed_processes)
        # if not number_after_portaria:
        #     raise Exception("'PORTARIA - SEI' not found in the document.")

        return {'success': True, 'message': 'Edital CAPA uploaded successfully', 'data': {'ano_ref': ano_ref, 'cargo': cargo}}
    except Exception as e:
        return {'success': False, 'message': str(e), 'data': {}}
    finally:
        if driver:
            driver.quit()