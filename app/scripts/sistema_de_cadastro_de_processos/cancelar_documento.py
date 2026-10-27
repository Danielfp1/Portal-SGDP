# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Fluxo de Cancelamento de Documentos via Excel
1. Lê a coluna 'DOCUMENTO' de um arquivo .xlsx.
2. Limpa o ID do documento (remove formatação).
3. Chama a API 'cancelar_documento' para cada item.
"""

import sys
import os
import time
import logging
import pandas as pd
import requests
from dotenv import load_dotenv

# ==================================================================================================================================================================
# Configurações
# ==================================================================================================================================================================

EXCEL_PATH = r"C:\Users\70462036103\Documents\estagio_probatorio\excluir_informacao.xlsx"
# A sei_api só funciona em produção (o SEI recusa outros servidores); o token vem do login com o usuário do .env
load_dotenv()
BASE_URL = "https://sgdp.educacao.go.gov.br/api/sei_api"
ID_UNIDADE = "12482" # Unidade padrão configurada
TOKEN = requests.post("https://sgdp.educacao.go.gov.br/api/login_api/autenticacao", json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}).json()["jwt"]

# Configuração de Log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("log_cancelamento_documentos.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def carregar_dados_excel(caminho):
    if not os.path.exists(caminho):
        logging.error(f"Arquivo não encontrado: {caminho}")
        sys.exit(1)
    try:
        df = pd.read_excel(caminho)
        # Padroniza nomes das colunas para maiúsculo e sem espaços
        df.columns = df.columns.str.strip().str.upper()
        
        if 'DOCUMENTO' not in df.columns:
            logging.error("Coluna 'DOCUMENTO' não encontrada no Excel.")
            sys.exit(1)
            
        df = df.astype(str)
        
        # Filtra linhas onde a coluna DOCUMENTO não está vazia
        df_filtrado = df[
            (df['DOCUMENTO'].notna()) & (df['DOCUMENTO'] != 'nan') & (df['DOCUMENTO'] != '')
        ].copy()
        
        # Limpeza básica de strings vindas do Excel
        df_filtrado['DOCUMENTO'] = df_filtrado['DOCUMENTO'].apply(lambda x: x.replace('.0', '') if x.endswith('.0') else x)
        
        logging.info(f"Arquivo carregado. {len(df_filtrado)} documentos para processar.")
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
# Função de API
# ==================================================================================================================================================================

def cancelar_documento_api(session, id_documento_bruto, processo_gerado):
    """
    Limpa o ID do documento e envia a requisição de cancelamento.
    """
    url_enviar = f"{BASE_URL}/enviar_processo"

    id_doc_limpo = id_documento_bruto.replace('.', '').replace('-', '').replace('/', '').strip()

    payload_enviar = {
        "IdUnidade": "16003",
        "ProtocoloProcedimento": processo_gerado,
        "UnidadesDestino": ["12482"], # Deve ser uma lista
        "SinManterAbertoUnidade": "S",
        "SinRemoverAnotacao": "N",
        "SinEnviarEmailNotificacao": "N",
        "DataRetornoProgramado": "",
        "DiasRetornoProgramado": "",
        "SinDiasUteisRetornoProgramado": "N",
        "SinReabrir": "N"
    }
    response_info_func = session.post(url_enviar, json=payload_enviar, timeout=30)

    url_cancelamento = f"{BASE_URL}/cancelar_documento"
    
    # Limpa formatação (remove pontos, traços e barras) para enviar apenas números
    
    payload = {
        "IdUnidade": "12482",
        "ProtocoloDocumento": id_doc_limpo,
        "Motivo": "Documento cancelado por processo automatizado para fins de reemissão contendo erro material."
    }
    
    try:
        resp = session.post(url_cancelamento, json=payload, timeout=30)
        if resp.status_code == 200:
            res_json = resp.json()
            if res_json.get("status") == "success":
                logging.info(f"   ✅ Documento {id_doc_limpo}: Cancelado com sucesso.")
                return True
            else:
                logging.error(f"   ❌ Documento {id_doc_limpo}: Falha API - {res_json.get('message')}")
        elif resp.status_code == 502:
            response_info_func = session.post(url_enviar, json=payload_enviar, timeout=30)
            resp = session.post(url_cancelamento, json=payload, timeout=30)

        else:
            logging.error(f"   ❌ Documento {id_doc_limpo}: Erro HTTP {resp.status_code}")
    except Exception as e:
        logging.error(f"   ❌ Documento {id_doc_limpo}: Exceção - {e}")
    
    return False

# ==================================================================================================================================================================
# Execução Principal
# ==================================================================================================================================================================

def processar_cancelamento_massa():
    logging.info("Iniciando processo de cancelamento em massa...")
    
    df = carregar_dados_excel(EXCEL_PATH)
    session = get_session()
    
    total = len(df)
    sucessos = 0
    
    for index, row in df.iterrows():
        doc_id = row['DOCUMENTO']
        processo_gerado = row['PROCESSO']
        logging.info(f"[{index + 1}/{total}] Processando documento: {doc_id}")
        
        if cancelar_documento_api(session, doc_id, processo_gerado):
            sucessos += 1
        
        # Pequena pausa para evitar sobrecarga na API
        time.sleep(0.3)

    logging.info("="*50)
    logging.info(f"PROCESSO CONCLUÍDO")
    logging.info(f"Total no Excel: {total}")
    logging.info(f"Sucessos: {sucessos}")
    logging.info(f"Falhas: {total - sucessos}")
    logging.info("="*50)

if __name__ == "__main__":
    processar_cancelamento_massa()