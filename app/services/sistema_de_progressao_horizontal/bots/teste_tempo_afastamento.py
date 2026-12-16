import pandas as pd
import os
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, Table, MetaData, select
from sqlalchemy.sql import text
import urllib
import sqlalchemy_access 
from dateutil.relativedelta import relativedelta
from collections import Counter
from app.config.db import db
from app.models.base.Vinculo import Vinculo


OCORRENCIAS_VIEW_LISTA = [
    'Acompanhamento de Cônjuge',
    'Aposentadoria Compulsório',
    'Aposentadoria Judicial',
    'Aposentadoria por Incapacidade',
    'Aposentadoria por Invalidez',
    'Aposentadoria Voluntária',
    'Cessão de Servidor com Ônus para o Estado - TRE',
    'Cessão de Servidor para Órgão do Sistema sem Ônus para Origem',
    'Cessão de Servidor sem Ônus para o Estado Mediante Ressarcimento pelo Cessionário - Órgão Externo',
    'Disposição de Servidor com Ônus para o Tesouro - Empresas Públicas e Sociedades de Economia Mista do Poder Executivo (finalizada)',
    'Disposição de Servidor sem Ônus para Origem - Órgãos e Entidades do Poder Executivo',
    'Falecimento',
    'Licença para Desempenho de Mandato Classista - Lei 13.909',
    'Readaptado',
    'Requisição de Servidor de Órgão Externo com Ônus para o Estado',
    'Requisição de Servidor de Órgão Externo sem Ônus para o Estado',
    'Requisição de Servidor de Órgão Externo sem Ônus para o Estado e recebendo proventos',
    'Ressarcimento - Servidor Requisitado de Órgão Externo',
    'Servidor devolvido para Órgão de Origem',
    'Suposto Abandono'
]


