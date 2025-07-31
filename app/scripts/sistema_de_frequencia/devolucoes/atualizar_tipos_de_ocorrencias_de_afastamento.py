# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script atualizar a base de dados com as ocorrências buscadas do RHNet pelo script buscar_tipos_de_ocorrencias_de_afastamento.py quando houver novas ocorrências."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_ocorrencias_banco():
    """Obtém as funções do banco de dados."""
    # Criando a query para obter as funções do banco de dados
    query = str(TipoOcorrenciaDevolucao.query.statement)
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_ocorrencias_rhnet():
    """Obtém as ocorrências extraídas do RHNet."""
    return pd.read_excel("tmp/tipos_de_ocorrencias_de_frequencia_e_afastamento.xlsx", dtype="str")


def _atualizar_dados(diff):
    """Atualiza as ocorrências no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a ocorrência ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se a ocorrência já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se a ocorrência já existe no banco de dados, mas sumiu da modulação
        else:
                
            pass
            
    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_banco, df_rhnet):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_rhnet, "codigo", ["tipo_de_ocorrencia", "grupo_de_ocorrencia"], ("_banco", "_rhnet"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> TipoOcorrenciaDevolucao:
    """
    Adiciona um novo registro ao banco de dados.
    """

    #
    logging.info(f'Adicionando nova ocorrência: {row.codigo} - {row.tipo_de_ocorrencia_rhnet} - {row.grupo_de_ocorrencia_rhnet}')

    # Cria e retorna o novo registro
    return TipoOcorrenciaDevolucao(
        codigo=row.codigo,
        tipo_de_ocorrencia=row.tipo_de_ocorrencia_rhnet,
        grupo_de_ocorrencia=row.grupo_de_ocorrencia_rhnet)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o registro no banco de dados
    ocorrencia = TipoOcorrenciaDevolucao.query.filter(TipoOcorrenciaDevolucao.codigo == row.codigo)

    # Atualiza o registro
    ocorrencia.tipo_de_ocorrencia=row.tipo_de_ocorrencia_rhnet,
    ocorrencia.grupo_de_ocorrencia=row.grupo_de_ocorrencia_rhnet

    # 
    logging.info(f'Atualizando ocorrência: {ocorrencia.codigo} - {ocorrencia.tipo_de_ocorrencia} - {ocorrencia.grupo_de_ocorrencia}')
    

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_ocorrencias():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de funções.")
    df_banco = _obter_ocorrencias_banco()
    df_rhnet = _obter_ocorrencias_rhnet()

    logging.info("Corrigindo as inconsistências de funções.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    
    logging.info("Atualização das funções finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    """
    Executa a função principal quando o script é executado diretamente.
    """
    app = create_context()
    with app.app_context():
        atualizar_ocorrencias()
