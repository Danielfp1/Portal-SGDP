# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
from datetime import datetime
import pandas as pd
import numpy as np

from app.config.db import db
from app.models.base.Unidade import Unidade
from app.models.base.EscolaQuantitativo import EscolaQuantitativo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_ESCOLA_QUANTITATIVO
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def atualizar_escola_quantitativo():
    """
    Atualiza a tabela SGDP_ESCOLAS_QUANTITATIVOS realizando a substituição completa dos dados diários.
    """
    try:
        logging.info("Carregando arquivo de Escola Quantitativo.")
        df_ds = pd.read_excel(PATH_ESCOLA_QUANTITATIVO, dtype="str")

        # De-Para exato com a estrutura enviada do Excel
        rename_cols = {
            "CÓDIGO ESCOLA": "inep",
            "DEP. ADMINISTRATIVA": "dep_administrativa",
            "CONVÊNIO": "convenio",
            "PORTE": "porte",
            "CAPACIDADE": "capacidade",
            "QTDE. DE ALUNOS": "qtd_alunos",
            "COMPOSIÇÕES": "composicoes",
            "QTDE. DE PROFESSORES EFETIVOS": "qtd_prof_efetivo",
            "QTDE. DE PROFESSORES TEMPORÁRIOS": "qtd_prof_temporario",
            "QTDE. DE SERVIDORES ADM. EFETIVOS": "qtd_adm_efetivo",
            "QTDE. DE SERVIDORES ADM. TEMPORÁRIOS": "qtd_adm_temporario",
            "QTDE. DE TURMAS ENS. FUNDAMENTAL": "qtd_turmas_ef",
            "QTDE. DE TURMAS ENS. MÉDIO": "qtd_turmas_em",
            "QTDE. DE TURMAS EJA": "qtd_turmas_eja",
            "QTDE. DE SALAS ATIVAS": "qtd_salas_ativas",
            "OCUPAÇÃO": "ocupacao",
            "LATITUDE": "latitude",
            "LONGITUDE": "longitude",
            "LOCALIZAÇÃO": "localizacao"
        }
        df_ds = df_ds.rename(columns=rename_cols)

        # Substituição global de NaN, Na, 'nan' e strings vazias por None
        df_ds = df_ds.replace({np.nan: None, pd.NA: None, 'nan': None, 'NaN': None, '': None})

        # Sanitização da coluna INEP para vínculo com SGDP_UNIDADES
        df_ds["inep"] = df_ds["inep"].astype(str).str.split('.').str[0].str.strip()

        # Mapeamento do INEP para unidade_id
        unidades_map = {
            str(u.inep).strip(): u.id 
            for u in Unidade.query.filter(Unidade.inep.isnot(None)).all()
        }

        df_ds["unidade_id"] = df_ds["inep"].map(unidades_map)
        df_validos = df_ds.dropna(subset=["unidade_id"]).drop_duplicates(subset=["unidade_id"])

        logging.info("Limpando registros antigos da tabela SGDP_ESCOLAS_QUANTITATIVOS.")
        db.session.query(EscolaQuantitativo).delete()
        db.session.commit()

        def _clean_val(val, max_len=None):
            """Remove espaços, trata nulos ('nan') e trunca pelo tamanho máximo da coluna."""
            if val is None or pd.isna(val):
                return None
            val_str = str(val).strip()
            if val_str.lower() in ['nan', 'none', 'null', '']:
                return None
            if max_len and len(val_str) > max_len:
                return val_str[:max_len]
            return val_str

        def _to_int(val):
            """Converte de forma segura inteiros vindos do pandas/excel."""
            c_val = _clean_val(val)
            if c_val and c_val.split('.')[0].isdigit():
                return int(c_val.split('.')[0])
            return None

        logging.info(f"Inserindo {len(df_validos)} registros na tabela SGDP_ESCOLAS_QUANTITATIVOS.")
        novos_registros = []
        for row in df_validos.itertuples():
            novos_registros.append(
                EscolaQuantitativo(
                    unidade_id=int(row.unidade_id),
                    dep_administrativa=_clean_val(getattr(row, "dep_administrativa", None), 50),
                    convenio=_clean_val(getattr(row, "convenio", None), 100),
                    porte=_clean_val(getattr(row, "porte", None), 100),
                    capacidade=_clean_val(getattr(row, "capacidade", None), 100),
                    qtd_alunos=_to_int(getattr(row, "qtd_alunos", None)),
                    composicoes=_clean_val(getattr(row, "composicoes", None), 500),
                    qtd_prof_efetivo=_to_int(getattr(row, "qtd_prof_efetivo", None)),
                    qtd_prof_temporario=_to_int(getattr(row, "qtd_prof_temporario", None)),
                    qtd_adm_efetivo=_to_int(getattr(row, "qtd_adm_efetivo", None)),
                    qtd_adm_temporario=_to_int(getattr(row, "qtd_adm_temporario", None)),
                    qtd_turmas_ef=_to_int(getattr(row, "qtd_turmas_ef", None)),
                    qtd_turmas_em=_to_int(getattr(row, "qtd_turmas_em", None)),
                    qtd_turmas_eja=_to_int(getattr(row, "qtd_turmas_eja", None)),
                    qtd_salas_ativas=_to_int(getattr(row, "qtd_salas_ativas", None)),
                    ocupacao=_clean_val(getattr(row, "ocupacao", None), 100),
                    latitude=_clean_val(getattr(row, "latitude", None), 100),
                    longitude=_clean_val(getattr(row, "longitude", None), 100),
                    localizacao=_clean_val(getattr(row, "localizacao", None), 50)
                )
            )

        db.session.bulk_save_objects(novos_registros)
        db.session.commit()

        set_ultima_atualizacao("SGDP_ESCOLAS_QUANTITATIVOS")
        logging.info("Atualização de Escola Quantitativo finalizada com sucesso.")

        return {
            "html": f"<div class='alert alert-success m-0'>Sucesso! <strong>{len(novos_registros)}</strong> registros carregados em SGDP_ESCOLAS_QUANTITATIVOS.</div>",
            "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        }

    except Exception as e:
        db.session.rollback()
        logging.error(f"Erro ao atualizar Escola Quantitativo: {str(e)}")
        raise e