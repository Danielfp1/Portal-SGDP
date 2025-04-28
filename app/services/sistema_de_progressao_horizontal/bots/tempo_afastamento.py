import pandas as pd
import os
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.sql import text
import urllib
import sqlalchemy_access 
from dateutil.relativedelta import relativedelta

def calculo_tempo_afastamento():
    db_path = r"C:\Users\70462036103\Documents\Database1.accdb"
    prog_horizontal_path = r"C:\Users\70462036103\Desktop\ProgHorizontal.xlsx"
    dados_progressao_path = r"C:\Users\70462036103\Desktop\RelatorioEstendidoPH.xlsx"
    output_path = r"C:\Users\70462036103\Desktop\ContagemTempoAfastamento.xlsx"

    connection_string = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        f"DBQ={db_path};"
    )
    quoted_conn_str = urllib.parse.quote_plus(connection_string)
    engine = create_engine(f"access+pyodbc:///?odbc_connect={quoted_conn_str}")

    df_prog_full = pd.read_excel(prog_horizontal_path, engine="openpyxl", dtype={"vinculo": str})
    required_cols = {'cpf', 'vinculo'}
    if not required_cols.issubset(df_prog_full.columns):
        raise KeyError(f"Missing columns in ProgHorizontal: {required_cols - set(df_prog_full.columns)}")
    df_to_access = df_prog_full[['cpf', 'vinculo']]

    try:
        df_to_access.to_sql('BuscarAfastamentos', engine, if_exists='append', index=False)
        with engine.begin() as conn:
            conn.execute(text("UPDATE BuscarAfastamentos SET ok = NULL"))
    except Exception as e:
        print(f"Error pushing ProgHorizontal data: {e}")

    dados_progressao = pd.read_excel(dados_progressao_path, engine="openpyxl", dtype={"vinculo": str})
    dados_progressao['data_ultima_progressao'] = pd.to_datetime(
        dados_progressao['data_ultima_progressao'], format='%d/%m/%Y', errors='coerce'
    )
    dados_progressao['data_analise'] = pd.to_datetime(
        dados_progressao['data_analise'], format='%d/%m/%Y', errors='coerce'
    )

    df_vinculos = pd.read_sql("SELECT DISTINCT vinculo FROM ResultadoBuscarAfastamentos", engine)
    df_vinculos['vinculo'] = df_vinculos['vinculo'].astype(str).str.strip()

    df_afastamentos = pd.DataFrame(columns=['vinculo', 'total_dias', 'proxima_data_progressao', 'ocorrencias'])

    for _, row in df_vinculos.iterrows():
        vinculo_valor = row['vinculo']
        servidor = dados_progressao[dados_progressao['vinculo'].str.strip() == vinculo_valor]
        if servidor.empty:
            continue

        d_ultima = servidor['data_ultima_progressao'].iloc[0]
        d_analise = servidor['data_analise'].iloc[0]
        if pd.isna(d_ultima) or pd.isna(d_analise):
            continue

        data_inicio = d_ultima.to_pydatetime()
        data_fim = d_analise.to_pydatetime()

        query = f"""
            SELECT vinculo, inicio, fim, invalidado, ocorr
            FROM ResultadoBuscarAfastamentos
            WHERE vinculo = '{vinculo_valor}'
              AND fim >= #{data_inicio:%Y-%m-%d}#
              AND inicio <= #{data_fim:%Y-%m-%d}#
              AND ocorr IN (
                'Prorrogação de Licença por Motivo de Doença em Pessoa da Família sem Remuneração',
                'Licença para Tratar de Interesses Particulares',
                'Licença para Tratar de Interesses Particulares - Decisão Judicial',
                'Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado',
                'Suspende Remuneração'
              )
        """
    

        abs_df = pd.read_sql(query, engine)
        abs_df[['inicio','fim','invalidado']] = abs_df[['inicio','fim','invalidado']].apply(pd.to_datetime)

        intervals = []
        has_future = False
        for r in abs_df.itertuples():
            end_eff = r.fim if pd.isna(r.invalidado) or r.invalidado == datetime(1900,1,1) else r.invalidado
            start = max(r.inicio, data_inicio)
            end = min(end_eff, data_fim)
            if start < end:
                intervals.append((start, end))
            if r.fim > data_fim:
                has_future = True

        intervals.sort(key=lambda x: x[0])
        merged = []
        for seg in intervals:
            if not merged or seg[0] > merged[-1][1] + timedelta(days=1):
                merged.append(seg)
            else:
                merged[-1] = (merged[-1][0], max(merged[-1][1], seg[1]))

        total_dias = sum((seg[1] - seg[0]).days + 1 for seg in merged)

        if total_dias > 0:
            if has_future:
                prox_date = data_fim + timedelta(days=total_dias)
            else:
                prox_date = data_inicio + relativedelta(years=2) + timedelta(days=total_dias)
        else:  # total_dias == 0
            if has_future:
                query_future = f"""
                    SELECT MIN(inicio) as min_inicio
                    FROM ResultadoBuscarAfastamentos
                    WHERE vinculo = '{vinculo_valor}'
                      AND inicio > #{data_fim:%Y-%m-%d}#
                      AND (invalidado IS NULL OR invalidado = #1900-01-01#)
                      AND ocorr IN (
                        'Prorrogação de Licença por Motivo de Doença em Pessoa da Família sem Remuneração',
                        'Licença para Tratar de Interesses Particulares',
                        'Licença para Tratar de Interesses Particulares - Decisão Judicial',
                        'Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado',
                        'Suspende Remuneração'
                      )
                """
                min_inicio_df = pd.read_sql(query_future, engine)
                if not min_inicio_df.empty and pd.notna(min_inicio_df['min_inicio'].iloc[0]):
                    min_inicio = pd.to_datetime(min_inicio_df['min_inicio'].iloc[0])
                    calculo = (data_fim - min_inicio).days  # data_analise - inicio
                    prox_date = data_inicio + relativedelta(years=2) + timedelta(days=calculo)
                else:
                    prox_date = data_inicio + relativedelta(years=2)
            else:
                prox_date = data_inicio + relativedelta(years=2)

        ocorrencias = abs_df['ocorr'].unique()
        ocorrencias_str = ', '.join(ocorrencias)

        df_afastamentos.loc[len(df_afastamentos)] = [vinculo_valor, total_dias, prox_date, ocorrencias_str]
        print(f"Processed vinculo {vinculo_valor}: {total_dias} days, next prog {prox_date}")

    df_afastamentos.to_excel(output_path, index=False)

    # Update 'data_ultima_progressao' from ContagemTempoAfastamento.xlsx
    df_afastamentos.set_index('vinculo', inplace=True)
    dados_progressao.set_index('vinculo', inplace=True)
    dados_progressao['proxima_data_progressao'] = df_afastamentos['proxima_data_progressao']
    dados_progressao.reset_index(inplace=True)
    df_afastamentos.reset_index(inplace=True)

    mask = dados_progressao['proxima_data_progressao'].isna()
    dados_progressao.loc[mask, 'proxima_data_progressao'] = dados_progressao.loc[mask, 'data_ultima_progressao'].apply(
        lambda x: x + relativedelta(years=2) if pd.notna(x) else pd.NaT
    )

    # Save updated RelatorioEstendidoPH.xlsx
    with pd.ExcelWriter(dados_progressao_path, engine='xlsxwriter', datetime_format='DD/MM/YYYY') as writer:
        dados_progressao.to_excel(writer, index=False)
    print(f"Successfully saved to {dados_progressao_path}")

    # Copy proxima_data_progressao to ProgHorizontal.xlsx
    df_prog_full.set_index('vinculo', inplace=True)
    dados_progressao.set_index('vinculo', inplace=True)
    # df_prog_full['data_ultima_progressao'] = dados_progressao['proxima_data_progressao']
    df_prog_full['proxima_data_progressao'] = dados_progressao['proxima_data_progressao']
    df_prog_full.reset_index(inplace=True)
    dados_progressao.reset_index(inplace=True)

    # Save updated ProgHorizontal.xlsx
    with pd.ExcelWriter(prog_horizontal_path, engine='xlsxwriter', datetime_format='DD/MM/YYYY') as writer:
        df_prog_full.to_excel(writer, index=False)
    print(f"Successfully saved to {prog_horizontal_path}")

    print("All files updated successfully")
    return "Completed"
