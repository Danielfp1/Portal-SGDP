import pandas as pd
import os
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.sql import text
import urllib
import sqlalchemy_access 
from dateutil.relativedelta import relativedelta

def calculo_tempo_afastamento():
    # db_path = r"C:\Users\70462036103\Documents\Database1.accdb"
    db_path = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb"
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
    # dados_progressao['data_analise'] = pd.to_datetime(
    #     dados_progressao['data_analise'], format='%d/%m/%Y', errors='coerce'
    # )

    # df_vinculos = pd.read_sql("SELECT DISTINCT vinculo FROM ResultadoBuscarAfastamentos", engine)
    # df_vinculos['vinculo'] = df_vinculos['vinculo'].astype(str).str.strip()

    # Find this line in your service:
    df_vinculos = pd.read_sql("SELECT DISTINCT vinculo FROM ResultadoBuscarAfastamentos", engine)
    
    # Replace the strip line with this safer cleaning method to remove .0:
    df_vinculos['vinculo'] = df_vinculos['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

    # Find this line in your service:
    dados_progressao['data_analise'] = pd.to_datetime(
        dados_progressao['data_analise'], format='%d/%m/%Y', errors='coerce'
    )
    
    # Add this line right below it to clean the other side of the merge:
    dados_progressao['vinculo'] = dados_progressao['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    df_prog_full['vinculo'] = df_prog_full['vinculo'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

    df_afastamentos = pd.DataFrame(columns=['vinculo', 'total_dias', 'proxima_data_progressao', 'ocorrencias'])

    for _, row in df_vinculos.iterrows():
        vinculo_valor = row['vinculo']
        
        # 🔍 DEBUG ESPECÍFICO PARA O VÍNCULO PROBLEMA
        if vinculo_valor == "251118":
            print(f"\n🔍 === DEBUG ESPECÍFICO PARA VÍNCULO {vinculo_valor} ===")
        
        servidor = dados_progressao[dados_progressao['vinculo'].str.strip() == vinculo_valor]
        if servidor.empty:
            continue

        d_ultima = servidor['data_ultima_progressao'].iloc[0]
        d_analise = servidor['data_analise'].iloc[0]
        if pd.isna(d_ultima) or pd.isna(d_analise):
            continue

        data_inicio = d_ultima.to_pydatetime()
        data_fim = d_analise.to_pydatetime()

        if vinculo_valor == "251118":
            print(f"📅 Período análise: {data_inicio} até {data_fim}")

        # 🔧 QUERY MAIS SIMPLES - SEM FILTROS DE DATA PARA CAPTURAR TUDO
        query_todas_ocorrencias = f"""
            SELECT vinculo, inicio, fim, invalidado, ocorr
            FROM ResultadoBuscarAfastamentos
            WHERE vinculo = '{vinculo_valor}'
        """

        abs_df_todas = pd.read_sql(query_todas_ocorrencias, engine)
        
        if vinculo_valor == "251118":
            print(f"🔍 TODOS os registros na tabela para vínculo {vinculo_valor}:")
            for _, row_debug in abs_df_todas.iterrows():
                print(f"    Ocorrência: {row_debug['ocorr']}")
                print(f"    Início: {row_debug['inicio']}")
                print(f"    Fim: {row_debug['fim']}")
                print(f"    Invalidado: {row_debug['invalidado']}")
                print("    ---")

        # 🔧 CAPTURAR TODAS AS OCORRÊNCIAS SEM FILTROS OU UNIQUE()
        if not abs_df_todas.empty:
            # 🔧 NÃO USAR .unique() - PEGAR TODAS AS OCORRÊNCIAS
            todas_ocorrencias_lista = abs_df_todas['ocorr'].tolist()
            
            # Contar ocorrências para mostrar duplicatas
            from collections import Counter
            ocorrencias_count = Counter(todas_ocorrencias_lista)
            
            # Criar string com contagem
            ocorrencias_formatadas = []
            for ocorr, count in ocorrencias_count.items():
                if count > 1:
                    ocorrencias_formatadas.append(f"{ocorr} ({count}x)")
                else:
                    ocorrencias_formatadas.append(ocorr)
            
            todas_ocorrencias_str = ', '.join(ocorrencias_formatadas)
            
            if vinculo_valor == "251118":
                print(f"📋 Ocorrências formatadas: {todas_ocorrencias_str}")
                print(f"📊 Total de registros: {len(todas_ocorrencias_lista)}")
                print(f"📊 Ocorrências únicas: {len(ocorrencias_count)}")
        else:
            todas_ocorrencias_str = ""
            if vinculo_valor == "251118":
                print("❌ Nenhum registro encontrado!")

        # 🔧 VERIFICAR OCORRÊNCIAS ESPECIAIS
        ocorrencias_especiais = ['CPF INEXISTENTE', 'VINCULO DESATIVADO']
        tem_ocorrencia_especial = any(ocorr in todas_ocorrencias_lista for ocorr in ocorrencias_especiais)
        
        if tem_ocorrencia_especial:
            if vinculo_valor == "251118":
                print(f"⚠️ Tem ocorrência especial: {[o for o in todas_ocorrencias_lista if o in ocorrencias_especiais]}")
            
            # Decide what happens here. If they are exonerated, they shouldn't progress.
            # Setting total_dias = 0 and prox_date = NaT (Not a Time) or some flag date.
            total_dias = 0
            prox_date = pd.NaT # Or keep your logic: data_inicio + relativedelta(years=2)
            ocorrencias_finais = todas_ocorrencias_str
            
            df_afastamentos.loc[len(df_afastamentos)] = [
                vinculo_valor, 
                total_dias, 
                prox_date, 
                ocorrencias_finais
            ]
            continue # Skip the rest of the calculation loop

        # 🔧 PROCESSAR CÁLCULO DE DIAS COM FILTRO MAIS INCLUSIVO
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
        
        if vinculo_valor == "251118":
            print(f"🔍 Registros para cálculo:")
            for _, row_calc in abs_df_calculo.iterrows():
                print(f"    Cálculo - Ocorrência: {row_calc['ocorr']}")
                print(f"    Cálculo - Início: {row_calc['inicio']}")
                print(f"    Cálculo - Fim: {row_calc['fim']}")

        # Processar intervalos
        intervals = []
        has_future = False
        ocorrencias_que_contam = []

        if not abs_df_calculo.empty:
            try:
                abs_df_calculo[['inicio','fim','invalidado']] = abs_df_calculo[['inicio','fim','invalidado']].apply(pd.to_datetime, errors='coerce')
            except Exception as e:
                if vinculo_valor == "251118":
                    print(f"⚠️ Erro ao processar datas: {e}")

            for r in abs_df_calculo.itertuples():
                if vinculo_valor == "251118":
                    print(f"  📋 Processando: {r.ocorr}")
                    print(f"     Início convertido: {r.inicio}")
                    print(f"     Fim convertido: {r.fim}")
                
                if pd.isna(r.inicio):
                    if vinculo_valor == "251118":
                        print(f"     ❌ Início inválido - pulando")
                    continue
                
                # Para registros sem data fim
                if pd.isna(r.fim):
                    if vinculo_valor == "251118":
                        print(f"     ⚠️ Sem data fim - usando apenas data de início")
                    
                    if r.inicio >= data_inicio and r.inicio <= data_fim:
                        end_date = data_fim
                        start_date = max(r.inicio, data_inicio)
                        intervals.append((start_date, end_date))
                        ocorrencias_que_contam.append(r.ocorr)
                        if vinculo_valor == "251118":
                            print(f"     ✅ Contribui de {start_date} até {end_date}")
                    elif r.inicio > data_fim:
                        has_future = True
                        if vinculo_valor == "251118":
                            print(f"     🔮 Ocorrência futura")
                    continue
                
                # Registros com data fim normal
                end_eff = r.fim if pd.isna(r.invalidado) or r.invalidado == datetime(1900,1,1) else r.invalidado
                start = max(r.inicio, data_inicio)
                end = min(end_eff, data_fim)
                
                if vinculo_valor == "251118":
                    print(f"     Período calculado: {start} a {end}")
                
                if start < end:
                    intervals.append((start, end))
                    ocorrencias_que_contam.append(r.ocorr)
                    if vinculo_valor == "251118":
                        print(f"     ✅ Contribui com {(end - start).days + 1} dias")
                else:
                    if vinculo_valor == "251118":
                        print(f"     ❌ Não contribui para cálculo")

                if not pd.isna(r.fim) and r.fim > data_fim:
                    has_future = True

        # Processar intervalos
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
        else:
            prox_date = data_inicio + relativedelta(years=2)

        # 🔧 USAR TODAS AS OCORRÊNCIAS ENCONTRADAS (SEM UNIQUE)
        ocorrencias_finais = todas_ocorrencias_str

        df_afastamentos.loc[len(df_afastamentos)] = [
            vinculo_valor, 
            total_dias, 
            prox_date, 
            ocorrencias_finais
        ]
        
        if vinculo_valor == "251118":
            print(f"📊 === RESULTADO FINAL PARA {vinculo_valor} ===")
            print(f"Total dias: {total_dias}")
            print(f"Próxima progressão: {prox_date}")
            print(f"Ocorrências finais: {ocorrencias_finais}")
            print("=" * 60)

    df_afastamentos.to_excel(output_path, index=False)

    # ... resto do código igual ...
    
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