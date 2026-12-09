# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import logging
from datetime import datetime
import pandas as pd
import numpy as np

from app.config.db import db
from app.models.base.Unidade import Unidade
from app.models.base.EscolaEstrutura import EscolaEstrutura
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_ESCOLA_ESTRUTURA
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def atualizar_escola_estrutura():
    """
    Atualiza a tabela SGDP_ESCOLAS_ESTRUTURA realizando a substituição completa dos dados diários.
    """
    try:
        logging.info("Carregando arquivo de Escola Estrutura.")
        df_ds = pd.read_excel(PATH_ESCOLA_ESTRUTURA, dtype="str")

        # Mapeamento completo dos cabeçalhos do .xlsx para os nomes dos atributos do Model no Banco
        rename_cols = {
            "Código Escola": "inep",
            "Dependência Administrativa": "dependencia_administrativa",
            "Convênio": "convenio",
            "Tipo de Atendimento": "tipo_de_atendimento",
            "Localização": "localizacao",
            "Natureza de Ocupação": "natureza_de_ocupacao",
            "Qtde. de Salas Ativas": "salas_ativas",
            "Lab. de Informática": "lab_informatica",
            "Lab. de Ciências": "lab_ciencias",
            "Biblioteca": "biblioteca",
            "Sala de Professores": "sala_professores",
            "Quadra": "quadra",
            "Banheiro com Acessibilidade": "banheiro",
            "Local de Funcionamento": "local_funcionamento",
            "Reg. do Conselho": "registro_conselho",
            "Coordenador(a)": "coordenador",
            "Gestor(a)": "gestor",
            "Logradouro": "logradouro",
            "Programa Fomento (EMTI)": "programa_fomento",
            "Composição": "composicao"
        }
        df_ds = df_ds.rename(columns=rename_cols)

        # Substituição global de NaN, Na, 'nan' e strings vazias por None
        df_ds = df_ds.replace({np.nan: None, pd.NA: None, 'nan': None, 'NaN': None, '': None})

        # Trata a coluna INEP (remove ponto flutuante de conversão excel)
        df_ds["inep"] = df_ds["inep"].astype(str).str.split('.').str[0].str.strip()

        # Mapeia INEP para unidade_id da SGDP_UNIDADES
        unidades_map = {
            str(u.inep).strip(): u.id 
            for u in Unidade.query.filter(Unidade.inep.isnot(None)).all()
        }

        # Associa o unidade_id
        df_ds["unidade_id"] = df_ds["inep"].map(unidades_map)

        # Descarta registros sem correspondência de unidade no banco
        df_validos = df_ds.dropna(subset=["unidade_id"]).drop_duplicates(subset=["unidade_id"])

        logging.info("Limpando registros antigos da tabela SGDP_ESCOLAS_ESTRUTURA.")
        db.session.query(EscolaEstrutura).delete()
        db.session.commit()

        def _clean_val(val, max_len=None):
            """Remove espaços, trata nulos e trunca pelo tamanho máximo da coluna no banco."""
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

        logging.info(f"Inserindo {len(df_validos)} registros na tabela SGDP_ESCOLAS_ESTRUTURA.")
        novos_registros = []
        for row in df_validos.itertuples():
            novos_registros.append(
                EscolaEstrutura(
                    unidade_id=int(row.unidade_id),
                    dependencia_administrativa=_clean_val(getattr(row, "dependencia_administrativa", None), 150),
                    convenio=_clean_val(getattr(row, "convenio", None), 150),
                    tipo_de_atendimento=_clean_val(getattr(row, "tipo_de_atendimento", None), 150),
                    localizacao=_clean_val(getattr(row, "localizacao", None), 150),
                    natureza_de_ocupacao=_clean_val(getattr(row, "natureza_de_ocupacao", None), 150),
                    salas_ativas=_to_int(getattr(row, "salas_ativas", None)),
                    lab_informatica=_clean_val(getattr(row, "lab_informatica", None), 3),
                    lab_ciencias=_clean_val(getattr(row, "lab_ciencias", None), 3),
                    biblioteca=_clean_val(getattr(row, "biblioteca", None), 3),
                    sala_professores=_clean_val(getattr(row, "sala_professores", None), 3),
                    quadra=_clean_val(getattr(row, "quadra", None), 3),
                    banheiro=_clean_val(getattr(row, "banheiro", None), 3),
                    local_funcionamento=_clean_val(getattr(row, "local_funcionamento", None), 150),
                    registro_conselho=_clean_val(getattr(row, "registro_conselho", None), 3),
                    coordenador=_clean_val(getattr(row, "coordenador", None), 150),
                    gestor=_clean_val(getattr(row, "gestor", None), 150),
                    logradouro=_clean_val(getattr(row, "logradouro", None), 500),
                    programa_fomento=_clean_val(getattr(row, "programa_fomento", None), 3),
                    composicao=_clean_val(getattr(row, "composicao", None), 1000)
                )
            )

        db.session.bulk_save_objects(novos_registros)
        db.session.commit()

        set_ultima_atualizacao("SGDP_ESCOLAS_ESTRUTURA")
        logging.info("Atualização de Escola Estrutura finalizada com sucesso.")

        html_summary = f"""
        <div class='alert alert-success m-0'>
            <strong>Carga Diária Concluída!</strong><br>
            Total de registros atualizados na SGDP_ESCOLAS_ESTRUTURA: <strong>{len(novos_registros)}</strong>.
        </div>
        """

        return {
            "html": html_summary,
            "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        }

    except Exception as e:
        db.session.rollback()
        logging.error(f"Erro ao atualizar Escola Estrutura: {str(e)}")
        raise e