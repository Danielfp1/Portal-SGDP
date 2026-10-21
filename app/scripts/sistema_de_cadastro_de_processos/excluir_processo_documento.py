# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Fluxo de Exclusão em Massa (Reformar VII)
1. Agrupa IDs de Blocos únicos do Excel.
2. Para cada Bloco:
    a. Consulta o Bloco (API: consultar_bloco).
    b. Itera sobre TODOS os documentos (Protocolos) retornados.
    c. Exclui cada Documento encontrado (API: excluir_documento).
3. Após limpar os documentos, lê o Excel novamente.
4. Para cada linha do Excel, exclui o Processo (API: excluir_procedimento).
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
        logging.FileHandler("log_exclusao_massa_sei.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Configurações
# ==================================================================================================================================================================

EXCEL_PATH = r"C:\Users\70462036103\Documents\processos_cre_GERADOS.xlsx"
# A sei_api só funciona em produção (o SEI recusa outros servidores); o token vem do login com o usuário do .env
load_dotenv()
BASE_URL = "https://sgdp.educacao.go.gov.br/api/sei_api"
ID_UNIDADE = "16079"
TOKEN = requests.post("https://sgdp.educacao.go.gov.br/api/login_api/autenticacao", json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}).json()["jwt"]

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def carregar_dados_excel(caminho):
    if not os.path.exists(caminho):
        logging.error(f"Arquivo não encontrado: {caminho}")
        sys.exit(1)
    try:
        df = pd.read_excel(caminho)
        df.columns = df.columns.str.strip().str.upper()
        
        required_cols = ['PROCESSO', 'BLOCO']
        for col in required_cols:
            if col not in df.columns:
                logging.error(f"Coluna '{col}' não encontrada no Excel.")
                sys.exit(1)
            
        df = df.astype(str)
        
        # Filtra linhas válidas
        df_filtrado = df[
            (df['PROCESSO'].notna()) & (df['PROCESSO'] != 'nan') & (df['PROCESSO'] != '') &
            (df['BLOCO'].notna()) & (df['BLOCO'] != 'nan') & (df['BLOCO'] != '')
        ].copy()
        
        # Limpeza do ID do Bloco (remove .0)
        df_filtrado['BLOCO'] = df_filtrado['BLOCO'].apply(lambda x: x.replace('.0', '') if x.endswith('.0') else x)
        
        logging.info(f"Arquivo carregado. {len(df_filtrado)} registros válidos.")
        return df_filtrado
        
    except Exception as e:
        logging.error(f"Erro ao ler Excel: {e}")
        sys.exit(1)

def get_session():
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + TOKEN
    })
    return session

# ==================================================================================================================================================================
# Funções de API
# ==================================================================================================================================================================

