import glob
import os
import logging
import time

from PyPDF2 import PdfMerger
import base64
from datetime import datetime
from app.config.requests import requests_session
from flask import session

def ensure_file_saved(filepath, timeout=10):
    """Ensure the file is saved and not empty"""
    elapsed_time = 0
    while elapsed_time < timeout:
        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            return True
        time.sleep(1)
        elapsed_time += 1
    return False

def merge_pdfs(temp_dir_path):
    """
    Merges PDFs found in the temp directory of this run and saves the result there.
    Returns the path to the combined PDF.
    """
    pdf_files = glob.glob(os.path.join(temp_dir_path, "ficha_financeira_*.pdf"))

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

def upload_Ficha_Financeira(combined_pdf_path, process_number, idUnidade, bloco_interno, bloco_assinatura):
    """Envia a Ficha Financeira ao SEI e registra no log"""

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

        # Erro do SEI devolve False, para a ficha não ser contada como enviada
        if response.status_code != 200:
            logging.error(f"Erro ao enviar a Ficha Financeira ao SEI ({response.status_code}): {response.text}")
            return False

        data_resp = response.json()["data"]
        evento = data_resp.get("DocumentoFormatado")
        link_acesso = data_resp.get("LinkAcesso")

        servidor_id = session["servidor"]["id"]

    except Exception as final_e:
        logging.error(f"A critical error occurred in upload_Ficha_Financeira: {final_e}")
        return False

    # Fora do try: se o registro falhar, a mensagem chega à tela com o nº da ficha, para ela não ser enviada de novo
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
    if not response.ok:
        raise Exception(f"Ficha Financeira {evento} criada no SEI, mas não foi registrada no Portal. Apague-a no SEI antes de gerar de novo.")
    return True
