"""
Upsert em SGDP_CARGOS_COMISSOES a partir de rhnet_cargos_comissao.xlsx.

Entrada gerada por webscraping/buscar_cargos_comissionados.py (mesmas colunas que COLUNAS_EXCEL).
Chave de upsert: ocorrencia_inicio_id_rhnet (quando preenchida e válida no SGDP).
"""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import sys
from datetime import datetime

# Imports de terceiros
import pandas as pd

try:
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO
    from app.models.base.CargoComissao import CargoComissao
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    from app.models.base.Ocorrencia import Ocorrencia
    from app.utils.db_utils import set_ultima_atualizacao
except ModuleNotFoundError:
    # Permite execução direta do arquivo (python path/arquivo.py)
    sys.path.append(os.path.join(os.path.dirname(__file__), "../../../.."))
    from app.config.db import db
    from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO
    from app.models.base.CargoComissao import CargoComissao
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    from app.models.base.Ocorrencia import Ocorrencia
    from app.utils.db_utils import set_ultima_atualizacao


# Deve coincidir com buscar_cargos_comissionados.COLUNAS_CARGOS_COMISSAO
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


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _normalizar_df(df: pd.DataFrame) -> pd.DataFrame:
    """Valida colunas, tipos e remove duplicatas pela chave natural do período."""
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


def _adicionar_novo_registro(
    vinculo_id: int,
    cargo_id: int,
    unidade_id: int | None,
    vinculo_efetivo: bool | None,
    data_nomeacao,
    data_inicio,
    data_fim,
    ocorrencia_inicio_id_rhnet: int | None,
    ocorrencia_fim_id_rhnet: int | None,
) -> CargoComissao:
    agora = datetime.now()
    return CargoComissao(
        vinculo_id=vinculo_id,
        cargo_id=cargo_id,
        unidade_id=unidade_id,
        vinculo_efetivo=vinculo_efetivo,
        data_nomeacao=data_nomeacao,
        data_inicio=data_inicio,
        data_fim=data_fim,
        ocorrencia_inicio_id_rhnet=ocorrencia_inicio_id_rhnet,
        ocorrencia_fim_id_rhnet=ocorrencia_fim_id_rhnet,
        criado_em=agora,
        atualizado_em=agora,
    )


def _atualizar_registro(
    registro: CargoComissao,
    vinculo_id: int,
    cargo_id: int,
    unidade_id: int | None,
    vinculo_efetivo: bool | None,
    data_nomeacao,
    data_inicio,
    data_fim,
    ocorrencia_inicio_id_rhnet: int | None,
    ocorrencia_fim_id_rhnet: int | None,
) -> None:
    registro.vinculo_id = vinculo_id
    registro.cargo_id = cargo_id
    registro.unidade_id = unidade_id
    registro.vinculo_efetivo = vinculo_efetivo
    registro.data_nomeacao = data_nomeacao
    registro.data_inicio = data_inicio
    registro.data_fim = data_fim
    registro.ocorrencia_inicio_id_rhnet = ocorrencia_inicio_id_rhnet
    registro.ocorrencia_fim_id_rhnet = ocorrencia_fim_id_rhnet
    registro.atualizado_em = datetime.now()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_cargos_comissionados():
    """
    Lê PATH_CARGOS_COMISSAO e faz upsert em SGDP_CARGOS_COMISSOES.
    Linhas com vinculo_id/cargo_id inexistentes são ignoradas; IDs de ocorrência
    inválidos no SGDP viram NULL antes do insert/update.
    """

    logging.info("Carregando Excel de cargos comissionados: %s", PATH_CARGOS_COMISSAO)
    df = pd.read_excel(PATH_CARGOS_COMISSAO)
    df = _normalizar_df(df)

    vinculos_validos = {vinculo_id for (vinculo_id,) in Vinculo.query.with_entities(Vinculo.id).all()}
    cargos_validos = {cargo_id for (cargo_id,) in Cargo.query.with_entities(Cargo.id).all()}
    ocorrencias_validas = {ocorrencia_id for (ocorrencia_id,) in Ocorrencia.query.with_entities(Ocorrencia.id).all()}

    ocorrencias_inicio = [
        int(v) for v in df["ocorrencia_inicio_id_rhnet"].dropna().tolist()
    ]

    existentes = {}
    if ocorrencias_inicio:
        existentes = {
            c.ocorrencia_inicio_id_rhnet: c
            for c in CargoComissao.query.filter(
                CargoComissao.ocorrencia_inicio_id_rhnet.in_(ocorrencias_inicio)
            ).all()
        }

    inseridos = 0
    atualizados = 0
    ignorados_fk = 0
    novos_registros = []

    try:
        for row in df.itertuples(index=False):
            vinculo_id = _to_int_or_none(row.vinculo_id)
            cargo_id = _to_int_or_none(row.cargo_id)
            unidade_id = _to_int_or_none(row.unidade_id)
            ocorrencia_inicio_id_rhnet = _to_int_or_none(row.ocorrencia_inicio_id_rhnet)
            ocorrencia_fim_id_rhnet = _to_int_or_none(row.ocorrencia_fim_id_rhnet)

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

            if ocorrencia_inicio_id_rhnet is not None and ocorrencia_inicio_id_rhnet not in ocorrencias_validas:
                logging.warning("ocorrencia_inicio_id_rhnet inválida (%s) -> ajustado para NULL", ocorrencia_inicio_id_rhnet)
                ocorrencia_inicio_id_rhnet = None
            if ocorrencia_fim_id_rhnet is not None and ocorrencia_fim_id_rhnet not in ocorrencias_validas:
                logging.warning("ocorrencia_fim_id_rhnet inválida (%s) -> ajustado para NULL", ocorrencia_fim_id_rhnet)
                ocorrencia_fim_id_rhnet = None

            vinculo_efetivo = None if pd.isna(row.vinculo_efetivo) else bool(row.vinculo_efetivo)
            data_nomeacao = _to_date_or_none(row.data_nomeacao)
            data_inicio = _to_date_or_none(row.data_inicio)
            data_fim = _to_date_or_none(row.data_fim)

            if ocorrencia_inicio_id_rhnet is not None and ocorrencia_inicio_id_rhnet in existentes:
                _atualizar_registro(
                    existentes[ocorrencia_inicio_id_rhnet],
                    vinculo_id,
                    cargo_id,
                    unidade_id,
                    vinculo_efetivo,
                    data_nomeacao,
                    data_inicio,
                    data_fim,
                    ocorrencia_inicio_id_rhnet,
                    ocorrencia_fim_id_rhnet,
                )
                atualizados += 1
            else:
                novos_registros.append(
                    _adicionar_novo_registro(
                        vinculo_id,
                        cargo_id,
                        unidade_id,
                        vinculo_efetivo,
                        data_nomeacao,
                        data_inicio,
                        data_fim,
                        ocorrencia_inicio_id_rhnet,
                        ocorrencia_fim_id_rhnet,
                    )
                )
                inseridos += 1

        db.session.add_all(novos_registros)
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
