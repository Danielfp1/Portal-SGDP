# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
import os
import sys
from datetime import datetime

import pandas as pd
from sqlalchemy import Table, MetaData, select, update, insert

try:
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO
    from app.utils.db_utils import set_ultima_atualizacao
except ModuleNotFoundError:
    # Permite execução direta do arquivo (python path/arquivo.py)
    sys.path.append(os.path.join(os.path.dirname(__file__), "../../../.."))
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO
    from app.utils.db_utils import set_ultima_atualizacao


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

COLUNAS_EXCEL = [
    "vinculo_id",
    "cargo_id",
    "unidade_id",
    "vinculo_efetivo",
    "data_nomeacao",
    "data_inicio",
    "data_fim",
    "ocorrencia_inicio_id_rhnet",
    "ocorrencia_fim_id_rhnet",
]

COLUNAS_INT = [
    "vinculo_id",
    "cargo_id",
    "unidade_id",
    "ocorrencia_inicio_id_rhnet",
    "ocorrencia_fim_id_rhnet",
]

COLUNAS_DATA = ["data_nomeacao", "data_inicio", "data_fim"]


def _normalizar_df(df: pd.DataFrame) -> pd.DataFrame:
    # Garante colunas esperadas
    faltantes = [c for c in COLUNAS_EXCEL if c not in df.columns]
    if faltantes:
        raise ValueError(f"Excel sem colunas obrigatórias: {faltantes}")

    df = df[COLUNAS_EXCEL].copy()

    # Limpa NaN/strings vazias
    df = df.replace({pd.NA: None, "": None, "nan": None, "NaN": None})

    # Inteiros nullable
    for col in COLUNAS_INT:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # Datas (date)
    for col in COLUNAS_DATA:
        df[col] = pd.to_datetime(df[col], errors="coerce").dt.date

    df["vinculo_efetivo"] = df["vinculo_efetivo"].astype("boolean")

    # Deduplicação defensiva (chave natural do período)
    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )
    df = df.drop_duplicates(
        subset=["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        keep="last",
    )

    return df.reset_index(drop=True)


def _to_int_or_none(valor):
    if valor is None or pd.isna(valor):
        return None
    return int(valor)


def _to_date_or_none(valor):
    if valor is None or pd.isna(valor):
        return None
    return valor


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_cargos_comissionados():
    """
    Lê PATH_CARGOS_COMISSAO (Excel) e faz upsert em SGDP_CARGOS_COMISSOES.
    Chave principal de upsert: ocorrencia_inicio_id_rhnet (quando não nula).
    """

    logging.info("Carregando Excel de cargos comissionados: %s", PATH_CARGOS_COMISSAO)
    df = pd.read_excel(PATH_CARGOS_COMISSAO)
    df = _normalizar_df(df)

    metadata = MetaData()
    tabela = Table("SGDP_CARGOS_COMISSOES", metadata, autoload_with=db.engine)
    tabela_vinculos = Table("SGDP_VINCULOS", metadata, autoload_with=db.engine)
    tabela_cargos = Table("SGDP_CARGOS", metadata, autoload_with=db.engine)
    tabela_ocorrencias = Table("SGDP_OCORRENCIAS", metadata, autoload_with=db.engine)

    vinculos_validos = {int(v[0]) for v in db.session.execute(select(tabela_vinculos.c.id))}
    cargos_validos = {int(v[0]) for v in db.session.execute(select(tabela_cargos.c.id))}
    ocorrencias_validas = {int(v[0]) for v in db.session.execute(select(tabela_ocorrencias.c.id))}

    # Busca registros existentes por ocorrencia_inicio_id_rhnet
    ocorrencias_inicio = [
        int(v) for v in df["ocorrencia_inicio_id_rhnet"].dropna().tolist()
    ]

    existentes = {}
    if ocorrencias_inicio:
        stmt = select(
            tabela.c.id,
            tabela.c.ocorrencia_inicio_id_rhnet,
        ).where(tabela.c.ocorrencia_inicio_id_rhnet.in_(ocorrencias_inicio))
        for row in db.session.execute(stmt):
            existentes[int(row.ocorrencia_inicio_id_rhnet)] = int(row.id)

    inseridos = 0
    atualizados = 0
    ignorados_fk = 0

    try:
        for row in df.itertuples(index=False):
            vinculo_id = _to_int_or_none(row.vinculo_id)
            cargo_id = _to_int_or_none(row.cargo_id)
            unidade_id = _to_int_or_none(row.unidade_id)
            ocorrencia_inicio_id_rhnet = _to_int_or_none(row.ocorrencia_inicio_id_rhnet)
            ocorrencia_fim_id_rhnet = _to_int_or_none(row.ocorrencia_fim_id_rhnet)

            # FKs obrigatórias
            if (
                vinculo_id not in vinculos_validos
                or cargo_id not in cargos_validos
            ):
                ignorados_fk += 1
                logging.warning(
                    "Linha ignorada por FK inválida: vinculo_id=%s cargo_id=%s ocorrencia_inicio_id_rhnet=%s",
                    vinculo_id, cargo_id, ocorrencia_inicio_id_rhnet
                )
                continue

            # FKs opcionais de ocorrência
            if ocorrencia_inicio_id_rhnet is not None and ocorrencia_inicio_id_rhnet not in ocorrencias_validas:
                logging.warning("ocorrencia_inicio_id_rhnet inválida (%s) -> ajustado para NULL", ocorrencia_inicio_id_rhnet)
                ocorrencia_inicio_id_rhnet = None
            if ocorrencia_fim_id_rhnet is not None and ocorrencia_fim_id_rhnet not in ocorrencias_validas:
                logging.warning("ocorrencia_fim_id_rhnet inválida (%s) -> ajustado para NULL", ocorrencia_fim_id_rhnet)
                ocorrencia_fim_id_rhnet = None

            payload = {
                "vinculo_id": vinculo_id,
                "cargo_id": cargo_id,
                "unidade_id": unidade_id,
                "vinculo_efetivo": None if pd.isna(row.vinculo_efetivo) else bool(row.vinculo_efetivo),
                "data_nomeacao": _to_date_or_none(row.data_nomeacao),
                "data_inicio": _to_date_or_none(row.data_inicio),
                "data_fim": _to_date_or_none(row.data_fim),
                "ocorrencia_inicio_id_rhnet": ocorrencia_inicio_id_rhnet,
                "ocorrencia_fim_id_rhnet": ocorrencia_fim_id_rhnet,
                "atualizado_em": datetime.now(),
            }

            # Upsert por ocorrencia_inicio_id_rhnet
            if payload["ocorrencia_inicio_id_rhnet"] is not None and payload["ocorrencia_inicio_id_rhnet"] in existentes:
                db.session.execute(
                    update(tabela)
                    .where(tabela.c.id == existentes[payload["ocorrencia_inicio_id_rhnet"]])
                    .values(**payload)
                )
                atualizados += 1
            else:
                payload["criado_em"] = datetime.now()
                db.session.execute(insert(tabela).values(**payload))
                inseridos += 1

        db.session.commit()
        set_ultima_atualizacao("SGDP_CARGOS_COMISSOES")

        logging.info(
            "Upsert SGDP_CARGOS_COMISSOES concluído: %s inseridos, %s atualizados, %s ignorados por FK.",
            inseridos,
            atualizados,
            ignorados_fk,
        )

        return {
            "inseridos": inseridos,
            "atualizados": atualizados,
            "total_excel": len(df),
            "ignorados_fk": ignorados_fk,
            "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        }

    except Exception:
        db.session.rollback()
        raise


if __name__ == "__main__":
    from app.config.config import create_context

    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    app = create_context()
    with app.app_context():
        resultado = atualizar_cargos_comissionados()
        print(resultado)