# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
Script de Automação SEI - Fluxo Completo (Reformar VII) - DEBUG MODE
1. Ler Excel ('processos_cre.xlsx').
2. Gerar Processo (API: gerar_procedimento).
3. SALVAR O NÚMERO DO PROCESSO NO EXCEL (Coluna 'Processo').
4. Incluir Documento no Processo criado (API: incluir_documento) com lógica específica de CRE.
5. Incluir Documento no Bloco de Assinatura (API: incluir_documento_bloco).
"""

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
        logging.FileHandler("log_fluxo_sei_reformar.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# ==================================================================================================================================================================
# Configurações e Variáveis Globais
# ==================================================================================================================================================================

# Caminho do arquivo Excel
EXCEL_PATH = r"C:\Users\70462036103\Documents\processos_cre.xlsx"

# Base URL
BASE_URL = "https://sgdp.educacao.go.gov.br/api/sei_api"

# IDs Fixos
ID_UNIDADE = "16079"        # Unidade onde o processo é criado
ID_UNIDADE_BLOCO = "16079"
ID_BLOCO = "1804554"         # ID do Bloco de Assinatura
ID_SERIE_DOC = "290"        # ID do Tipo de Documento (Ofício)

# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================

def carregar_dados_excel(caminho):
    if not os.path.exists(caminho):
        logging.error(f"Arquivo não encontrado: {caminho}")
        sys.exit(1)
    try:
        # Lê o Excel
        df = pd.read_excel(caminho)
        
        # Limpa nomes das colunas (remove espaços extras)
        df.columns = df.columns.str.strip().str.upper()
        
        # Cria a coluna PROCESSO se não existir
        if 'PROCESSO' not in df.columns:
            df['PROCESSO'] = ""
            logging.info("Coluna 'PROCESSO' criada no DataFrame.")
        
        # Converte para string (exceto NaN)
        df = df.astype(object) 
        
        # Filtra apenas onde ITEM é numérico e <= 1161
        df['ITEM_NUM'] = pd.to_numeric(df['ITEM'], errors='coerce')
        
        # Filtra linhas válidas (1 a 1161)
        # IMPORTANTE: Mantemos o índice original para poder salvar de volta corretamente
        # df_filtrado = df[
        #     (df['ITEM_NUM'].notna()) & 
        #     (df['ITEM_NUM'] >= 1001) & 
        #     (df['ITEM_NUM'] <= 1156)
        # ].copy()
        
        df_filtrado = df[
            (df['ITEM_NUM'].notna())
        ].copy()
        
        logging.info(f"Arquivo carregado. {len(df_filtrado)} registros válidos para processamento.")
        return df, df_filtrado # Retorna o DF completo (para salvar) e o filtrado (para iterar)
        
    except Exception as e:
        logging.error(f"Erro ao ler Excel: {e}")
        sys.exit(1)

def salvar_excel_atualizado(df, caminho):
    """Salva o DataFrame atualizado no arquivo Excel."""
    try:
        # Remove a coluna auxiliar de filtro antes de salvar
        if 'ITEM_NUM' in df.columns:
            df_to_save = df.drop(columns=['ITEM_NUM'])
        else:
            df_to_save = df
            
        df_to_save.to_excel(caminho, index=False)
        logging.info("💾 Arquivo Excel atualizado com sucesso.")
    except Exception as e:
        logging.error(f"❌ Erro ao salvar Excel: {e}")
        # Tenta salvar com outro nome se der erro de permissão (arquivo aberto)
        try:
            new_path = caminho.replace(".xlsx", "_temp.xlsx")
            df.to_excel(new_path, index=False)
            logging.warning(f"Salvo em arquivo temporário: {new_path}")
        except:
            pass

def formatar_nome_cre(nome_cre_raw):
    if not nome_cre_raw or str(nome_cre_raw).lower() == 'nan':
        return "COORDENAÇÃO REGIONAL DE EDUCAÇÃO"

    nome_cre = str(nome_cre_raw).strip().upper()

    MAPA_RENOMEACAO_CRES = {
        'CRE-PALMEIRAS': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE PALMEIRAS DE GOIÁS',
        'CRE-APARECIDA': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE APARECIDA DE GOIÂNIA',
        'CRE-SANTA HELENA': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE SANTA HELENA DE GOIÁS',
        'CRE-SÃO L. M. BELOS': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE SÃO LUÍS DE MONTES BELOS',
        'CRE-SÃO M. ARAGUAIA': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE SÃO MIGUEL DO ARAGUAIA',
        'CRE-ÁGUAS LINDAS': 'COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE ÁGUAS LINDAS DE GOIÁS'
    }

    if nome_cre in MAPA_RENOMEACAO_CRES:
        return MAPA_RENOMEACAO_CRES[nome_cre]

    elif nome_cre.startswith("CRE-"):
        nome_limpo = nome_cre.replace("CRE-", "", 1).strip()
        return f"COORDENAÇÃO REGIONAL DE EDUCAÇÃO DE {nome_limpo}"
    
    return nome_cre

# ==================================================================================================================================================================
# Funções de API
# ==================================================================================================================================================================

def passo_1_gerar_processo(row):
    url = f"{BASE_URL}/gerar_procedimento"
    
    payload = {
        "IdUnidade": (ID_UNIDADE),
        "Procedimento": {
            "IdTipoProcedimento": "273",
            "NumeroProtocolo": "",
            "Especificacao": "",
            "Assuntos": [],
            "IdTipoPrioridade": "",
            "Interessados": "",
            "Observacao": "",
            "NivelAcesso": "0",
            "IdHipoteseLegal": ""
        },
        "Documentos": [],
        "UnidadesEnvio": [(ID_UNIDADE)],
        "SinManterAbertoUnidade": "S",
        "SinEnviarEmailNotificacao": "N",
        "DataRetornoProgramado": "",
        "DiasRetornoProgramado": "",
        "SinDiasUteisRetornoProgramado": "N",
        "IdMarcador": "",
        "TextoMarcador": "",
        "DataControlePrazo": "",
        "DiasControlePrazo": "",
        "SinDiasUteisControlePrazo": "N"
    }

    try:
        token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

        requests_session = requests.Session()
        requests_session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token
        })

        resp = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/gerar_procedimento", json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                proc_fmt = data["data"]["ProcedimentoFormatado"]
                logging.info(f"  [1/3] Processo criado: {proc_fmt}")
                return proc_fmt
            else:
                logging.error(f"  [1/3] Erro Lógico API: {data.get('message')}")
        else:
            logging.error(f"  [1/3] Erro HTTP {resp.status_code}: {resp.text}")
    except Exception as e:
        logging.error(f"  [1/3] Exceção: {e}")
    
    return None

def passo_2_incluir_documento(numero_processo, row):
    url = f"{BASE_URL}/incluir_documento"
    
    raw_cre = row.get('CRE', '')
    nome_cre_formatado = formatar_nome_cre(raw_cre)
    nome_municipio = row.get('MUNICÍPIO', 'MUNICÍPIO NÃO INFORMADO')
    nome_unidade = row.get('UNIDADE', 'UNIDADE NÃO INFORMADA')
    nome_servidor = "Stéfany Soares de Almeida" 

    data_doc_texto = """<br><p class="Tabela_Texto_Alinhado_Direita">Goiânia, data da assinatura eletrônica.</p><br>"""
    endereco_voc_texto = f"""<br><br><p class="Texto_Alinhado_Esquerda_Espaçamento_Simples"><b>À {nome_cre_formatado}</b></p><br><br>"""
    endereco_assunto_texto = """<br><p class="Tabela_Texto_Alinhado_Esquerda"><b>Assunto: PROGRAMA REFORMAR VII</b></p>"""
    vocativo_texto = """<br><br><p class="Texto_Justificado_Recuo_Primeira_Linha">Sr(a) Coordenador(a) Regional de Educação,</p><br>"""
    corpo_texto = f"""
    <br>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Conforme as orientações do Ciclo Formativo, fundamentadas no Guia Orientativo desta Edição, esta Superintendência encaminha o processo de contratação para a instrução dos documentos necessários e exigidos na execução do Programa Reformar - Edição 7. Este programa é destinado à manutenção e pequenos reparos nas estruturas físicas das Unidades Escolares Públicas Estaduais e edificações administrativas jurisdicionadas à Secretaria de Estado da Educação.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Face ao exposto, delibera-se que este processo seja encaminhado ao <b>{nome_unidade},</b> do município de <b>{nome_municipio},</b> pela referida Coordenação.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Após a aprovação das etapas que perfazem o Sistema, o referido Conselho deverá proceder com a instrução processual de todos os documentos validados neste processo à sua respectiva Coordenação.</p>
    <br>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Atenciosamente,</p>
    <br><br><br>
    <p class="Tabela_Texto_Centralizado"><b>Stéfany Soares de Almeida</b></p>
    <p class="Tabela_Texto_Centralizado">Gerente de Apoio a Processos e Logística</p>
    <p class="Tabela_Texto_Centralizado">Engenheira Civil - CREA 1021917494D-GO</p>
    <p class="Tabela_Texto_Centralizado">Decreto 10/07/25 D.O. n.º 24.573</p>
    <br><br><br>
    """

    payload = {
        "IdUnidade": ID_UNIDADE,
        "Documento": {
            "Interessados": [{"Nome": nome_servidor}],
            "IdProcedimento": str(numero_processo),
            "Tipo": "G", 
            "IdSerie": ID_SERIE_DOC, 
            "NivelAcesso": "0",

            "ConteudoSecoes": [
                {"Nome": "Data do Documento", "Conteudo": data_doc_texto},
                {"Nome": "Endereçamento-Vocativo-Destinatario", "Conteudo": endereco_voc_texto},
                {"Nome": "Endereçamento-assunto", "Conteudo": endereco_assunto_texto},
                {"Nome": "Vocativo", "Conteudo": vocativo_texto},
                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto}
            ]
        }
    }

    try:
        token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

        requests_session = requests.Session()
        requests_session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token
        })

        resp = requests_session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                doc_fmt = data["data"]["DocumentoFormatado"]
                logging.info(f"  [2/3] Documento incluído: {doc_fmt}")
                return doc_fmt
            else:
                logging.error(f"  [2/3] Erro Lógico API: {data.get('message')}")
        else:
            logging.error(f"  [2/3] Erro HTTP {resp.status_code}: {resp.text}")
    except Exception as e:
        logging.error(f"  [2/3] Exceção: {e}")

    return None

def passo_3_incluir_bloco(protocolo_documento):
    url = f"{BASE_URL}/incluir_documento_bloco"
    payload = {
        "IdUnidade": ID_UNIDADE_BLOCO,
        "IdBloco": ID_BLOCO,
        "ProtocoloDocumento": str(protocolo_documento)
    }
    try:
        token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NjgxNjQwMywianRpIjoiZDg3YWIxOGMtZjFkNy00ZWQwLThjNWQtYzk3MzY4ZjNjOTY1IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjcwNC42MjAuMzYxLTAzIiwibmJmIjoxNzU2ODE2NDAzLCJjc3JmIjoiOWU2M2FlYTMtMDA3Ni00ZmZiLThkMTEtMWJlMjBhNWY0Y2ZmIn0.20LgvpwlFYwv_q9lQWW3wFl7eQg6JEKeB6zYPcbUbyY'

        requests_session = requests.Session()
        requests_session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token
        })

        resp = requests_session.post(url, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success" or "sucesso" in str(data).lower():
                logging.info(f"  [3/3] Documento {protocolo_documento} incluído no Bloco {ID_BLOCO}")
                return True
            else:
                logging.error(f"  [3/3] Erro Lógico API: {data}")
        else:
            logging.error(f"  [3/3] Erro HTTP {resp.status_code}: {resp.text}")
    except Exception as e:
        logging.error(f"  [3/3] Exceção: {e}")
    return False

# ==================================================================================================================================================================
# Execução Principal
# ==================================================================================================================================================================

def processar_fluxo_completo():

    logging.info("Carregando arquivo Excel...")
    
    # Carrega DF completo e DF filtrado
    df_completo, df_filtrado = carregar_dados_excel(EXCEL_PATH)
    
    total = len(df_filtrado)
    sucessos = 0
    
    print(f"\nIniciando fluxo para {total} registros (ITEM 1 a 1161)...\n")
    
    # Itera sobre o DF filtrado, mas atualiza o DF completo usando o índice
    for index, row in df_filtrado.iterrows():
        item_num = row.get('ITEM', 'N/A')
        unidade_nome = row.get('UNIDADE', 'Desconhecida')
        
        # Verifica se já tem processo (opcional, para retomar script interrompido)
        processo_existente = str(row.get('PROCESSO', ''))
        if processo_existente and processo_existente != 'nan' and len(processo_existente) > 5:
            logging.info(f"⏩ Item {item_num} já processado ({processo_existente}). Pulando...")
            continue

        logging.info(f"--- Processando Item {item_num} - {unidade_nome} ---")
        
        # 1. Gerar Processo
        num_processo = passo_1_gerar_processo(row)
        
        if num_processo:
            # --- ATUALIZA EXCEL IMEDIATAMENTE ---
            df_completo.at[index, 'PROCESSO'] = num_processo
            salvar_excel_atualizado(df_completo, EXCEL_PATH)
            
            # 2. Incluir Documento
            num_documento = passo_2_incluir_documento(num_processo, row)
            
            if num_documento:
                # 3. Incluir no Bloco
                if passo_3_incluir_bloco(num_documento):
                    sucessos += 1
                    logging.info("✅ Fluxo concluído com sucesso.\n")
                else:
                    logging.warning("⚠️ Falha no Passo 3 (Bloco).\n")
            else:
                logging.warning("⚠️ Falha no Passo 2 (Documento).\n")
        else:
            logging.warning("⚠️ Falha no Passo 1 (Processo).\n")
            
        time.sleep(1) 

    print("="*50)
    print(f"RESUMO: {sucessos}/{total} fluxos completos com sucesso.")
    print("="*50)

def main():
    """
    Função principal que configura o contexto da aplicação Flask e inicia o processamento.
    """
    # Verifica se a aplicação está rodando com contexto ou se está sendo executada diretamente

    app = create_context()
    with app.app_context():
        processar_fluxo_completo()

if __name__ == "__main__":
    main()