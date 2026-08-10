import pandas as pd
import pyodbc
import os
import logging
import math
from datetime import datetime

logger = logging.getLogger(__name__)

CAMINHO_ACCESS = r"Z:\SUPGDP\SISTEMA_SGDP\Gabriel\dashboards\concurso_007_2022.accdb"

def conectar_access_readonly():
    if not os.path.exists(CAMINHO_ACCESS):
        raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_ACCESS}")

    conn_str = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        rf"DBQ={CAMINHO_ACCESS};"
        r"READONLY=True;"
        r"PWD=;"
    )
    conn = pyodbc.connect(conn_str, autocommit=True)
    return conn

def listar_tbETL(query=None, page=1, page_size=50, ref_mes=None, ref_ano=None):
    """
    Retorna dados da tbETL filtrando por vínculo preenchido,
    exclusao_por nulo e por referência (DATA_EFETIVO_EXERCICIO + 3 anos).
    """
    try:
        conn = conectar_access_readonly()
        agora = datetime.now()

        if ref_mes is None:
            ref_mes = agora.month
        if ref_ano is None:
            ref_ano = agora.year

        colunas_sql = [
            "CPF",
            "CRE",
            "municipio",
            "nome_etl",
            "vinculo_etl",
            "data_inicio_etl",
            "data_fim_etl",
            "DATA_EFETIVO_EXERCICIO",
            "processo"
        ]
        colunas_str = ", ".join(colunas_sql)

        sql = f"""
            SELECT {colunas_str}
            FROM tbETL
            WHERE vinculo_etl IS NOT NULL
              AND DATA_EFETIVO_EXERCICIO IS NOT NULL
              AND exclusao_por IS NULL
              AND MONTH(DATA_EFETIVO_EXERCICIO) = {ref_mes}
              AND YEAR(DATA_EFETIVO_EXERCICIO) + 3 = {ref_ano}
        """

        if query:
            sql += (
                f" AND (CPF LIKE '%{query}%'"
                f" OR nome_etl LIKE '%{query}%'"
                f" OR vinculo_etl LIKE '%{query}%')"
            )

        sql += " ORDER BY nome_etl"

        df = pd.read_sql(sql, conn)
        conn.close()

        # Converte vinculo_etl para int
        if 'vinculo_etl' in df.columns:
            df['vinculo_etl'] = df['vinculo_etl'].fillna(0).astype(int)

        # Calcula Referência
        if 'DATA_EFETIVO_EXERCICIO' in df.columns:
            df['Referência'] = df['DATA_EFETIVO_EXERCICIO'].apply(
                lambda x: f"{x.month}/{x.year + 3}" if pd.notna(x) else ""
            )

        # Renomeia
        df = df.rename(columns={
            "CPF": "cpf",
            "CRE": "cre",
            "municipio": "municipio",
            "nome_etl": "nome",
            "vinculo_etl": "vinculo",
            "data_inicio_etl": "data_inicio",
            "data_fim_etl": "data_fim",
            "DATA_EFETIVO_EXERCICIO": "data_efetivo_exercicio",
            "processo": "processo"
        })

        colunas_saida = ["cpf", "nome", "vinculo", "data_inicio", "data_fim", "cre", "municipio", "data_efetivo_exercicio", "processo", "Referência"]
        df = df[colunas_saida]

        # Formata datas
        for col in ["data_inicio", "data_fim", "data_efetivo_exercicio"]:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: x.strftime("%d/%m/%Y") if pd.notna(x) else "")

        total = len(df)
        paginas = math.ceil(total / page_size) if total > 0 else 1
        offset = (page - 1) * page_size
        df_page = df.iloc[offset:offset + page_size].copy()

        return {
            "status": "success",
            "data": df_page.to_dict(orient='records'),
            "total": total,
            "paginas": paginas,
            "pagina_atual": page,
            "ref_mes": ref_mes,
            "ref_ano": ref_ano
        }

    except Exception as e:
        logger.error(f"Erro ao ler tbETL: {str(e)}")
        return {"status": "error", "message": str(e)}