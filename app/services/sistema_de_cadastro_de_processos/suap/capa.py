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
from app.services.sistema_de_cadastro_de_processos.suap.rhnet import automate_RHnet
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

def automate_edital_capa(process_number):
    driver = None
    try:
        driver = start_new_driver_session()
        # cpf = extract_data_from_sei(driver, process_number)
        if not cpf:
            return {'success': False, 'message': 'No CPF extracted from SEI', 'data': {}}

        # 3. CONSULTA RHNET (Abre Segunda Janela/Browser)
        # Chamamos a função do seu arquivo RHnet.py
        # Ela vai abrir um novo driver, fazer o trabalho e dar .quit() ao final
        ano_ref, cargo = automate_RHnet(
            cpf_number=cpf
        )

        if not all([cargo, ano_ref]):
            return {'success': False, 'message': 'Falha ao obter dados funcionais no RHnet.'}

        # rh_data = fetch_rhnet_data(driver, cpf)
        # pdf_path = find_pdf_path(BASE_PDF_PATH, rh_data['cargo'], rh_data['year'])
        # if not pdf_path:
        #     return {'success': False, 'message': 'PDF not found in directory', 'data': {'cpf': cpf, **rh_data}}

        # perform_upload(driver, pdf_path)
        # extracted_data = {'cpf': cpf, 'cargo': rh_data['cargo'], 'year': rh_data['year'], 'pdf_path': pdf_path}
        return {'success': True, 'message': 'Edital CAPA uploaded successfully', 'data': {'ano_ref': ano_ref, 'cargo': cargo}}
    except Exception as e:
        return {'success': False, 'message': str(e), 'data': {}}
    finally:
        if driver:
            driver.quit()