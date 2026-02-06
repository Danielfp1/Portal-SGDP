# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para importar dados do arquivo Excel fcs_geral.xlsx e atualizar na tabela SGDP_SISTEMA_DE_FCS_GERAL 
   apenas quando o símbolo existir exatamente no banco.
"""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime
import numpy as np
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações globais
# =================================================================================================================================================================

CAMINHO_ARQUIVO = r"C:\Users\70462036103\Documents\fcs_geral.xlsx"

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def validar_arquivo_excel(caminho_arquivo):
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")
    if not caminho_arquivo.endswith('.xlsx'):
        raise ValueError("Arquivo deve ter extensão .xlsx")
    return True

def limpar_dados(valor):
    if isinstance(valor, pd.Series):
        if valor.empty:
            return None
        valor = valor.iloc[0]
    if pd.isna(valor) or valor is None:
        return None
    if isinstance(valor, str):
        valor_limpo = valor.strip()
        if valor_limpo in ['', '-', 'nan', 'NaN']:
            return None
        return valor_limpo
    if isinstance(valor, (int, float, np.number)):
        if pd.isna(valor) or np.isnan(valor):
            return None
        if isinstance(valor, (float, np.floating)) and valor == int(valor):
            return int(valor)
        return valor
    return str(valor).strip() if valor else None

def verificar_simbolo_existe(simbolo):
    """Verifica se o símbolo existe exatamente no banco de dados"""
    query = text("""
        SELECT COUNT(*) as total
        FROM SGDP_SISTEMA_DE_FCS_GERAL 
        WHERE simbolo = :simbolo
    """)
    resultado = db.session.execute(query, {'simbolo': simbolo}).first()
    return resultado.total > 0

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def importar_dados_excel():
    print("=== ATUALIZAÇÃO DE DADOS DO EXCEL COM MATCH EXATO ===")
    print(f"Arquivo: {CAMINHO_ARQUIVO}")

    try:
        validar_arquivo_excel(CAMINHO_ARQUIVO)

        # Lê apenas as colunas necessárias da planilha
        df = pd.read_excel(
            CAMINHO_ARQUIVO,
            sheet_name=1,
            usecols=["Denominação/ Tipologia", "Símbolo"]  # Removido "Código" já que não existe
        )

        processados = 0
        erros = 0
        matches_encontrados = 0
        sem_match = 0
        registros_atualizados = 0

        print(f"\nProcessando {len(df)} registros...")
        print("-" * 80)

        for index, row in df.iterrows():
            try:
                descricao = limpar_dados(row["Denominação/ Tipologia"])
                simbolo = limpar_dados(row["Símbolo"])

                # Debug
                print(f"Linha {index + 1}: descricao='{descricao}', simbolo='{simbolo}'")

                if not simbolo or not descricao:
                    print(f"Pulando linha {index + 1}: dados incompletos")
                    continue

                # Verifica se o símbolo existe exatamente no banco
                if not verificar_simbolo_existe(simbolo):
                    sem_match += 1
                    print(f"Símbolo não encontrado: '{simbolo}'")
                    continue

                matches_encontrados += 1
                print(f"MATCH EXATO: '{simbolo}'")

                # Atualiza todos os registros com esse símbolo
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                    SET 
                        descricao = :descricao,
                        atualizado_em = :atualizado_em
                    WHERE simbolo = :simbolo
                """)

                parametros = {
                    'descricao': descricao,
                    'simbolo': simbolo,  # Símbolo exato do Excel
                    'atualizado_em': datetime.now()
                }

                # Debug dos parâmetros
                print(f"Parâmetros: {parametros}")
                
                resultado = db.session.execute(query_update, parametros)
                linhas_afetadas = resultado.rowcount
                
                registros_atualizados += linhas_afetadas
                processados += 1

                print(f"  → {linhas_afetadas} registro(s) atualizado(s) para símbolo '{simbolo}'")

            except Exception as e:
                print(f"Erro ao processar linha {index + 1}: {e}")
                print(f"Dados da linha: descricao='{descricao if 'descricao' in locals() else 'N/A'}', simbolo='{simbolo if 'simbolo' in locals() else 'N/A'}'")
                erros += 1
                db.session.rollback()
                continue

        db.session.commit()
        
        print("-" * 80)
        print("=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"Total processado: {processados}")
        print(f"Registros atualizados: {registros_atualizados}")
        print(f"Matches encontrados: {matches_encontrados}")
        print(f"Sem correspondência: {sem_match}")
        print(f"Erros: {erros}")

    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        db.session.rollback()

# =================================================================================================================================================================
# Função para verificar símbolos antes da atualização
# =================================================================================================================================================================

def verificar_simbolos_excel():
    """Verifica quais símbolos do Excel existem no banco"""
    print("=== VERIFICAÇÃO DE SÍMBOLOS ===")
    
    try:
        # Lê o Excel
        df = pd.read_excel(
            CAMINHO_ARQUIVO,
            sheet_name=1,
            usecols=["Denominação/ Tipologia", "Símbolo"]
        )

        print(f"Verificando {len(df)} símbolos do Excel...")
        print("-" * 50)

        encontrados = 0
        nao_encontrados = 0

        for index, row in df.iterrows():
            simbolo = limpar_dados(row["Símbolo"])
            
            if not simbolo:
                continue

            existe = verificar_simbolo_existe(simbolo)
            
            if existe:
                print(f"✓ ENCONTRADO: '{simbolo}'")
                encontrados += 1
            else:
                print(f"✗ NÃO ENCONTRADO: '{simbolo}'")
                nao_encontrados += 1

        print("-" * 50)
        print(f"Símbolos encontrados: {encontrados}")
        print(f"Símbolos não encontrados: {nao_encontrados}")
        print(f"Total verificado: {encontrados + nao_encontrados}")

    except Exception as e:
        print(f"Erro na verificação: {e}")

# =================================================================================================================================================================
# Executor
# =================================================================================================================================================================

def executar_importacao_excel():
    from app.config.config import create_context
    app = create_context()
    with app.app_context():
        importar_dados_excel()

def executar_verificacao():
    """Executa apenas a verificação de símbolos"""
    from app.config.config import create_context
    app = create_context()
    with app.app_context():
        verificar_simbolos_excel()

if __name__ == "__main__":
    # Descomente a linha abaixo para verificar os símbolos primeiro
    # executar_verificacao()
    
    # Executa a atualização
    executar_importacao_excel()