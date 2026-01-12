import os
import sys
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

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

load_dotenv()

# LISTA EXATA DE TIPOS DE OCORRÊNCIA PARA VERIFICAR
TIPOS_PROGRESSAO = [
    'Progressão Horizontal - Instituidor de Pensão Previdenciária',
    'Progressão Horizontal por Antiguidade',
    'Progressão Horizontal por Merecimento',
    'Progressão Horizontal por Decisão Judicial',
    'Erro por Vício Administrativo - Progressão',
    'Progressão Horizontal - Magistério',
    'Progressão Horizontal por Antiguidade - UEG',
    'Progressão Horizontal por Merecimento - UEG',
    'Progressão Horizontal por Decisão Judicial - Instituidor de Pensão Previdenciária',
    'Progressão Horizontal por Merecimento - Agente Admin. Educacional'
]

def clean_vinculo_value(val):
    try:
        if pd.isna(val): return "0"
        return str(int(float(val)))
    except:
        return str(val).strip()

def analyze_irregular_progressions():
    print("=== INICIANDO ANÁLISE (APENAS A ÚLTIMA PROGRESSÃO) ===")
    
    try:
        # 1. Fetch Targets
        print("1. Buscando CPFs na tabela ProgressaoHorizontal...")
        targets_query = db.session.query(ProgressaoHorizontal.cpf, ProgressaoHorizontal.vinculo).all()
        
        if not targets_query: return

        df_targets = pd.DataFrame([{'cpf': row.cpf, 'vinculo_numero': row.vinculo} for row in targets_query])
        df_targets['vinculo_numero'] = df_targets['vinculo_numero'].apply(clean_vinculo_value)
        print(f"   Targets carregados: {len(df_targets)}")

        # 2. Fetch Vinculo Table
        print("2. Buscando tabela de Vínculos...")
        vinculos_query = db.session.query(Vinculo.id, Vinculo.vinculo).all()
        
        df_vinculos = pd.DataFrame([{'vinculo_id': row.id, 'vinculo_numero': row.vinculo} for row in vinculos_query])
        df_vinculos['vinculo_numero'] = df_vinculos['vinculo_numero'].apply(clean_vinculo_value)
        df_vinculos = df_vinculos.drop_duplicates(subset=['vinculo_numero'], keep='first')

        # 3. Fetch Ocorrencias
        print("3. Buscando histórico em SGDP_OCORRENCIAS...")
        history_query = db.session.query(
            Ocorrencia.identificador, 
            Ocorrencia.data_de_inicio,
            Ocorrencia.tipo_de_ocorrencia,
            Ocorrencia.vinculo_id
        ).filter(Ocorrencia.tipo_de_ocorrencia.in_(TIPOS_PROGRESSAO)).all()

        if not history_query: return

        df_history = pd.DataFrame([
            {
                'ocorrencia_id': row.identificador,
                'data_de_inicio': row.data_de_inicio,
                'tipo_de_ocorrencia': row.tipo_de_ocorrencia,
                'vinculo_id': row.vinculo_id
            }
            for row in history_query
        ])

        # 4. Merge
        print("4. Cruzando dados...")
        df_merged_1 = pd.merge(df_history, df_vinculos, on='vinculo_id', how='inner')
        df_final = pd.merge(df_merged_1, df_targets, on='vinculo_numero', how='inner')
        
        if df_final.empty: return

        # 5. Analyze Gaps (LOGIC CHANGED HERE)
        print("5. Analisando intervalos...")
        df_final['data_de_inicio'] = pd.to_datetime(df_final['data_de_inicio'])
        
        # Sort by Date ASCENDING (Oldest -> Newest)
        df_final = df_final.sort_values(by=['cpf', 'vinculo_numero', 'data_de_inicio'])

        # Calculate "Previous" for EVERY row (we need the history context)
        df_final['prev_data'] = df_final.groupby(['cpf', 'vinculo_numero'])['data_de_inicio'].shift(1)
        df_final['prev_id'] = df_final.groupby(['cpf', 'vinculo_numero'])['ocorrencia_id'].shift(1)
        df_final['prev_tipo'] = df_final.groupby(['cpf', 'vinculo_numero'])['tipo_de_ocorrencia'].shift(1)

        # ==============================================================================
        # CRITICAL CHANGE: KEEP ONLY THE LAST RECORD PER PERSON
        # ==============================================================================
        # This throws away all history except the most recent progression.
        # However, because we already calculated 'prev_data' above, 
        # the most recent row still "knows" about the one before it.
        df_latest_only = df_final.groupby(['cpf', 'vinculo_numero']).tail(1).copy()
        
        print(f"   Analisando apenas a última progressão de {len(df_latest_only)} servidores...")

        # Drop rows that have no previous history (First progression ever is always valid)
        df_check = df_latest_only.dropna(subset=['prev_data']).copy()

        # Calculate Diff
        df_check['diff_days'] = (df_check['data_de_inicio'] - df_check['prev_data']).dt.days
        TWO_YEARS_DAYS = 730 

        # Identify Irregularities ONLY on the latest record
        duplicates = df_check[df_check['diff_days'] == 0].copy()
        duplicates['tipo_irregularidade'] = 'DUPLICIDADE (Mesma Data)'

        early = df_check[(df_check['diff_days'] > 0) & (df_check['diff_days'] < TWO_YEARS_DAYS)].copy()
        early['tipo_irregularidade'] = 'PRECOCE (Menos de 2 anos)'

        result_df = pd.concat([duplicates, early])

        # 6. Export
        if result_df.empty:
            print("   Nenhuma irregularidade encontrada na última progressão!")
        else:
            print(f"   ENCONTRADAS {len(result_df)} IRREGULARIDADES ATUAIS.")
            
            report = result_df[[
                'cpf', 'vinculo_numero', 'tipo_irregularidade',
                'prev_data', 'data_de_inicio', 'diff_days',
                'prev_tipo', 'tipo_de_ocorrencia',
                'prev_id', 'ocorrencia_id'
            ]].copy()

            report.columns = [
                'CPF', 'Vinculo', 'Problema',
                'Data Anterior', 'Data Atual', 'Diferença (Dias)',
                'Ocorrência Anterior', 'Ocorrência Atual',
                'ID Anterior', 'ID Atual'
            ]

            report['Data Anterior'] = report['Data Anterior'].dt.strftime('%d/%m/%Y')
            report['Data Atual'] = report['Data Atual'].dt.strftime('%d/%m/%Y')

            output_file = os.path.join(os.path.expanduser('~'), 'Desktop', 'Relatorio_Retificacoes_Progressao.xlsx')
            report.to_excel(output_file, index=False)
            print(f"6. Relatório gerado: {output_file}")

    except Exception as e:
        print(f"ERRO CRÍTICO: {e}")
        import traceback
        traceback.print_exc()

def run_script():
    from flask import has_app_context
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        with app.app_context():
            analyze_irregular_progressions()
    else:
        analyze_irregular_progressions()

if __name__ == "__main__":
    run_script()