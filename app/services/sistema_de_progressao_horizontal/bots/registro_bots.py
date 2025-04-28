import pyodbc
from datetime import datetime

def get_last_run_time(bot_name):
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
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
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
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
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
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
    
def get_tempo_afastamento_count():
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
    try:
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Contar o número de pessoas com afastamento
            cursor.execute("""
                SELECT COUNT(*) 
                FROM (
                    SELECT DISTINCT cpf FROM ResultadoBuscarAfastamentos
                ) As UniqueCpfs;
            """)
            afastamento_count = cursor.fetchone()[0]
            return afastamento_count
            
    except Exception as e:
        print(f"Error counting people with afastamentos: {str(e)}")
        return 0