def calculo_tempo_afastamento():
    db_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb"
    prog_horizontal_path = r"C:\Users\70462036103\Desktop\ProgHorizontal.xlsx"
    dados_progressao_path = r"C:\Users\70462036103\Desktop\RelatorioEstendidoPH.xlsx"
    output_path = r"C:\Users\70462036103\Desktop\ContagemTempoAfastamento.xlsx"

    hoje_data = date.today()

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
    df_vinculos['vinculo'] = df_vinculos['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

    dados_progressao['vinculo'] = dados_progressao['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    df_prog_full['vinculo'] = df_prog_full['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

    # Prepara consulta de data_fim dos vinculos no banco de dados principal
    todos_vinculos_str = [v for v in df_vinculos['vinculo'].dropna().unique().tolist() if v]
    dict_vinculo_data_fim = {}
    
    if todos_vinculos_str:
        try:
            # Consulta em lotes para respeitar o limite de 2.100 parâmetros do SQL Server / ODBC
            chunk_size = 1000
            for i in range(0, len(todos_vinculos_str), chunk_size):
                lote = todos_vinculos_str[i:i + chunk_size]
                v_objs = db.session.query(Vinculo.vinculo, Vinculo.data_fim)\
                    .filter(Vinculo.vinculo.in_(lote))\
                    .all()
                for v_code, dfim in v_objs:
                    dict_vinculo_data_fim[str(v_code).strip()] = dfim
        except Exception as e_db:
            print(f"Aviso: Nao foi possivel carregar data_fim dos vinculos via DB: {e_db}")

    df_afastamentos = pd.DataFrame(columns=['vinculo', 'total_dias', 'proxima_data_progressao', 'ocorrencias'])

    for _, row in df_vinculos.iterrows():
        vinculo_valor = row['vinculo']

        # VERIFICACAO 1: Checar se o vinculo esta ativo no banco
        dt_fim_v = dict_vinculo_data_fim.get(vinculo_valor)
        is_desativado = False
        if dt_fim_v is not None:
            dt_fim_obj = dt_fim_v.date() if isinstance(dt_fim_v, datetime) else dt_fim_v
            if dt_fim_obj <= hoje_data:
                is_desativado = True

        if is_desativado:
            df_afastamentos.loc[len(df_afastamentos)] = [
                vinculo_valor, 
                0, 
                pd.NaT, 
                'VINCULO DESATIVADO'
            ]
            continue

        servidor = dados_progressao[dados_progressao['vinculo'].str.strip() == vinculo_valor]
        if servidor.empty:
            continue

        d_ultima = servidor['data_ultima_progressao'].iloc[0]
        d_analise = servidor['data_analise'].iloc[0]
        if pd.isna(d_ultima) or pd.isna(d_analise):
            continue

        data_inicio = d_ultima.to_pydatetime()
        data_fim = d_analise.to_pydatetime()

        query_todas_ocorrencias = f"""
            SELECT vinculo, inicio, fim, invalidado, ocorr
            FROM ResultadoBuscarAfastamentos
            WHERE vinculo = '{vinculo_valor}'
        """

        abs_df_todas = pd.read_sql(query_todas_ocorrencias, engine)

        if not abs_df_todas.empty:
            todas_ocorrencias_lista = abs_df_todas['ocorr'].tolist()
            ocorrencias_count = Counter(todas_ocorrencias_lista)
            
            ocorrencias_formatadas = []
            for ocorr, count in ocorrencias_count.items():
                if count > 1:
                    ocorrencias_formatadas.append(f"{ocorr} ({count}x)")
                else:
                    ocorrencias_formatadas.append(ocorr)
            
            todas_ocorrencias_str = ', '.join(ocorrencias_formatadas)
        else:
            todas_ocorrencias_lista = []
            todas_ocorrencias_str = ""

        # VERIFICACAO 2: Ocorrencias especiais
        ocorrencias_especiais = ['CPF INEXISTENTE', 'VINCULO DESATIVADO']
        tem_ocorrencia_especial = any(ocorr in todas_ocorrencias_lista for ocorr in ocorrencias_especiais)
        
        if tem_ocorrencia_especial:
            total_dias = 0
            prox_date = pd.NaT
            ocorrencias_finais = todas_ocorrencias_str
            
            df_afastamentos.loc[len(df_afastamentos)] = [
                vinculo_valor, 
                total_dias, 
                prox_date, 
                ocorrencias_finais
            ]
            continue

        query_calculo = f"""
            SELECT vinculo, inicio, fim, invalidado, ocorr
            FROM ResultadoBuscarAfastamentos
            WHERE vinculo = '{vinculo_valor}'
            AND (
                (fim >= #{data_inicio:%Y-%m-%d}# AND inicio <= #{data_fim:%Y-%m-%d}#)
                OR 
                (inicio > #{data_fim:%Y-%m-%d}# AND ocorr LIKE '%Aposentadoria%')
                OR
                (inicio >= #{data_inicio:%Y-%m-%d}# AND inicio <= #{data_fim:%Y-%m-%d}#)
                OR
                (ocorr = 'Exclusão do Serviço')
                OR
                (ocorr = 'Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado')
                OR
                (ocorr = 'Suspende Remuneração')
            )
        """

        abs_df_calculo = pd.read_sql(query_calculo, engine)

        intervals = []
        ocorrencias_que_contam = []

        if not abs_df_calculo.empty:
            try:
                abs_df_calculo[['inicio','fim','invalidado']] = abs_df_calculo[['inicio','fim','invalidado']].apply(pd.to_datetime, errors='coerce')
            except Exception as e:
                pass

            for r in abs_df_calculo.itertuples():
                if pd.isna(r.inicio):
                    continue
                
                if pd.isna(r.fim):
                    if r.inicio >= data_inicio and r.inicio <= data_fim:
                        end_date = data_fim
                        start_date = max(r.inicio, data_inicio)
                        intervals.append((start_date, end_date))
                        ocorrencias_que_contam.append(r.ocorr)
                    continue
                
                end_eff = r.fim if pd.isna(r.invalidado) or r.invalidado == datetime(1900,1,1) else r.invalidado
                start = max(r.inicio, data_inicio)
                end = min(end_eff, data_fim)
                
                if start < end:
                    intervals.append((start, end))
                    ocorrencias_que_contam.append(r.ocorr)

        # SEGUNDA CAMADA: Fallback para consultar a view ocorrencias_servidor se sem ocorrencias
        if not ocorrencias_que_contam and not todas_ocorrencias_str:
            try:
                sql_view = text("""
                    SELECT codigo_vinculo, dc_ocorrencia, dt_inicio, dt_fim 
                    FROM ocorrencias_servidor 
                    WHERE CAST(codigo_vinculo AS VARCHAR) = :v_cod
                    AND dc_ocorrencia IN :ocorrencias_validas
                """)
                res_view = db.session.execute(
                    sql_view, 
                    {
                        "v_cod": str(vinculo_valor), 
                        "ocorrencias_validas": tuple(OCORRENCIAS_VIEW_LISTA)
                    }
                ).fetchall()

                if res_view:
                    ocorr_view_lista = []
                    for row_v in res_view:
                        dc = row_v.dc_ocorrencia
                        ocorr_view_lista.append(dc)
                        
                        dt_in = row_v.dt_inicio
                        dt_fi = row_v.dt_fim
                        
                        if dt_in is not None:
                            dt_in_dt = dt_in if isinstance(dt_in, datetime) else datetime.combine(dt_in, datetime.min.time())
                            dt_fi_dt = dt_fi if (dt_fi and isinstance(dt_fi, datetime)) else (datetime.combine(dt_fi, datetime.min.time()) if dt_fi else data_fim)
                            
                            start_v = max(dt_in_dt, data_inicio)
                            end_v = min(dt_fi_dt, data_fim)
                            if start_v < end_v:
                                intervals.append((start_v, end_v))
                                ocorrencias_que_contam.append(dc)

                    if ocorr_view_lista:
                        v_count = Counter(ocorr_view_lista)
                        todas_ocorrencias_str = ', '.join([f"{k} ({v}x)" if v > 1 else k for k, v in v_count.items()])
            except Exception as e_view:
                print(f"Aviso: Erro ao buscar ocorrencias_servidor para vinculo {vinculo_valor}: {e_view}")

        intervals.sort(key=lambda x: x[0])
        merged = []
        for seg in intervals:
            if not merged or seg[0] > merged[-1][1] + timedelta(days=1):
                merged.append(seg)
            else:
                merged[-1] = (merged[-1][0], max(merged[-1][1], seg[1]))

        total_dias = sum((seg[1] - seg[0]).days + 1 for seg in merged)

        # Regra de negocio: data base = data_ultima_progressao + 2 anos + total_dias
        base_progressao = data_inicio + relativedelta(years=2)
        if total_dias > 0:
            prox_date = base_progressao + timedelta(days=total_dias)
        else:
            prox_date = base_progressao

        ocorrencias_finais = todas_ocorrencias_str

        df_afastamentos.loc[len(df_afastamentos)] = [
            vinculo_valor, 
            total_dias, 
            prox_date, 
            ocorrencias_finais
        ]

    df_afastamentos.to_excel(output_path, index=False)
    
    df_afastamentos.set_index('vinculo', inplace=True)
    dados_progressao.set_index('vinculo', inplace=True)
    dados_progressao['proxima_data_progressao'] = df_afastamentos['proxima_data_progressao']
    dados_progressao.reset_index(inplace=True)
    df_afastamentos.reset_index(inplace=True)

    mask = dados_progressao['proxima_data_progressao'].isna()
    dados_progressao.loc[mask, 'proxima_data_progressao'] = dados_progressao.loc[mask, 'data_ultima_progressao'].apply(
        lambda x: x + relativedelta(years=2) if pd.notna(x) else pd.NaT
    )

    with pd.ExcelWriter(dados_progressao_path, engine='xlsxwriter', datetime_format='DD/MM/YYYY') as writer:
        dados_progressao.to_excel(writer, index=False)
    print(f"Successfully saved to {dados_progressao_path}")

    df_prog_full.set_index('vinculo', inplace=True)
    dados_progressao.set_index('vinculo', inplace=True)
    df_prog_full['proxima_data_progressao'] = dados_progressao['proxima_data_progressao']
    df_prog_full.reset_index(inplace=True)
    dados_progressao.reset_index(inplace=True)

    with pd.ExcelWriter(prog_horizontal_path, engine='xlsxwriter', datetime_format='DD/MM/YYYY') as writer:
        df_prog_full.to_excel(writer, index=False)
    print(f"Successfully saved to {prog_horizontal_path}")

    print("All files updated successfully")
    return "Completed"