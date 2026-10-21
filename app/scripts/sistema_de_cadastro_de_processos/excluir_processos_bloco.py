# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Limpeza Total via Bloco (Sem Excel)
1. Consulta o Bloco para listar documentos.
2. Para cada documento:
    a. Consulta detalhes para descobrir o Processo pai.
    b. Exclui o Documento.
    c. Exclui o Processo pai.
"""

# =================================================================================================================================================================
# Configuração de Caminho
# =================================================================================================================================================================
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '../../../../'))
if project_root not in sys.path:
    sys.path.append(project_root)

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os
import time
import logging
import pandas as pd
import requests
from dotenv import load_dotenv

# Imports locais (Adaptado para seu ambiente)
try:
    from app.config.db import db
except ImportError:
    # Ajuste de path para rodar como script standalone
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db


# Configuração de Log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("log_limpeza_total_bloco.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Configurações
# ==================================================================================================================================================================

# A sei_api só funciona em produção (o SEI recusa outros servidores); o token vem do login com o usuário do .env
load_dotenv()
BASE_URL = "https://sgdp.educacao.go.gov.br/api/sei_api"
ID_UNIDADE = "16079"
ID_BLOCO_ALVO = "1796859" # Bloco onde estão os documentos
TOKEN = requests.post("https://sgdp.educacao.go.gov.br/api/login_api/autenticacao", json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}).json()["jwt"]

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def get_session():
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + TOKEN
    })
    return session

def limpar_formatacao(valor):
    """Remove pontos, traços e barras."""
    if not valor: return ""
    return str(valor).replace('.', '').replace('-', '').replace('/', '').strip()

# ==================================================================================================================================================================
# Funções de API
# ==================================================================================================================================================================

def consultar_documento_e_pegar_processo(protocolo_documento):
    """
    Consulta o documento para descobrir qual é o seu Processo (ProcedimentoFormatado).
    """
    url = f"{BASE_URL}/consultar_documento"
    
    # Payload conforme solicitado
    payload = {
        "IdUnidade": ID_UNIDADE,
        "ProtocoloDocumento": limpar_formatacao(protocolo_documento),
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAssinaturas": "N",
        "SinRetornarPublicacao": "N",
        "SinRetornarCampos": "N",
        "SinRetornarBlocos": "N"
    }

    session = get_session()
    try:
        resp = session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success" and "data" in data:
                # Resgata o ProcedimentoFormatado (Número do Processo)
                proc_fmt = data["data"].get("ProcedimentoFormatado")
                return proc_fmt
            else:
                logging.error(f"   ❌ Erro ao consultar documento {protocolo_documento}: {data.get('message')}")
        else:
            logging.error(f"   ❌ Erro HTTP Consultar Doc: {resp.status_code}")
    except Exception as e:
        logging.error(f"   ❌ Exceção Consultar Doc: {e}")
    
    return None

def excluir_documento(protocolo_documento):
    """Exclui o documento."""
    url = f"{BASE_URL}/excluir_documento"
    
    payload = {
        "IdUnidade": ID_UNIDADE,
        "ProtocoloDocumento": limpar_formatacao(protocolo_documento) # A API costuma aceitar o protocolo limpo aqui
    }

    session = get_session()
    try:
        resp = session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                logging.info(f"   🗑️ Documento {protocolo_documento} excluído.")
                return True
            else:
                logging.error(f"   ❌ Falha ao excluir documento: {data.get('message')}")
        else:
            logging.error(f"   ❌ Erro HTTP Excluir Doc: {resp.status_code}")
    except Exception as e:
        logging.error(f"   ❌ Exceção Excluir Doc: {e}")
    
    return False

def excluir_processo(protocolo_processo):
    """Exclui o processo."""
    if not protocolo_processo:
        return False

    url = f"{BASE_URL}/excluir_processo"
    
    payload = {
        "IdUnidade": ID_UNIDADE,
        "ProtocoloProcedimento": limpar_formatacao(protocolo_processo)
    }

    session = get_session()
    try:
        resp = session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                logging.info(f"   🔥 Processo {protocolo_processo} excluído.")
                return True
            else:
                logging.error(f"   ❌ Falha ao excluir processo: {data.get('message')}")
        else:
            logging.error(f"   ❌ Erro HTTP Excluir Proc: {resp.status_code}")
    except Exception as e:
        logging.error(f"   ❌ Exceção Excluir Proc: {e}")
    
    return False

# ==================================================================================================================================================================
# Lógica Principal
# ==================================================================================================================================================================

def processar_limpeza_via_bloco():
    """
    Fluxo principal: Consulta Bloco -> Itera Docs -> Pega Processo -> Exclui Doc -> Exclui Processo.
    """
    url_bloco = f"{BASE_URL}/consultar_bloco"
    
    payload_bloco = {
        "IdUnidade": ID_UNIDADE,
        "IdBloco": ID_BLOCO_ALVO,
        "SinRetornarProtocolos": "S"
    }

    session = get_session()
    
    logging.info(f"🔍 Consultando Bloco {ID_BLOCO_ALVO}...")
    
    try:
        resp = session.post(url_bloco, json=payload_bloco)
        
        if resp.status_code != 200:
            logging.error(f"Erro fatal ao acessar bloco: {resp.status_code}")
            return

        data = resp.json()
        protocolos = []
        
        # Extração segura da lista de protocolos
        if data.get("status") == "success" and "data" in data:
            if "Protocolos" in data["data"]:
                protocolos = data["data"]["Protocolos"]
        
        total_docs = len(protocolos)
        logging.info(f"Encontrados {total_docs} documentos no bloco.")
        
        if total_docs == 0:
            logging.info("Nada a fazer.")
            return

        sucessos = 0

        # --- LOOP PRINCIPAL ---
        for i, doc in enumerate(protocolos):
            doc_protocolo = doc.get("ProtocoloFormatado")
            doc_identificacao = doc.get("Identificacao", "Sem ID")
            
            logging.info(f"\n--- Processando Item {i+1}/{total_docs}: {doc_identificacao} ({doc_protocolo}) ---")
            
            if not doc_protocolo:
                logging.warning("Documento sem protocolo formatado. Pulando.")
                continue

            # 1. Descobrir o Processo Pai
            processo_pai = consultar_documento_e_pegar_processo(doc_protocolo)
            
            if processo_pai:
                logging.info(f"   Processo Pai identificado: {processo_pai}")
                
                # 2. Excluir o Documento (Necessário para esvaziar o processo)
                if excluir_documento(doc_protocolo):
                    
                    # 3. Excluir o Processo
                    if excluir_processo(processo_pai):
                        sucessos += 1
                        logging.info("   ✅ Ciclo completo com sucesso.")
                    else:
                        logging.warning("   ⚠️ Documento excluído, mas falha ao excluir processo.")
                else:
                    logging.warning("   ⚠️ Falha ao excluir documento. Processo não será excluído.")
            else:
                logging.warning("   ⚠️ Não foi possível identificar o processo pai. Pulando.")
            
            time.sleep(0.2) # Pausa para não sobrecarregar API

        logging.info("="*50)
        logging.info(f"RESUMO: {sucessos}/{total_docs} ciclos de exclusão concluídos.")
        logging.info("="*50)

    except Exception as e:
        logging.error(f"Erro fatal na execução: {e}")

def main():
    app = create_context()
    with app.app_context():
        processar_limpeza_via_bloco()

if __name__ == "__main__":
    main()