from datetime import datetime, time
import os
from dotenv import load_dotenv
import pandas as pd
from dateutil.relativedelta import relativedelta
import pyodbc
import traceback
import sys
import time
import random
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

# Import your Flask app and models
try:
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.config.db import db

data_agora = datetime.now()
load_dotenv()

# Ocorrências rhnet (Group = 'Afastamento')
afastamentos_permitidos = [
    'Licença para Tratar de Interesses Particulares',
    'Licença para Tratar de Interesses Particulares - Decisão Judicial',
    'Prorrogação de Licença por Motivo de Doença em Pessoa da Família sem Remuneração',
    'Suspende Remuneração',
    'Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado',
    'Afastamento - Servidor Aposentado Aguardando Movimentação para Goiás Previdência',
    'Aposentadoria Compulsória - Proporcional - Com paridade',
    'Aposentadoria Compulsória - Proporcional - Sem paridade',
    'Aposentadoria Voluntária - Integral - Com paridade',
    'Aposentadoria Voluntária - Integral - Sem paridade',
    'Aposentadoria Voluntária- Proporcional - Sem paridade',
    'Aposentadoria por invalidez - Integral - Sem paridade',
    'Aposentadoria por invalidez - Proporcional - Com paridade',
    'Aposentadoria por invalidez - Proporcional - Sem paridade',
    'Averbação de Tempo de Contribuição para Concessão de Aposentadoria',
    'Reversão de Aposentadoria',
    'Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo',
    'Afastamento para Exercício de Mandato Eletivo Com Opção pela Remuneração do Cargo Efetivo',
    'Suspensão Convertida em Multa - Ativo'
]

def execute_with_retry(query_func, max_retries=10, base_delay=1):
    """Execute a database query with retry logic for deadlocks."""
    last_error = None

    for attempt in range(max_retries):
        try:
            return query_func()
        except (DBAPIError, SQLAlchemyError, Exception) as e:
            last_error = e
            error_text = str(e).lower()
            is_deadlock = (
                '1205' in error_text or
                'deadlock' in error_text or
                '40001' in error_text or
                'lock timeout' in error_text or
                'transaction was deadlocked' in error_text
            )

            if not is_deadlock or attempt == max_retries - 1:
                raise

            delay = base_delay * (2 ** attempt) + random.uniform(0, 0.1)
            print(f"Deadlock detected, retrying in {delay:.2f} seconds (attempt {attempt + 1}/{max_retries})")
            time.sleep(delay)

    if last_error is not None:
        raise last_error
    return None


def _normalize_date(value):
    """Normalize date-like values to a datetime.date object when possible."""
    if value is None:
        return None

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime().date()

    if isinstance(value, datetime):
        return value.date()

    if hasattr(value, 'date') and callable(getattr(value, 'date')):
        try:
            normalized = value.date()
            if normalized is None or pd.isna(normalized):
                return None
            if isinstance(normalized, datetime):
                return normalized.date()
            return normalized
        except Exception:
            pass

    try:
        parsed = pd.to_datetime(value, errors='coerce')
        if pd.isna(parsed):
            return None
        if isinstance(parsed, pd.Timestamp):
            return parsed.to_pydatetime().date()
        return parsed.date() if hasattr(parsed, 'date') else parsed
    except Exception:
        return None


