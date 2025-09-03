# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import os
import shutil

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
from app.utils.db_utils import set_ultima_atualizacao
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    PATH_MODULACOES_ANALITICO
)

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _obter_dados():
    """Obtém os registros filtrados pelas convocações aprovadas na entrevista e que não possuem vínculo relacionado ainda."""

    # Caminho absoluto do caminho na rede
    antigo = r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Frequência\analitico_antigo.xlsx"
    atual = r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Frequência\analitico_atual.xlsx"

    # Substitui os arquivos
    os.remove(atual)
    os.rename(atual, antigo)
    shutil.copy(PATH_MODULACOES_ANALITICO, atual)

    # Carrega os dados
    df_antigo = pd.read_excel(antigo, dtype="str")
    df_atual = pd.read_excel(atual, dtype="str")

    # Identifica as planilhas antes de concatená-las
    df_antigo["qual"] = "antigo"
    df_atual["qual"] = "atual"

    # Concatena os dataframes e remove as duplicatas para verificar as diferenças
    df = pd.concat([df_antigo, df_atual], ignore_index=True)
    df = df.drop_duplicates(subset=["vinculo", "funcao_id", "mdl", "carga_horaria"],keep=False)

    return df


def _verificar_dados(df: pd.DataFrame):
    """Busca o vínculo relacionado à convocação por meio da inscrição e das datas de convocação e início."""

    for i in df.index:
        pass

    # for convocacao in dados:
    #     vinculo = Vinculo.query\
    #         .join(Servidor, Servidor.id == Vinculo.servidor_id)\
    #         .filter(Servidor.cpf == convocacao.inscricao.cpf,
    #                 Vinculo.situacao_vinculo == "Contratado Temporário",
    #                 Vinculo.data_inicio > convocacao.data_convocacao)\
    #         .first()
    #     convocacao.vinculo_id = vinculo.id if vinculo else None

    # db.session.commit()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_processo_seletivo():
    """
    Função para verificar as alterações na modulação que devem ser verificadas no ponto eletrônico.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    dados = _obter_dados()

    logging.info("Corrigindo as inconsistências.")
    _verificar_dados(dados)
    # set_ultima_atualizacao("SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES")

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    