def consultar_bloco_e_excluir_documentos(id_bloco):
    """
    Consulta o bloco, lista TODOS os documentos (Protocolos) e exclui um por um.
    """
    url_consulta = f"{BASE_URL}/consultar_bloco"
    url_exclusao = f"{BASE_URL}/excluir_documento"
    
    payload_consulta = {
        "IdUnidade": "16079",
        "IdBloco": "1796936",
        "SinRetornarProtocolos": "S"
    }

    session = get_session()
    
    logging.info(f"🔍 Consultando Bloco {id_bloco}...")
    
    try:
        resp = session.post(url_consulta, json=payload_consulta)
        
        if resp.status_code == 200:
            data = resp.json()
            
            # Navega no JSON para achar a lista de Protocolos
            protocolos = []
            if data.get("status") == "success" and "data" in data:
                if "Protocolos" in data["data"]:
                    protocolos = data["data"]["Protocolos"]
            
            total_docs = len(protocolos)
            logging.info(f"   Encontrados {total_docs} documentos no Bloco {id_bloco}.")
            
            if total_docs == 0:
                return

            # Itera e exclui cada documento
            for i, doc in enumerate(protocolos):
                # No seu JSON de exemplo, o ID do documento para exclusão é o 'ProtocoloFormatado'
                # Mas a API excluir_documento geralmente pede 'IdDocumento' ou 'ProtocoloFormatado'
                # Vamos tentar usar o ProtocoloFormatado limpo (só números)
                
                protocolo_formatado = doc.get("ProtocoloFormatado")
                identificacao = doc.get("Identificacao", "Sem ID")
                
                if not protocolo_formatado:
                    logging.warning(f"   ⚠️ Documento sem ProtocoloFormatado: {identificacao}. Pulando.")
                    continue

                # Limpa formatação para envio
                id_doc_envio = protocolo_formatado.replace('.', '').replace('-', '').replace('/', '').strip()
                
                logging.info(f"   🗑️ [{i+1}/{total_docs}] Excluindo Documento: {identificacao} (ID: {id_doc_envio})...")
                
                # Payload Exclusão Documento
                payload_exclusao = {
                    "IdUnidade": "16079",
                    "ProtocoloDocumento": id_doc_envio
                }
                
                try:
                    resp_del = session.post(url_exclusao, json=payload_exclusao)
                    if resp_del.status_code == 200:
                        res_del_json = resp_del.json()
                        if res_del_json.get("status") == "success":
                            logging.info(f"      ✅ Sucesso.")
                        else:
                            logging.error(f"      ❌ Falha API: {res_del_json.get('message')}")
                    else:
                        logging.error(f"      ❌ Erro HTTP: {resp_del.status_code}")
                except Exception as e_del:
                    logging.error(f"      ❌ Exceção ao excluir: {e_del}")
                
                time.sleep(0.2) # Pequena pausa
                
        else:
            logging.error(f"❌ Erro ao consultar bloco {id_bloco}: {resp.status_code}")
            
    except Exception as e:
        logging.error(f"❌ Exceção ao consultar bloco: {e}")


def excluir_processo(numero_processo):
    """
    Exclui o processo (Procedimento).
    """
    url = f"{BASE_URL}/excluir_processo"
    proc_limpo = str(numero_processo).replace('.', '').replace('-', '').replace('/', '').strip()

    payload = {
        "IdUnidade": "16079",
        "ProtocoloProcedimento": proc_limpo
    }

    session = get_session()
    try:
        resp = session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success" or data.get("sucesso") is True:
                logging.info(f"✅ Processo {numero_processo} excluído.")
                return True
            else:
                logging.error(f"❌ Falha API (Excluir Proc {numero_processo}): {data.get('message')}")
        else:
            logging.error(f"❌ Erro HTTP (Excluir Proc {numero_processo}): {resp.status_code}")
    except Exception as e:
        logging.error(f"❌ Exceção (Excluir Proc {numero_processo}): {e}")

    return False

# ==================================================================================================================================================================
# Execução Principal
# ==================================================================================================================================================================

def processar_exclusao_massa():
    logging.info("Carregando arquivo Excel...")
    df = carregar_dados_excel(EXCEL_PATH)
    
    # --- FASE 1: LIMPEZA DOS DOCUMENTOS NOS BLOCOS ---
    logging.info("\n=== FASE 1: EXCLUSÃO DE DOCUMENTOS NOS BLOCOS ===")
    
    # Pega lista única de blocos para não processar o mesmo bloco mil vezes
    blocos_unicos = df['BLOCO'].unique()
    logging.info(f"Blocos únicos encontrados: {len(blocos_unicos)}")
    
    for bloco in blocos_unicos:
        consultar_bloco_e_excluir_documentos(bloco)
    
    # --- FASE 2: EXCLUSÃO DOS PROCESSOS ---
    logging.info("\n=== FASE 2: EXCLUSÃO DOS PROCESSOS ===")
    
    total = len(df)
    sucessos = 0
    
    for index, row in df.iterrows():
        processo = row['PROCESSO']
        item_num = row.get('ITEM', 'N/A')
        
        logging.info(f"--- Processando Item {item_num} - Processo {processo} ---")
        
        if excluir_processo(processo):
            sucessos += 1
            
        time.sleep(0.2)

    print("="*50)
    print(f"RESUMO: {sucessos}/{total} processos excluídos.")
    print("="*50)

def main():
    app = create_context()
    with app.app_context():
        processar_exclusao_massa()

if __name__ == "__main__":
    main()