def _processar_dados():
    print("INICIANDO BUSCA MANUAL")
    
    try:
        # STEP 1: Read Excel
        excel_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'ProgHorizontal.xlsx')
        print(f"STEP 1: Lendo Excel: {excel_path}")
        df = pd.read_excel(excel_path, usecols=['cpf', 'vinculo'])
        
        # STEP 2: Load progressão data
        print("STEP 2: Carregando dados de progressão...")
        relatorio = pd.read_excel(
            os.path.expanduser(r'~/Desktop/RelatorioEstendidoPH.xlsx'),
            usecols=['cpf', 'vinculo', 'data_ultima_progressao', 'data_analise'],
            parse_dates=['data_ultima_progressao', 'data_analise']
        )

        datas_progressao = {
            (row['cpf'], str(int(row['vinculo']))): (
                row['data_ultima_progressao'], 
                row['data_analise']
            )
            for _, row in relatorio.iterrows()
        }
        
        # STEP 3: Setup Access database
        # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM BuscarAfastamentos")
            cursor.execute("DELETE FROM ResultadoBuscarAfastamentos")
            conn.commit()

            for _, row in df.iterrows():
                cursor.execute("INSERT INTO BuscarAfastamentos (cpf, vinculo, ok) VALUES (?, ?, NULL)", (row['cpf'], row['vinculo']))
            conn.commit()

            # STEP 4: Process each record
            print("STEP 4: Iniciando processamento...")
            processed_count = 0
            total_records = len(df)
            
            for index, row in df.iterrows():
                cpf = row['cpf']
                vinculo = row['vinculo']
                
                print(f"=== PROCESSANDO {processed_count + 1}/{total_records}: CPF: {cpf}, Vínculo: {vinculo} ===")
                
                df_afastamentos_completo = pd.DataFrame(columns=["cpf", "vinculo", "ocorrencia", "inicio", "fim", "invalidado"])
                
                key = (cpf, str(vinculo))
                data_ultima_progressao, data_analise = datas_progressao.get(key, (None, None))
                
                # ==============================================================================
                # STEP 4.1: Find ProgressaoHorizontal (To get Dates)
                # ==============================================================================
                # def query_ph():
                #     return ProgressaoHorizontal.query.filter_by(cpf=cpf, vinculo=vinculo).first()

                def query_ph():
                    return ProgressaoHorizontal.query.with_hint(ProgressaoHorizontal, "WITH (NOLOCK)")\
                        .filter_by(cpf=cpf, vinculo=vinculo).first()
                
                progressao_obj = execute_with_retry(query_ph)
                
                # ==============================================================================
                # STEP 4.2: Find Vinculo Object (To get ID for Ocorrencias)
                # ==============================================================================
                # def query_vinculo_obj():
                #     return Vinculo.query.filter_by(vinculo=vinculo).first()

                def query_vinculo_obj():
                    return Vinculo.query.with_hint(Vinculo, "WITH (NOLOCK)")\
                        .filter_by(vinculo=vinculo).first()
                
                vinculo_obj = execute_with_retry(query_vinculo_obj)
                
                if not vinculo_obj:
                    print(f"Objeto Vinculo {vinculo} não encontrado na tabela Vinculo")
                    cursor.execute("""
                        INSERT INTO ResultadoBuscarAfastamentos (cpf, vinculo, ocorr, inicio, fim, invalidado) 
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (cpf, vinculo, "VINCULO_NAO_ENCONTRADO", None, None, None))
                    cursor.execute("UPDATE BuscarAfastamentos SET ok = 'ok' WHERE cpf = ? AND vinculo = ?", (cpf, vinculo))
                    conn.commit()
                    processed_count += 1
                    continue

                real_vinculo_id = vinculo_obj.id

                # Check deactivated
                vinculo_desativado = False
                if vinculo_obj.data_fim:
                    data_fim_date = vinculo_obj.data_fim.date() if hasattr(vinculo_obj.data_fim, 'date') else vinculo_obj.data_fim
                    if data_fim_date < datetime.now().date():
                        vinculo_desativado = True
                        df_afastamentos_completo = pd.concat([df_afastamentos_completo, pd.DataFrame([{
                            "cpf": cpf,
                            "vinculo": vinculo,
                            "ocorrencia": "VINCULO_DESATIVADO",
                            "inicio": vinculo_obj.data_fim,
                            "fim": None,
                            "invalidado": None
                        }])], ignore_index=True)
                
                # STEP 4.3: Data Corte Logic
                data_progressao_db = progressao_obj.data_ultima_progressao if progressao_obj else None
                
                data_corte = None
                if data_ultima_progressao and not pd.isna(data_ultima_progressao):
                    data_corte = data_ultima_progressao.date() if hasattr(data_ultima_progressao, 'date') else data_ultima_progressao
                elif data_progressao_db:
                    data_corte = data_progressao_db.date() if hasattr(data_progressao_db, 'date') else data_progressao_db
                elif data_analise and not pd.isna(data_analise):
                    data_analise_date = data_analise.date() if hasattr(data_analise, 'date') else data_analise
                    data_corte = data_analise_date - relativedelta(years=2)
                
                data_corte_date = _normalize_date(data_corte)
                print(f"Data corte: {data_corte_date}")
                
                # ==============================================================================
                # STEP 4.4: Query SPECIFIC AFASTAMENTOS (Group = 'Afastamento')
                # ==============================================================================
                # def query_afastamentos():
                #     return Ocorrencia.query\
                #         .filter(Ocorrencia.vinculo_id == real_vinculo_id)\
                #         .filter(Ocorrencia.tipo_de_ocorrencia.in_(afastamentos_permitidos))\
                #         .filter(Ocorrencia.grupo_de_ocorrencia == 'Afastamento')\
                #         .all()
                def query_afastamentos():
                    return Ocorrencia.query.with_hint(Ocorrencia, "WITH (NOLOCK)")\
                        .filter(Ocorrencia.vinculo_id == real_vinculo_id)\
                        .filter(Ocorrencia.tipo_de_ocorrencia.in_(afastamentos_permitidos))\
                        .filter(Ocorrencia.grupo_de_ocorrencia == 'Afastamento')\
                        .all()
                
                afastamentos = execute_with_retry(query_afastamentos)
                print(f"Afastamentos encontrados: {len(afastamentos)}")

                for ocorrencia in afastamentos:
                    ocorrencia_inicio_date = _normalize_date(ocorrencia.data_de_inicio)
                    if ocorrencia_inicio_date and data_corte_date and ocorrencia_inicio_date <= data_corte_date:
                        continue

                    df_afastamentos_completo = pd.concat([df_afastamentos_completo, pd.DataFrame([{
                        "cpf": cpf,
                        "vinculo": vinculo,
                        "ocorrencia": ocorrencia.tipo_de_ocorrencia,
                        "inicio": ocorrencia.data_de_inicio,
                        "fim": ocorrencia.data_de_termino,
                        "invalidado": ocorrencia.data_de_invalidacao
                    }])], ignore_index=True)

                # ==============================================================================
                # STEP 4.5: Query ALL EXCLUSOES (Group = 'Exclusao')
                # ==============================================================================
                # def query_exclusoes():
                #     return Ocorrencia.query\
                #         .filter(Ocorrencia.vinculo_id == real_vinculo_id)\
                #         .filter(Ocorrencia.grupo_de_ocorrencia == 'Exclusao')\
                #         .filter((Ocorrencia.data_de_termino.is_(None)) | (Ocorrencia.data_de_termino == datetime(1900, 1, 1).date()))\
                #         .filter((Ocorrencia.data_de_invalidacao.is_(None)) | (Ocorrencia.data_de_invalidacao == datetime(1900, 1, 1).date()))\
                #         .all()
                def query_exclusoes():
                    return Ocorrencia.query.with_hint(Ocorrencia, "WITH (NOLOCK)")\
                        .filter(Ocorrencia.vinculo_id == real_vinculo_id)\
                        .filter(Ocorrencia.grupo_de_ocorrencia == 'Exclusao')\
                        .filter((Ocorrencia.data_de_termino.is_(None)) | (Ocorrencia.data_de_termino == datetime(1900, 1, 1).date()))\
                        .filter((Ocorrencia.data_de_invalidacao.is_(None)) | (Ocorrencia.data_de_invalidacao == datetime(1900, 1, 1).date()))\
                        .all()
                
                exclusoes = execute_with_retry(query_exclusoes)
                print(f"Exclusões encontradas: {len(exclusoes)}")
                
                for ocorrencia in exclusoes:
                    ocorrencia_inicio_date = _normalize_date(ocorrencia.data_de_inicio)
                    if ocorrencia_inicio_date and data_corte_date and ocorrencia_inicio_date <= data_corte_date:
                        continue
                    
                    df_afastamentos_completo = pd.concat([df_afastamentos_completo, pd.DataFrame([{
                        "cpf": cpf,
                        "vinculo": vinculo,
                        "ocorrencia": ocorrencia.tipo_de_ocorrencia,
                        "inicio": ocorrencia.data_de_inicio,
                        "fim": ocorrencia.data_de_termino,
                        "invalidado": ocorrencia.data_de_invalidacao
                    }])], ignore_index=True)
                
                # If no records found
                if len(df_afastamentos_completo) == 0 and not vinculo_desativado:
                    df_afastamentos_completo = pd.concat([df_afastamentos_completo, pd.DataFrame([{
                        "cpf": cpf,
                        "vinculo": vinculo,
                        "ocorrencia": "SEM_OCORRENCIAS",
                        "inicio": None,
                        "fim": None,
                        "invalidado": None
                    }])], ignore_index=True)
                
                # ==============================================================================
                # STEP 4.6: AGGREGATE AND WRITE (1 Line per Vinculo)
                # ==============================================================================
                if len(df_afastamentos_completo) > 0:
                    # 1. Aggregate the names (unique values only)
                    # Example: "VINCULO_DESATIVADO + Licença X"
                    unique_ocorrencias = df_afastamentos_completo['ocorrencia'].unique()
                    texto_agregado = " + ".join(unique_ocorrencias)
                    
                    # 2. Determine which dates to use
                    # We sort by start date descending, so the first row is the most recent occurrence
                    # This ensures the dates match the most relevant/recent event
                    df_afastamentos_completo['temp_sort_date'] = pd.to_datetime(df_afastamentos_completo['inicio'], errors='coerce')
                    df_sorted = df_afastamentos_completo.sort_values(by='temp_sort_date', ascending=False)
                    
                    # Pick the top row for dates
                    row_ref = df_sorted.iloc[0]
                    
                    # Format dates
                    inicio_str = row_ref["inicio"].strftime("%Y-%m-%d") if row_ref["inicio"] and not pd.isna(row_ref["inicio"]) else None
                    if inicio_str is None and hasattr(row_ref["inicio"], 'date') and row_ref["inicio"]: inicio_str = row_ref["inicio"].date().strftime("%Y-%m-%d")
                        
                    fim_str = row_ref["fim"].strftime("%Y-%m-%d") if row_ref["fim"] and not pd.isna(row_ref["fim"]) else None
                    if fim_str is None and hasattr(row_ref["fim"], 'date') and row_ref["fim"]: fim_str = row_ref["fim"].date().strftime("%Y-%m-%d")

                    invalidado_str = row_ref["invalidado"].strftime("%Y-%m-%d") if row_ref["invalidado"] and not pd.isna(row_ref["invalidado"]) else None
                    if invalidado_str is None and hasattr(row_ref["invalidado"], 'date') and row_ref["invalidado"]: invalidado_str = row_ref["invalidado"].date().strftime("%Y-%m-%d")

                    # 3. Insert ONE aggregated record
                    cursor.execute("""
                        INSERT INTO ResultadoBuscarAfastamentos (cpf, vinculo, ocorr, inicio, fim, invalidado) 
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (cpf, vinculo, texto_agregado, inicio_str, fim_str, invalidado_str))
                
                cursor.execute("UPDATE BuscarAfastamentos SET ok = 'ok' WHERE cpf = ? AND vinculo = ?", (cpf, vinculo))
                conn.commit()
                
                processed_count += 1
                print(f"Processado {processed_count}/{total_records}")

    except Exception as e:
        print(f"Error: {e}")
        print(f"Traceback: {traceback.format_exc()}")
        raise

def buscar_rh_multiprocessamento():
    from flask import has_app_context
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        with app.app_context():
            return _processar_dados()
    else:
        return _processar_dados()