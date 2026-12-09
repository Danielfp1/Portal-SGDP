# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
from datetime import datetime
import pandas as pd
import numpy as np

from app.config.db import db
from app.models.base.Unidade import Unidade
from app.models.base.Turma import Turma
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_TURMA
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def atualizar_turma():
    """
    Atualiza a tabela SGDP_TURMAS realizando a substituição completa dos dados diários.
    """
    try:
        logging.info("Carregando arquivo de Turmas do SIGE.")
        df_ds = pd.read_excel(PATH_TURMA, dtype="str")

        # De-Para exato com os cabeçalhos da planilha
        rename_cols = {
            "COORD. REGIONAL": "coordenacao_regional",
            "MUNICÍPIO": "municipio",
            "COD. ESCOLA": "inep",
            "ESCOLA": "escola",
            "DEP. ADMINISTRATIVA": "dep_administrativa",
            "CONVENIO": "convenio",
            "LOCALIZAÇÃO": "localizacao",
            "CARACTERÍSTICA": "caracteristica",
            "PROGRAMA FOMENTO (EMTI)": "programa_fomento",
            "PROCESSO DE MUNICIPALIZAÇÃO": "processo_municipalizacao",
            "TURNO": "turno",
            "TIPO DE MEDIAÇÃO PEDAGÓGICA": "tipo_mediacao",
            "ENSINO MODALIDADE": "ensino_modalidade",
            "ENSINO NÍVEL": "ensino_nivel",
            "CÓD. COMPOSIÇÃO": "cod_composicao",
            "COMPOSIÇÃO": "composicao",
            "SÉRIE": "serie",
            "CÓD. TURMA": "codigo_turma",
            "TURMA": "turma",
            "LOCAL DE FUNCIONAMENTO DIFERENCIADO": "local_diferenciado",
            "INTEGRAL": "integral",
            "MULTISSERIADA": "multisseriada",
            "PARCEIRO": "parceiro",
            "TURMA EM EXTENSÃO?": "turma_em_extensao",
            "EXTENSÃO (RURAL / URBANA)": "extensao_rural_urbana",
            "NOME EXTENSÃO": "nome_extensao",
            "DISTÂNCIA DA ESCOLA SEDE EM KM": "distancia_sede_km",
            "CAPACIDADE": "capacidade",
            "QTDE. ALUNOS FREQUENTES": "qtd_alunos_frequentes",
            "QTDE. ALUNOS TRANSFERIDOS": "qtd_alunos_transferidos",
            "QTDE. INFREQUÊNCIA ESCOLAR": "qtd_infrequencia_escolar",
            "QTDE. ALUNOS FALECIDOS": "qtd_alunos_falecidos"
        }
        df_ds = df_ds.rename(columns=rename_cols)

        # Substituição global de NaN, Na, 'nan' e strings vazias por None
        df_ds = df_ds.replace({np.nan: None, pd.NA: None, 'nan': None, 'NaN': None, '': None})

        # Sanitização de códigos numéricos
        df_ds["codigo_turma"] = df_ds["codigo_turma"].astype(str).str.split('.').str[0].str.strip()
        df_ds["inep"] = df_ds["inep"].astype(str).str.split('.').str[0].str.strip()

        # Mapeamento do INEP para unidade_id
        unidades_map = {
            str(u.inep).strip(): u.id 
            for u in Unidade.query.filter(Unidade.inep.isnot(None)).all()
        }

        df_ds["unidade_id"] = df_ds["inep"].map(unidades_map)

        logging.info("Limpando registros antigos da tabela SGDP_TURMAS.")
        db.session.query(Turma).delete()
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

        logging.info(f"Inserindo {len(df_ds)} registros na tabela SGDP_TURMAS.")
        novos_registros = []
        for row in df_ds.itertuples():
            unid_id = _to_int(getattr(row, "unidade_id", None))
            cod_turma = _to_int(getattr(row, "codigo_turma", None))
            
            novos_registros.append(
                Turma(
                    unidade_id=unid_id,
                    codigo_turma=cod_turma,
                    dep_administrativa=_clean_val(getattr(row, "dep_administrativa", None), 100),
                    convenio=_clean_val(getattr(row, "convenio", None), 100),
                    localizacao=_clean_val(getattr(row, "localizacao", None), 100),
                    programa_fomento=_clean_val(getattr(row, "programa_fomento", None), 100),
                    processo_municipalizacao=_clean_val(getattr(row, "processo_municipalizacao", None), 100),
                    turno=_clean_val(getattr(row, "turno", None), 50),
                    tipo_mediacao=_clean_val(getattr(row, "tipo_mediacao", None), 100),
                    ensino_modalidade=_clean_val(getattr(row, "ensino_modalidade", None), 100),
                    ensino_nivel=_clean_val(getattr(row, "ensino_nivel", None), 100),
                    cod_composicao=_to_int(getattr(row, "cod_composicao", None)),
                    composicao=_clean_val(getattr(row, "composicao", None), 200),
                    serie=_clean_val(getattr(row, "serie", None), 50),
                    turma=_clean_val(getattr(row, "turma", None), 100),
                    local_diferenciado=_clean_val(getattr(row, "local_diferenciado", None), 100),
                    integral=_clean_val(getattr(row, "integral", None), 3),
                    multisseriada=_clean_val(getattr(row, "multisseriada", None), 3),
                    parceiro=_clean_val(getattr(row, "parceiro", None), 100),
                    turma_em_extensao=_clean_val(getattr(row, "turma_em_extensao", None), 3),
                    extensao_rural_urbana=_clean_val(getattr(row, "extensao_rural_urbana", None), 50),
                    nome_extensao=_clean_val(getattr(row, "nome_extensao", None), 150),
                    distancia_sede_km=_clean_val(getattr(row, "distancia_sede_km", None), 50),
                    capacidade=_to_int(getattr(row, "capacidade", None)),
                    qtd_alunos_frequentes=_to_int(getattr(row, "qtd_alunos_frequentes", None)),
                    qtd_alunos_transferidos=_to_int(getattr(row, "qtd_alunos_transferidos", None)),
                    qtd_infrequencia_escolar=_to_int(getattr(row, "qtd_infrequencia_escolar", None)),
                    qtd_alunos_falecidos=_to_int(getattr(row, "qtd_alunos_falecidos", None))
                )
            )

        db.session.bulk_save_objects(novos_registros)
        db.session.commit()

        set_ultima_atualizacao("SGDP_TURMAS")
        logging.info("Atualização de Turmas finalizada com sucesso.")

        return {
            "html": f"<div class='alert alert-success m-0'>Sucesso! <strong>{len(novos_registros)}</strong> turmas carregadas em SGDP_TURMAS.</div>",
            "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        }

    except Exception as e:
        db.session.rollback()
        logging.error(f"Erro ao atualizar Turmas: {str(e)}")
        raise e