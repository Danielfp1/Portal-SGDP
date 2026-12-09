import os
import re
import logging
import base64
from datetime import datetime
from app.config.requests import requests_session
from flask import session

BASE_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Cadastro de Processos"

# Constants
FOLDER_ADM = os.path.join(BASE_PATH, "DIARIOS_E_DITAIS", "ADM")
FOLDER_PROF = os.path.join(BASE_PATH, "DIARIOS_E_DITAIS")

def automate_Edital(year_to_find, cargo_text, process_number, idUnidade, bloco_interno, bloco_assinatura, documentos_existentes):
    """Envia ao SEI a Capa e a Lista do Edital do ano e registra cada uma no log"""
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
        """Cria o documento do Edital no SEI e registra no log"""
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
                    # O nome do anexo é o do arquivo enviado (com _ADM quando o edital é o administrativo)
                    "NomeArquivo": os.path.basename(file_path),
                    "Conteudo": base64_string
                }
            }

            response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

            # Erro do SEI devolve False, para o edital não ser contado como enviado
            if response.status_code != 200:
                logging.error(f"Erro ao enviar o Edital {document_name} ao SEI ({response.status_code}): {response.text}")
                return False

            data_resp = response.json()["data"]
            evento = data_resp.get("DocumentoFormatado")
            link_acesso = data_resp.get("LinkAcesso")

            servidor_id = session["servidor"]["id"]

        except Exception as e:
            logging.error(f"Erro ao enviar o Edital {document_name}: {str(e)}")
            return False

        # Fora do try: se o registro falhar, a mensagem chega à tela com o nº do edital, para ele não ser enviado de novo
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
        if not response.ok:
            raise Exception(f"Edital {document_name} {evento} criado no SEI, mas não foi registrado no Portal. Apague-o no SEI antes de gerar de novo.")
        return True

    available_documents = determine_document_types(year_to_find)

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

    return all_success
