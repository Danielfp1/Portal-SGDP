"""
Consulta registros manuais de licença-prêmio no Access.

Filtra por obs vazio, excluido = false e período com menos de 93 dias
entre DATA_INICIO e ckDataFim. Compara com SGDP_OCORRENCIAS e
SGDP_SISTEMA_LP_AFASTAMENTOS, insere os ausentes em AfastamentosLp
e recalcula os meses concedidos.
"""

import os
import sys

import pandas as pd
import pyodbc
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp

ACCESS_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\Roberta\Server\CÁLCULO LICENÇA PRÊMIO_server.accdb"

TAMANHO_LOTE_VINCULO = 500

TIPO_OCORRENCIA_INCLUSAO = "Licença-Prêmio script_update"
SUJEITO_CONFIRMACAO_INCLUSAO = True
TIPO_AFASTAMENTO_INCLUSAO = "LP"

COLUNAS_INCLUSAO = [
    "vinculo_id",
    "cpf",
    "data_de_inicio",
    "data_de_termino",
    "tipo_de_ocorrencia",
    "sujeito_confirmacao",
    "tipo_afastamento",
]

QUERY_ACCESS = """
SELECT *
FROM LICENCA_PREMIO
WHERE (obs = '' OR obs IS NULL)
  AND (excluido = 0 OR excluido = False)
  AND DateDiff('d', [DATA_INICIO], [ckDataFim]) < 93
"""


def conectar_access():
    """Abre conexão com o banco Access de cálculo de LP."""
    conn_string = (
        f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
        f"DBQ={ACCESS_PATH};"
    )
    return pyodbc.connect(conn_string)


def buscar_registros_access() -> pd.DataFrame:
    """Retorna registros de LP do Access que atendem aos filtros definidos."""
    conn = None
    try:
        conn = conectar_access()
        print("Conectado ao MS Access com sucesso!")
        return pd.read_sql(QUERY_ACCESS, conn)
    finally:
        if conn:
            conn.close()


def normalizar_vinculo_para_id(valor):
    """
    Converte VINCULO do Access em SGDP_VINCULOS.id.
    Remove pontos de milhar: '24.981' -> 24981.
    """
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor if valor > 0 else None
    # Float inteiro (ex.: 229583.0) — não tratar ponto decimal como milhar
    if isinstance(valor, float) and valor == int(valor):
        numero = int(valor)
        return numero if numero > 0 else None

    texto = str(valor).strip().replace(".", "").replace(",", "")
    if not texto.isdigit():
        return None
    numero = int(texto)
    return numero if numero > 0 else None


def aplicar_vinculo_id(df_access: pd.DataFrame) -> pd.DataFrame:
    """Usa a coluna VINCULO do Access (sem pontos) como vinculo_id do SQL."""
    df = df_access.copy()
    df["vinculo_id"] = df["VINCULO"].apply(normalizar_vinculo_para_id)
    return df


def para_data(serie: pd.Series) -> pd.Series:
    """
    Converte coluna para date.
    Datas inválidas ou fora do range do pandas viram None.
    """
    convertida = pd.to_datetime(serie, errors="coerce")
    return convertida.dt.date


def buscar_periodos_sql(vinculo_ids: list[int]) -> pd.DataFrame:
    """Une períodos de SGDP_OCORRENCIAS e SGDP_SISTEMA_LP_AFASTAMENTOS."""
    colunas = ["vinculo_id", "data_de_inicio", "data_de_termino"]
    if not vinculo_ids:
        return pd.DataFrame(columns=colunas)

    partes = []
    for inicio in range(0, len(vinculo_ids), TAMANHO_LOTE_VINCULO):
        lote = vinculo_ids[inicio : inicio + TAMANHO_LOTE_VINCULO]
        placeholders = ", ".join(f":v{i}" for i in range(len(lote)))
        params = {f"v{i}": int(vid) for i, vid in enumerate(lote)}

        query_ocorrencias = text(f"""
            SELECT vinculo_id, data_de_inicio, data_de_termino
            FROM SGDP_OCORRENCIAS
            WHERE data_de_invalidacao IS NULL
              AND vinculo_id IN ({placeholders})
        """)

        query_afastamentos = text(f"""
            SELECT vinculo_id, data_de_inicio, data_de_termino
            FROM SGDP_SISTEMA_LP_AFASTAMENTOS
            WHERE vinculo_id IN ({placeholders})
        """)

        partes.append(pd.read_sql(query_ocorrencias, db.engine, params=params))
        partes.append(pd.read_sql(query_afastamentos, db.engine, params=params))

    df_sql = pd.concat(partes, ignore_index=True)
    if df_sql.empty:
        return pd.DataFrame(columns=colunas)

    df_sql["data_de_inicio"] = para_data(df_sql["data_de_inicio"])
    df_sql["data_de_termino"] = para_data(df_sql["data_de_termino"])
    return df_sql.drop_duplicates()


