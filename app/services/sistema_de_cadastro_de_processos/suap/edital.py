import os
import sys
import re
import logging
import time
import requests
from app.config.requests import requests_session
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException, TimeoutException
import base64
from datetime import datetime
from flask import session

def get_base_path():
    """Gets the base path, accounting for PyInstaller's temporary directory."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return base_path

BASE_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Cadastro de Processos"

# Constants
FOLDER_ADM = os.path.join(BASE_PATH, "DIARIOS_E_DITAIS", "ADM")
FOLDER_PROF = os.path.join(BASE_PATH, "DIARIOS_E_DITAIS")
MAX_RETRIES = 3
RETRY_DELAY = 2
MAX_ATTEMPTS = 2
DOCUMENT_TREE_REFRESH_DELAY = 10

def automate_Edital(driver, year_to_find, cargo_text, current_date, process_xpath, process_number, idUnidade, bloco_interno, bloco_assinatura, documentos_existentes):
    """Automates Edital document creation and verification with retry logic"""
    is_administrativo = bool(re.search(r"Admin?istrativo|Analista|Agente.*Administrativo", cargo_text, re.IGNORECASE))

    def determine_document_types(year):
        """Determine which document types are available for a given year"""
        year_documents = {
            "1988": ["CAPA", "LISTA"],
            "1993": ["CAPA", "LISTA"],
            "1999": ["CAPA", "LISTA"],
            "2004": ["CAPA", "LISTA"],
            "2005": ["CAPA"],
            "2006": ["CAPA", "LISTA"],
            "2008": ["CAPA"],
            "2010": ["LISTA"]
        }
        return year_documents.get(str(year), [])

    def create_and_fill_document(document_name):
        """Create and fill the Edital document with retries"""
        for attempt in range(MAX_ATTEMPTS):
            current_attempt = attempt + 1
            try:

                if is_administrativo:
                    file_path = os.path.join(FOLDER_ADM, f"Edital___{year_to_find}_ADM_{document_name.upper()}.pdf")
                else:
                    file_path = os.path.join(FOLDER_PROF, f"Edital___{year_to_find}_{document_name.upper()}.pdf")

                # Monta a string em base 64 a partir do arquivo 
                with open(file_path, "rb") as f:
                    file_content = f.read()
                base64_string = base64.b64encode(file_content).decode("utf-8")

                payload={
                    "IdUnidade": idUnidade,
                    "Documento": {
                        "Tipo": "R",
                        "IdProcedimento": process_number,
                        "IdSerie": "86",
                        "NomeArvore": document_name,
                        "Data": datetime.now().strftime("%d/%m/%Y"),
                        "Descricao": "Documento inserido via API",
                        "NivelAcesso": 0,
                        "IdHipoteseLegal": "",
                        "Remetente": {"Nome": "PSGDP"},
                        "NomeArquivo": f"Edital___{year_to_find}_{document_name.upper()}.pdf",
                        "Conteudo": base64_string
                    }
                }

                response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

                # Erro do SEI devolve False, para o edital não ser contado como enviado
                if response.status_code != 200:
                    logging.error(f"Erro ao enviar o Edital {document_name} ao SEI ({response.status_code}): {response.text}")
                    return False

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
                            "documento_gerado": f"Edital {document_name}",
                            "conteudo_documento": file_path,
                            "status": "apostilamento",
                            "link_acesso": link_acesso,
                            "bloco_interno": bloco_interno,
                            "bloco_assinatura": bloco_assinatura
                        }
                    )
                    return True

                else:
                    logging.error(f"Erro ao enviar o Edital {document_name} ao SEI: {data_resp.get('message')}")
                    return False

            except Exception as e:
                logging.error(f"Attempt {current_attempt} error: {str(e)}")
                return False
        return False

    try:
        available_documents = determine_document_types(year_to_find)
        if not available_documents:
            logging.error(f"No document types defined for year {year_to_find}")
            return False

        all_success = True
        for document_type in ["CAPA", "LISTA"]:
            # Edital que o SUAP já enviou e continua no processo não é enviado de novo
            if f"Edital {document_type}" in documentos_existentes:
                continue
            if document_type in available_documents:
                logging.info(f"Processing Edital {document_type}...")
                success = create_and_fill_document(document_type)
                if not success:
                    logging.error(f"Failed to upload {document_type} for year {year_to_find}")
                    all_success = False
            else:
                pass
        
        return all_success
        
    except Exception as e:
        logging.error(f"Edital processing failed with a critical error: {str(e)}")
        return False