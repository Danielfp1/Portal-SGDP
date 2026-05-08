# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para importar dados do arquivo Excel fcs_geral.xlsx e inserir na tabela SGDP_SISTEMA_DE_FCS_GERAL 
   apenas quando o símbolo já existir no banco (com correspondência aproximada).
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
import re
from difflib import SequenceMatcher

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações globais
# =================================================================================================================================================================

CAMINHO_ARQUIVO = r"C:\Users\70462036103\Documents\nome_fcs_geral.xlsx"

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

def normalizar_simbolo(simbolo):
    """Normaliza o símbolo removendo variações comuns e padronizando formato"""
    if not simbolo:
        return ""
    
    # Remove espaços extras
    simbolo = re.sub(r'\s+', ' ', simbolo.strip())
    
    # Remove padrões como "- VAR -" seguido de números
    simbolo = re.sub(r'\s*-\s*VAR\s*-?\s*\d*\s*$', '', simbolo, flags=re.IGNORECASE)
    
    # Remove apenas números no final precedidos por hífen e espaço
    simbolo = re.sub(r'\s*-\s*\d+\s*$', '', simbolo)
    
    # NOVA CORREÇÃO: Padroniza espaços antes de números romanos para hífens
    # Converte "FCAE I" para "FCAE-I", "FCAE II" para "FCAE-II", etc.
    simbolo = re.sub(r'\s+(I{1,3}|IV|V|VI{0,3}|IX|X|XI{0,3})(\s|$)', r'-\1\2', simbolo)
    
    # NOVA CORREÇÃO: Padroniza espaços entre letras e números para hífens
    # Converte "FCAE 1" para "FCAE-1", etc.
    simbolo = re.sub(r'\s+(\d+)', r'-\1', simbolo)
    
    # Remove espaços extras que podem ter sobrado
    simbolo = re.sub(r'\s+', ' ', simbolo.strip())
    
    return simbolo.strip()

# def normalizar_simbolo(simbolo):
#     """Normaliza o símbolo removendo variações comuns"""
#     if not simbolo:
#         return ""
    
#     # Remove espaços extras
#     simbolo = re.sub(r'\s+', ' ', simbolo.strip())
    
#     # Remove padrões como "- VAR -" seguido de números
#     simbolo = re.sub(r'\s*-\s*VAR\s*-?\s*\d*\s*$', '', simbolo, flags=re.IGNORECASE)
    
#     # Remove apenas números no final precedidos por hífen e espaço
#     simbolo = re.sub(r'\s*-\s*\d+\s*$', '', simbolo)
    
#     return simbolo.strip()

def calcular_similaridade(str1, str2):
    """Calcula a similaridade entre duas strings usando SequenceMatcher"""
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

def encontrar_simbolo_similar(simbolo_excel, simbolos_banco, threshold=0.85):
    """
    Encontra o símbolo mais similar no banco de dados
    
    Args:
        simbolo_excel: Símbolo do Excel
        simbolos_banco: Lista de tuplas (id, simbolo) do banco
        threshold: Limite mínimo de similaridade (0.85 = 85%)
    
    Returns:
        Tupla (id, simbolo_banco, similaridade) ou None se não encontrar match
    """
    simbolo_excel_normalizado = normalizar_simbolo(simbolo_excel)
    
    melhor_match = None
    melhor_similaridade = 0
    
    for id_simbolo, simbolo_banco in simbolos_banco:
        simbolo_banco_normalizado = normalizar_simbolo(simbolo_banco)
        
        # Testa correspondência exata primeiro
        if simbolo_excel_normalizado == simbolo_banco_normalizado:
            return (id_simbolo, simbolo_banco, 1.0)
        
        # Calcula similaridade
        similaridade = calcular_similaridade(simbolo_excel_normalizado, simbolo_banco_normalizado)
        
        if similaridade > melhor_similaridade and similaridade >= threshold:
            melhor_similaridade = similaridade
            melhor_match = (id_simbolo, simbolo_banco, similaridade)
    
    return melhor_match

