# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import sys
import os

# Imports de terceiros
import pandas as pd

# Imports locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
from app.config.db import db
from app.config.config import create_context
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_INSTITUICOES_ENSINO
from app.models.sistema_de_inclusao.InstituicaoEnsino import InstituicaoEnsino
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_instituicoes_banco():
    """Obtém as instituições do banco de dados."""
    # Criando a query para obter as instituições do banco de dados
    query = str(InstituicaoEnsino.query.statement)
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_instituicoes_rhnet():
    """Obtém as instituicoes extraídas do rhnet."""
    return pd.read_excel(PATH_INSTITUICOES_ENSINO, dtype="str")


def _atualizar_dados(diff):
    """Atualiza as instituicoes no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se a função já existe no banco de dados, mas sumiu da modulação
        else:
                
            # Verifica o registro
            _verificar_registro(row, diff)
            
    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco, df_webscraping):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_webscraping, "id", ["nome", "uf", "pais"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> InstituicaoEnsino:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        InstituicaoEnsino: Novo registro adicionado ao banco de dados.
    """
        
    # Cria e retorna o novo registro
    return InstituicaoEnsino(
        id=row.id,
        nome=row.nome_rhnet,
        uf=row.uf_rhnet,
        pais=row.pais_rhnet)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    instituicao = InstituicaoEnsino.query.get(row.id)

    # Atualiza o registro
    instituicao.nome = row.nome_rhnet
    instituicao.uf = row.uf_rhnet
    instituicao.pais = row.pais_rhnet
    

def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada. Apenas copia os dados do banco para mostrar na tabela de diferenças em update_to_html.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "nome"] = row.nome_banco

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_instituicoes():
    """
    Função para atualizar as instituições do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados das instituições.")
    df_banco = _obter_instituicoes_banco()
    df_webscraping = _obter_instituicoes_rhnet()

    logging.info("Corrigindo as inconsistências das instituições.")
    diff = _calcular_diferencas(df_banco, df_webscraping)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_SGDP_SISTEMA_INCLUSAO_INSTITUICOES_ENSINO")
    
    logging.info("Atualização das instiutições finalizada.")
    return {
        # "html": update_to_html(diff, "id", ("_banco", "_modulacao"), ["id", "descricao"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }


if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():
        atualizar_instituicoes()