# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
import time

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
try:
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import *
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import *
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    df_processos = pd.read_excel(os.path.join(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Processos\Processos Abertos", f'Processos {datetime.now().strftime("%d-%m-%Y")}.xlsx'), dtype=str)


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove caracteres indesejados
    df = df.replace(' ', None)
    df = df.replace(np.nan, None)

    # Retorna o DataFrame
    return df


def _atualizar_dados(df):
    """Atualiza os dados no banco de dados."""
    for i in df.index:
        processo = ProcessosSEI(data=datetime.now().date(),
                                unidade=df.at[i, 'unidade'],
                                processo=df.at[i, 'processo'],
                                atribuicao=df.at[i, 'atribuicao'],
                                anotacao=df.at[i, 'anotacao'],
                                tipo=df.at[i, 'tipo'],
                                especificacao=df.at[i, 'especificacao'],
                                prioridade=df.at[i, 'prioridade'],
                                interessados=df.at[i, 'interessados'],
                                observacao=df.at[i, 'observacao'],
                                controle_de_prazo=df.at[i, 'controle_de_prazo'],
                                para_devolver=df.at[i, 'para_devolver'],
                                aguardando_retorno=df.at[i, 'aguardando_retorno'],
                                ultima_movimentacao=int(df.at[i, 'ultima_movimentacao']),
                                marcadores=df.at[i, 'marcadores'])
        db.session.add(processo)
    db.session.commit()



def atualizar_processos_sei():
    """
    Função para atualizar os processos abertos do SEI no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """
    
    logging.info("Carregando dados de referências.")
    df = _obter_dados_datasource()
    
    logging.info("Formatando os dados dos processos.")
    df = _formatar_dados(df)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_dados(df)

    set_ultima_atualizacao("SGDP_PROCESSOS_SEI")
    return {"message": "Atualização concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


