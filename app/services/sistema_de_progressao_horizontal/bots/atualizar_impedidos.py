import pandas as pd
import urllib
import time
import random
from datetime import datetime
from sqlalchemy import create_engine, text, and_
from sqlalchemy.exc import SQLAlchemyError, DBAPIError
from app.config.db import db
from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
from app.config.requests import requests_session
import os

def execute_with_retry(query_func, max_retries=10, base_delay=1):
    """Lógica de retry para evitar falhas por Deadlock no SQL Server."""
    last_error = None
    for attempt in range(max_retries):
        try:
            return query_func()
        except (DBAPIError, SQLAlchemyError, Exception) as e:
            last_error = e
            error_text = str(e).lower()
            is_deadlock = any(msg in error_text for msg in ['1205', 'deadlock', '40001', 'lock timeout'])
            if not is_deadlock or attempt == max_retries - 1:
                db.session.rollback()
                raise
            db.session.rollback()
            time.sleep(base_delay * (2 ** attempt) + random.uniform(0, 0.5))
    raise last_error

def atualizar_impedidos_service():
    # db_path = r"C:\Users\70462036103\Documents\Database1.accdb"
    db_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb"
    
    # Lista de ocorrências que geram impedimento
    lista_total_impedimento = [
        "Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado",
        "Afastamento - Servidor Aposentado Aguardando Movimentação para Goiás Previdência",
        "Aposentadoria Compulsória - Proporcional - Com paridade",
        "Aposentadoria Compulsória - Proporcional - Sem paridade",
        "Aposentadoria Voluntária - Integral - Com paridade",
        "Aposentadoria Voluntária - Integral - Sem paridade",
        "Aposentadoria Voluntária- Proporcional - Sem paridade",
        "Aposentadoria por invalidez - Integral - Sem paridade",
        "Aposentadoria por invalidez - Proporcional - Com paridade",
        "Aposentadoria por invalidez - Proporcional - Sem paridade",
        "Averbação de Tempo de Contribuição para Concessão de Aposentadoria",
        "Reversão de Aposentadoria",
        "Rescisão de Contrato Temporário (a termo)",
        "Exoneração a Pedido",
        "Falecimento",
        "Exoneração de Ofício",
        "Exclusão Administrativa",
        "Demissão",
        "Demissão - Lei 13.909",
        "Rescisão com Justa Causa por Iniciativa do Empregador",
        "Exclusão de Servidor Requisitado de Órgão Externo",
        "Posse em outro cargo inacumulável",
        "Desligamento - Transferência para Outro Órgão da Mesma Esfera de Governo",
        "Rescisão Antecipada do Contrato Temporário",
        "Vacância - Lei 10.460",
        "Renúncia de Proventos",
        "Exclusão Administrativa - GOIASPREV",
        "Rescisão Com Justa Causa por Iniciativa do Empregador - Compulsória",
        "Exclusão de Vínculo Comissionado para Manutenção da Vida Funcional do Servidor",
        "Cassação de Aposentadoria",
        "VINCULO_DESATIVADO",
        "VINCULO_NAO_ENCONTRADO"
    ]

# Conecta ao Access
    conn_str = f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={db_path};"
    engine_access = create_engine(f"access+pyodbc:///?odbc_connect={urllib.parse.quote_plus(conn_str)}")

    # 1. Busca dados do Access
    df_access = pd.read_sql("SELECT vinculo, ocorr FROM ResultadoBuscarAfastamentos", engine_access)
    if df_access.empty:
        return {"sucesso": 0, "message": "Nenhum dado no Access"}

    df_access['vinculo'] = df_access['vinculo'].astype(str).str.strip()
        
    # 2. Filtra e agrupa
    df_impedidos = df_access[df_access['ocorr'].isin(lista_total_impedimento)].copy()
    if df_impedidos.empty:
        return {"sucesso": 0, "message": "Nenhum impedimento encontrado"}

    dict_impedimentos = df_impedidos.groupby('vinculo')['ocorr'].apply(
        lambda x: ", ".join(sorted(list(set(x))))[:40]
    ).to_dict()

    # 3. Monta o Payload JSON
    payload_registros = [
        {"vinculo": vinc, "razao": razao} for vinc, razao in dict_impedimentos.items()
    ]

    # 4. Envia para a API (Usando POST)
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_horizontal/salvar_impedidos",
        json={"registros": payload_registros}
    )

    if response.status_code != 200:
        raise Exception(f"Erro ao comunicar com a API: {response.text}")

    return response.json()

    # engine_access = create_engine(f"access+pyodbc:///?odbc_connect={urllib.parse.quote_plus(f'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={db_path};')}")

    # try:
    #     # 1. Busca dados do Access
    #     df_access = pd.read_sql("SELECT vinculo, ocorr FROM ResultadoBuscarAfastamentos", engine_access)
    #     if df_access.empty:
    #         return 0

    #     df_access['vinculo'] = df_access['vinculo'].astype(str).str.strip()
         
    #     # 2. Filtra apenas as ocorrências impeditivas e agrupa por vínculo
    #     df_impedidos = df_access[df_access['ocorr'].isin(lista_total_impedimento)].copy()
    #     if df_impedidos.empty:
    #         return 0

    #     # Concatena múltiplas razões se houver e trunca em 40 chars
    #     dict_impedimentos = df_impedidos.groupby('vinculo')['ocorr'].apply(
    #         lambda x: ", ".join(sorted(list(set(x))))[:40]
    #     ).to_dict()

    #     # 3. Atualiza o SQL Server apenas onde impedido == 0
    #     if dict_impedimentos:
    #         def update_db():
    #             agora = datetime.now()
    #             count_atualizados = 0
    #             for vinc, razao in dict_impedimentos.items():
    #                 # Adicionada a condição 'AND impedido = 0' para preservar impedimentos existentes
    #                 result = db.session.execute(
    #                     text("""
    #                         UPDATE SGDP_SISTEMA_PROGRESSAO_HORIZONTAL 
    #                         SET impedido = 1, razao_impedido = :r, atualizado_em = :a 
    #                         WHERE vinculo = :v 
    #                         AND tipo_prof IN (1,2,3,4,5,6,7,8) 
    #                         AND impedido = 0
    #                     """),
    #                     {"r": razao, "a": agora, "v": vinc}
    #                 )
    #                 if result.rowcount > 0:
    #                     count_atualizados += 1
                
    #             db.session.commit()
    #             return count_atualizados

    #         return execute_with_retry(update_db)

    #     return 0

    # except Exception as e:
    #     db.session.rollback()
    #     raise e