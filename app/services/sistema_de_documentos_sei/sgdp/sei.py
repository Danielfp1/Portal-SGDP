
import glob
import os
import logging
import shutil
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

def upload_Ficha_Financeira(download_folder_extracted, process_number, idUnidade, filename=None, cpf=None, periodo=None, download_folder=None, ano_ini=None, ano_fim=None):
    """Main upload function with aligned verification logic"""

    try:
        # Monta a string em base 64 a partir do arquivo 
        with open(download_folder_extracted, "rb") as f:
            file_content = f.read()
        base64_string = base64.b64encode(file_content).decode("utf-8")

        payload={
            "IdUnidade": idUnidade,
            "Documento": {
                "Tipo": "R",
                "IdProcedimento": process_number,
                "IdSerie": "1098",
                "NomeArvore": f"- {cpf} - {ano_ini}_{ano_fim}",
                "Data": datetime.now().strftime("%d/%m/%Y"),
                "Descricao": "Documento inserido via API",
                "NivelAcesso": 0,
                "IdHipoteseLegal": "",
                "Remetente": {"Nome": "PSGDP"},
                "NomeArquivo": filename,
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
                    "documento_gerado": f"Ficha Financeira Anual",
                    "conteudo_documento": "",
                    "status": "PGE SGDP",
                    "link_acesso": link_acesso,
                    "bloco_interno": "",
                    "bloco_assinatura": ""
                }
            )

            shutil.rmtree(download_folder)

            return True

        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}
    
    except Exception as final_e:
        logging.error(f"A critical error occurred in upload_Ficha_Financeira: {final_e}")
    

    return False

def upload_Anexo_Modulacao(download_folder_extracted, process_number, idUnidade, filename=None, cpf=None, periodo=None, download_folder=None):
    """Main upload function with aligned verification logic"""

    try:
        # Monta a string em base 64 a partir do arquivo 
        with open(download_folder_extracted, "rb") as f:
            file_content = f.read()
        base64_string = base64.b64encode(file_content).decode("utf-8")

        payload={
            "IdUnidade": idUnidade,
            "Documento": {
                "Tipo": "R",
                "IdProcedimento": process_number,
                "IdSerie": "808",
                "NomeArvore": f"Modulação",
                "Data": datetime.now().strftime("%d/%m/%Y"),
                "Descricao": "Documento inserido via API",
                "NivelAcesso": 0,
                "IdHipoteseLegal": "",
                "Remetente": {"Nome": "PSGDP"},
                "NomeArquivo": filename,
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
                    "documento_gerado": f"ANEXO Modulação",
                    "conteudo_documento": "",
                    "status": "PGE SGDP",
                    "link_acesso": link_acesso,
                    "bloco_interno": "",
                    "bloco_assinatura": ""
                }
            )

            shutil.rmtree(download_folder)

            return True

        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}
    
    except Exception as final_e:
        logging.error(f"A critical error occurred in upload_Ficha_Financeira: {final_e}")
    

    return False