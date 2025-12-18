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
from app.config.requests import requests_session
from app.utils.selenium_utils import *
from app.utils.sei_utils import *
from app.utils.sei_API_utils import *
from app.utils.db_utils import set_ultima_atualizacao
from app.models.base.ProcessosSEI import ProcessosSEI
from app.config.db import db
from app.config.requests import requests_session
from app.models.sistema_de_aposentadoria.Analista import Analista

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    df = pd.read_excel(os.path.join(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Processos\Processos Abertos", f'Processos {datetime.now().strftime("%d-%m-%Y")}.xlsx'), dtype=str)
    return df


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove caracteres indesejados
    df = df.replace(' ', None)
    df = df.replace(np.nan, None)

    # Retorna o DataFrame
    return df


def _atualizar_dados(df):
    """Atualiza os dados no banco de dados."""

    # Define a data de hoje
    data = datetime.now().date()

    # Remove os processos de hoje
    processos = ProcessosSEI.query.filter(ProcessosSEI.data==data).all()
    for processo in processos:
        db.session.delete(processo)

    # Percorre os dados
    for i in df.index:
        
        # Reatribuição de processos da GEVAN
        if df.at[i, 'unidade'] == 'SEDUC/SUAP-06631' and df.at[i, 'atribuicao'] is None:
            
            # Verifica se ele já estava atribuído a alguém anteriormente
            p = ProcessosSEI.query\
                .filter(ProcessosSEI.processo==df.at[i, 'processo'],
                        ProcessosSEI.atribuicao.isnot(None))\
                .order_by(ProcessosSEI.data.desc())\
                .first()
                
            if p is not None:
                analista = Analista.query.filter(Analista.usuario_sei == p.atribuicao).first()
                if analista and analista.usuario_sei not in ['marac']:
                    try:
                        json = requisicao_atribuir_processo(6631, df.at[i, 'processo'], analista.usuario_id_sei)
                        if json["data"] == "1":
                            df.at[i, 'atribuicao'] = analista.usuario_sei
                            logging.info(f"Reatribuído o processo {df.at[i, 'processo']} para o analista {analista.usuario_sei}.")
                    except Exception as e:
                        logging.error(f"Erro ao reatribuir o processo {df.at[i, 'processo']}: {str(e)}")
        
        # Adiciona o processo no banco de dados
        processo = ProcessosSEI(data=data,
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

    # Confirma as alterações no banco de dados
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