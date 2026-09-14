import pyodbc
from datetime import datetime
import pandas as pd
import os

def get_last_run_time(bot_name):
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # First check if table exists
            cursor.execute("""
                SELECT COUNT(*) 
                FROM MSysObjects 
                WHERE Name='BotExecutionLog' AND Type=1
            """)
            if cursor.fetchone()[0] == 0:
                return None
                
            cursor.execute("""
                SELECT last_run 
                FROM BotExecutionLog 
                WHERE bot_name = ?
            """, bot_name)
            row = cursor.fetchone()
            return row[0] if row else None
            
    except Exception as e:
        print(f"Error getting last run time: {str(e)}")
        return None

def get_record_count(table_name):
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    with pyodbc.connect(connection_string) as conn:
        try:
            cursor = conn.cursor()
            # Create table if it doesn't exist
            cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
            count = cursor.fetchone()[0]
            return count
        except Exception as e:
            print(f"Error counting records in {table_name}: {str(e)}")
            return 0

def get_busca_manual_count():
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Contar quantas pessoas foram processadas
            cursor.execute("""
                SELECT COUNT(*) FROM (
                    SELECT cpf FROM BuscarAfastamentos WHERE ok = 'ok' GROUP BY cpf
                ) AS grouped
            """)
            processed_count = cursor.fetchone()[0]
            
            return processed_count
            
    except Exception as e:
        print(f"Error counting processed people: {str(e)}")
        return 0

#  NOVA FUNÇÃO: Total de CPFs únicos (compatível com Access)
def get_busca_manual_total():
    """Retorna total de CPFs únicos na tabela BuscarAfastamentos"""
    #connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            #  Sintaxe compatível com Access
            cursor.execute("""
                SELECT COUNT(*) FROM (
                    SELECT cpf FROM BuscarAfastamentos GROUP BY cpf
                ) AS grouped
            """)
            return cursor.fetchone()[0]
    except Exception as e:
        print(f"Error counting total CPFs in BuscarAfastamentos: {str(e)}")
        return 0
    
def get_tempo_afastamento_count():
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            #  Sintaxe compatível com Access
            cursor.execute("""
                SELECT COUNT(*) 
                FROM (
                    SELECT cpf FROM ResultadoBuscarAfastamentos GROUP BY cpf
                ) AS UniqueCpfs
            """)
            afastamento_count = cursor.fetchone()[0]
            return afastamento_count
            
    except Exception as e:
        print(f"Error counting people with afastamentos: {str(e)}")
        return 0

#  NOVA FUNÇÃO: Total de CPFs únicos com afastamento (compatível com Access)
def get_tempo_afastamento_total():
    """Retorna total de CPFs únicos na tabela ResultadoBuscarAfastamentos"""
    # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            #  Sintaxe compatível com Access
            cursor.execute("""
                SELECT COUNT(*) FROM (
                    SELECT cpf FROM ResultadoBuscarAfastamentos GROUP BY cpf
                ) AS grouped
            """)
            return cursor.fetchone()[0]
    except Exception as e:
        print(f"Error counting total CPFs in ResultadoBuscarAfastamentos: {str(e)}")
        return 0
    
#  ATUALIZAR funções para cálculo de impacto
def get_calculo_impacto_count():
    """Retorna contagem de registros no arquivo RelatorioEstendidoPH.xlsx (excluindo cabeçalho)"""
    try:
        file_path = r"C:\Users\70462036103\Desktop\RelatorioEstendidoPH.xlsx"
        
        # Verificar se o arquivo existe
        import os
        if not os.path.exists(file_path):
            print(f"Arquivo não encontrado: {file_path}")
            return 0
        
        # Ler o arquivo Excel (pandas automaticamente pula o cabeçalho)
        df = pd.read_excel(file_path, engine="openpyxl")
        
        # Retornar o número de linhas (excluindo cabeçalho automaticamente)
        return len(df)
        
    except Exception as e:
        print(f"Error counting rows in RelatorioEstendidoPH.xlsx: {str(e)}")
        return 0

def get_calculo_impacto_total():
    """Retorna total de registros no arquivo RelatorioEstendidoPH.xlsx (mesmo que count)"""
    return get_calculo_impacto_count()