def obter_todos_simbolos_banco():
    """Obtém todos os símbolos únicos do banco de dados"""
    query = text("""
        SELECT DISTINCT id, simbolo 
        FROM SGDP_SISTEMA_DE_FCS_GERAL 
        WHERE simbolo IS NOT NULL AND simbolo != ''
    """)
    resultado = db.session.execute(query).fetchall()
    return [(row.id, row.simbolo) for row in resultado]

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def importar_dados_excel():
    try:
        validar_arquivo_excel(CAMINHO_ARQUIVO)

        # Obtém todos os símbolos do banco uma única vez
        print("Carregando símbolos do banco de dados...")
        simbolos_banco = obter_todos_simbolos_banco()
        print(f"Encontrados {len(simbolos_banco)} símbolos únicos no banco.")

        # Lê apenas as colunas necessárias da planilha
        df = pd.read_excel(
            CAMINHO_ARQUIVO,
            sheet_name=0,
            usecols=["Código", "Símbolo", "Status"]
        )

        # Filtra apenas Status = "Ativo"
        df = df[df["Status"].astype(str).str.strip().str.lower() == "ativo"]

        if df.empty:
            print("Nenhum registro com Status = 'Ativo' encontrado.")
            return

        processados = 0
        erros = 0
        matches_exatos = 0
        matches_aproximados = 0
        sem_match = 0

        print(f"\nProcessando {len(df)} registros...")
        print("-" * 80)

        for index, row in df.iterrows():
            try:
                codigo = limpar_dados(row["Código"])
                descricao = limpar_dados(row["Descrição"])
                simbolo = limpar_dados(row["Símbolo"])

                if not simbolo or not codigo or not descricao:
                    continue

                # Procura correspondência (exata ou aproximada)
                match_result = encontrar_simbolo_similar(simbolo, simbolos_banco)

                if not match_result:
                    sem_match += 1
                    print(f"Sem match: '{simbolo}'")
                    continue

                id_match, simbolo_match, similaridade = match_result

                # Classifica o tipo de match
                if similaridade == 1.0:
                    matches_exatos += 1
                    tipo_match = "EXATO"
                else:
                    matches_aproximados += 1
                    tipo_match = f"APROXIMADO ({similaridade:.2%})"

                print(f"{tipo_match}: '{simbolo}' -> '{simbolo_match}'")

                # Prepara os dados para inserção
                # INSERT:
                # query_insert = text("""
                #     INSERT INTO SGDP_SISTEMA_DE_FCS_GERAL (
                #         cod, descricao, lotacao, tabela_origem,
                #         qtd_total, valor_unitario, simbolo, fixa,
                #         movimentacao_qtd, criado_em, atualizado_em
                #     ) VALUES (
                #         :cod, :descricao, :lotacao, :tabela_origem,
                #         :qtd_total, :valor_unitario, :simbolo, :fixa,
                #         :movimentacao_qtd, :criado_em, :atualizado_em
                #     )
                # """)

                # UPDATE:
                query_insert = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                    SET 
                        cod = :cod,
                        descricao = :descricao,
                        atualizado_em = :atualizado_em
                    WHERE simbolo = :simbolo
                """)

                # Insere o novo registro usando o símbolo original do Excel
                # Parametro para insert:
                # parametros = {
                #     'cod': codigo,
                #     'descricao': descricao,
                #     'lotacao': '',
                #     'tabela_origem': '',
                #     'qtd_total': '',
                #     'valor_unitario': '',
                #     'simbolo': simbolo_match,  # Mantém o símbolo do SQLServer
                #     'fixa': False,
                #     'movimentacao_qtd': '',
                #     'criado_em': datetime.now(),
                #     'atualizado_em': datetime.now()
                # }

                # Parametro para update
                parametros = {
                    'cod': codigo,
                    'descricao': descricao,
                    'atualizado_em': datetime.now()
                }

                db.session.execute(query_insert, parametros)
                processados += 1

            except Exception as e:
                print(f"Erro ao processar linha {index + 1}: {e}")
                erros += 1
                db.session.rollback()
                continue

        db.session.commit()
        
        print("-" * 80)
        print("=== RESUMO DA IMPORTAÇÃO ===")
        print(f"Total processado: {processados}")
        print(f"Matches exatos: {matches_exatos}")
        print(f"Matches aproximados: {matches_aproximados}")
        print(f"Sem correspondência: {sem_match}")
        print(f"Erros: {erros}")

    except Exception as e:
        print(f"Erro geral na importação: {e}")
        db.session.rollback()

# =================================================================================================================================================================
# Função para testar correspondências
# =================================================================================================================================================================

def testar_correspondencias():
    """Função para testar as correspondências sem inserir dados"""
    print("=== TESTE DE CORRESPONDÊNCIAS ===")
    
    try:
        # Exemplos de teste baseados nos seus casos
        simbolos_teste = [
            "FCEGE - 1",
            "FCEGE-CEPI - 1", 
            "FCESECAF - 1",
            "FCESECAF-CEPI - 3"
        ]
        
        simbolos_excel = [
            "FCEGE-CEPI - VAR - 1",
            "FCESECAF - VAR -1",
            "FCESECAF-CEPI - VAR -3"
        ]
        
        # Simula símbolos do banco
        simbolos_banco = [(i, simbolo) for i, simbolo in enumerate(simbolos_teste)]
        
        print("Testando correspondências:")
        print("-" * 50)
        
        for simbolo_excel in simbolos_excel:
            match_result = encontrar_simbolo_similar(simbolo_excel, simbolos_banco)
            
            if match_result:
                _, simbolo_match, similaridade = match_result
                print(f"'{simbolo_excel}' -> '{simbolo_match}' ({similaridade:.2%})")
            else:
                print(f"'{simbolo_excel}' -> SEM MATCH")
                
    except Exception as e:
        print(f"Erro no teste: {e}")

# =================================================================================================================================================================
# Executor
# =================================================================================================================================================================

def executar_importacao_excel():
    from app.config.config import create_context
    app = create_context()
    with app.app_context():
        importar_dados_excel()

def executar_teste():
    """Executa apenas os testes de correspondência"""
    testar_correspondencias()

if __name__ == "__main__":
    # Descomente a linha abaixo para testar as correspondências primeiro
    # executar_teste()
    
    # Executa a importação
    executar_importacao_excel()