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
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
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

    # # Verifica se já foi feita a atualização diária
    # modification_timestamp = os.path.getmtime(atual)
    # if datetime.fromtimestamp(modification_timestamp).date() == datetime.today().date():
    #     logging.info("A verificação diária já foi realizada.")
    #     return None

    # # Substitui os arquivos
    # os.remove(antigo)
    # os.rename(atual, antigo)
    # shutil.copy(PATH_MODULACOES_ANALITICO, atual)

    # # Carrega os dados
    # df_antigo = pd.read_excel(antigo, dtype="str")
    # df_atual = pd.read_excel(atual, dtype="str")

    # # Identifica as planilhas antes de concatená-las
    # df_antigo["qual"] = "antigo"
    # df_atual["qual"] = "atual"

    # # Concatena os dataframes e remove as duplicatas para verificar as diferenças
    # df = pd.concat([df_antigo, df_atual], ignore_index=True)
    # df = df.drop_duplicates(subset=["vinculo", "funcao_id", "mdl", "carga_horaria"],keep=False)

    ###################
    df = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Frequência\analitico_concatenado.xlsx", dtype="str")

    return df


def _verificar_dados(df: pd.DataFrame):
    """Busca o vínculo relacionado à convocação por meio da inscrição e das datas de convocação e início."""

    for i, row in df.iterrows():

        # Busca o id do servidor a ser verificado
        vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
        servidor = vinculo.servidor
        servidor_id = servidor.id

        # Verifica os dados gerais para inserção
        vinculos_ativos = servidor.vinculos_ativos
        for vinculo in vinculos_ativos:
            pass

        # Cria o registro na base de dados
        pendencia = PendenciaSFR(
            servidor_id=servidor_id,
            tipo="Automática",
            dados_para_insercao={},
            status="Pendente",
            usuario_id=None)
        db.session.add(pendencia)
    db.session.commit()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_modulacoes():
    """
    Função para verificar as alterações na modulação que devem ser verificadas no ponto eletrônico.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    dados = _obter_dados()

    if dados is not None:
        logging.info("Corrigindo as inconsistências.")
        _verificar_dados(dados)
        set_ultima_atualizacao("SGDP_SISTEMA_FREQUENCIA_PENDENCIAS_SFR")

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    