def filtrar_ausentes_no_sql(df_access: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """
    Compara Access com SQL por vinculo_id + início + fim.
    Retorna (ausentes no SQL, sem vínculo, quantidade encontrados no SQL).
    """
    df = df_access.copy()
    df["data_inicio"] = para_data(df["DATA_INICIO"])
    df["data_fim"] = para_data(df["ckDataFim"])

    sem_vinculo = df[df["vinculo_id"].isna()].copy()
    com_vinculo = df[df["vinculo_id"].notna()].copy()

    if com_vinculo.empty:
        return com_vinculo, sem_vinculo, 0

    vinculo_ids = com_vinculo["vinculo_id"].astype(int).unique().tolist()
    df_sql = buscar_periodos_sql(vinculo_ids)

    if df_sql.empty:
        return com_vinculo, sem_vinculo, 0

    merged = com_vinculo.merge(
        df_sql,
        left_on=["vinculo_id", "data_inicio", "data_fim"],
        right_on=["vinculo_id", "data_de_inicio", "data_de_termino"],
        how="left",
        indicator=True,
    )

    encontrados = int((merged["_merge"] == "both").sum())
    ausentes = merged[merged["_merge"] == "left_only"].copy()
    ausentes = ausentes.drop(
        columns=["data_de_inicio", "data_de_termino", "_merge"],
        errors="ignore",
    )
    return ausentes, sem_vinculo, encontrados


def montar_dataframe_inclusao(df_ausentes: pd.DataFrame) -> pd.DataFrame:
    """
    Monta o payload no formato de SGDP_SISTEMA_LP_AFASTAMENTOS.
    Exclui linhas sem vinculo_id ou sem datas válidas.
    """
    if df_ausentes.empty:
        return pd.DataFrame(columns=COLUNAS_INCLUSAO)

    df = df_ausentes.copy()
    possui_datas = df["data_inicio"].notna() & df["data_fim"].notna()
    df = df[df["vinculo_id"].notna() & possui_datas].copy()

    if df.empty:
        return pd.DataFrame(columns=COLUNAS_INCLUSAO)

    inclusao = pd.DataFrame({
        "vinculo_id": df["vinculo_id"].astype(int),
        "cpf": df["CPF"].astype(str).str.strip(),
        "data_de_inicio": df["data_inicio"],
        "data_de_termino": df["data_fim"],
        "tipo_de_ocorrencia": TIPO_OCORRENCIA_INCLUSAO,
        "sujeito_confirmacao": SUJEITO_CONFIRMACAO_INCLUSAO,
        "tipo_afastamento": TIPO_AFASTAMENTO_INCLUSAO,
    })
    return inclusao[COLUNAS_INCLUSAO].drop_duplicates()


def filtrar_vinculos_existentes(df_inclusao: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Mantém só linhas cujo vinculo_id existe em SGDP_VINCULOS.
    Retorna (validos, invalidos).
    """
    if df_inclusao.empty:
        vazio = pd.DataFrame(columns=COLUNAS_INCLUSAO)
        return vazio, vazio

    vinculo_ids = df_inclusao["vinculo_id"].astype(int).unique().tolist()
    ids_existentes: set[int] = set()

    for inicio in range(0, len(vinculo_ids), TAMANHO_LOTE_VINCULO):
        lote = vinculo_ids[inicio : inicio + TAMANHO_LOTE_VINCULO]
        placeholders = ", ".join(f":v{i}" for i in range(len(lote)))
        params = {f"v{i}": int(vid) for i, vid in enumerate(lote)}
        query = text(f"SELECT id FROM SGDP_VINCULOS WHERE id IN ({placeholders})")
        df_existentes = pd.read_sql(query, db.engine, params=params)
        ids_existentes.update(df_existentes["id"].astype(int).tolist())

    mascara = df_inclusao["vinculo_id"].astype(int).isin(ids_existentes)
    return df_inclusao[mascara].copy(), df_inclusao[~mascara].copy()


def inserir_afastamentos_lp(df_inclusao: pd.DataFrame) -> int:
    """Insere registros ausentes em SGDP_SISTEMA_LP_AFASTAMENTOS."""
    if df_inclusao.empty:
        print("Nenhum registro para inserir em SGDP_SISTEMA_LP_AFASTAMENTOS.")
        return 0

    registros = [
        AfastamentosLp(
            vinculo_id=int(linha["vinculo_id"]),
            cpf=linha["cpf"],
            data_de_inicio=linha["data_de_inicio"],
            data_de_termino=linha["data_de_termino"],
            tipo_de_ocorrencia=linha["tipo_de_ocorrencia"],
            sujeito_confirmacao=bool(linha["sujeito_confirmacao"]),
            tipo_afastamento=linha["tipo_afastamento"],
        )
        for _, linha in df_inclusao.iterrows()
    ]

    print(f"\nInserindo {len(registros)} registro(s) em SGDP_SISTEMA_LP_AFASTAMENTOS...")
    try:
        db.session.add_all(registros)
        db.session.commit()
        print(f"Inserção concluída: {len(registros)} registro(s).")
        return len(registros)
    except Exception as erro:
        db.session.rollback()
        raise RuntimeError(
            f"Falha ao inserir em SGDP_SISTEMA_LP_AFASTAMENTOS: {erro}"
        ) from erro


def executar_recalculo_meses_concedidos() -> None:
    """Executa sp_licenca_premio_recalcular_meses_concedidos no SQL Server."""
    print("\nExecutando sp_licenca_premio_recalcular_meses_concedidos...")
    try:
        db.session.execute(text("EXEC dbo.sp_licenca_premio_recalcular_meses_concedidos"))
        db.session.commit()
        print("Procedure executada com sucesso.")
    except Exception as erro:
        db.session.rollback()
        raise RuntimeError(
            f"Falha ao executar sp_licenca_premio_recalcular_meses_concedidos: {erro}"
        ) from erro


def main():
    load_dotenv()

    df_access = buscar_registros_access()
    total_access = len(df_access)
    print(f"\nRegistros Access (após filtros): {total_access}")

    if df_access.empty:
        print("Nenhum registro encontrado com os filtros informados.")
        return

    df_access = aplicar_vinculo_id(df_access)
    ausentes, sem_vinculo, encontrados = filtrar_ausentes_no_sql(df_access)
    df_inclusao = montar_dataframe_inclusao(ausentes)
    df_inclusao, df_vinculo_inexistente = filtrar_vinculos_existentes(df_inclusao)

    print(f"Encontrados no SQL (mesma chave vínculo+início+fim): {encontrados}")
    print(f"Ausentes no SQL: {len(ausentes)}")
    print(f"Prontos para inclusão: {len(df_inclusao)}")
    print(f"Sem vínculo (VINCULO inválido): {len(sem_vinculo)}")
    print(f"Vínculo inexistente em SGDP_VINCULOS: {len(df_vinculo_inexistente)}")

    if not sem_vinculo.empty:
        print(f"\n--- Sem vínculo (VINCULO inválido): {len(sem_vinculo)} ---")

    if not df_vinculo_inexistente.empty:
        ids_invalidos = sorted(df_vinculo_inexistente["vinculo_id"].astype(int).unique().tolist())
        print(f"\n--- Vínculos inexistentes em SGDP_VINCULOS ({len(ids_invalidos)}) ---")
        print(ids_invalidos[:50])
        if len(ids_invalidos) > 50:
            print(f"... e mais {len(ids_invalidos) - 50}")

    inserir_afastamentos_lp(df_inclusao)
    executar_recalculo_meses_concedidos()


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
