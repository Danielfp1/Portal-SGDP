import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.webscraping.buscar_funcoes import relative_path

from app.models.Funcao import Funcao

from app.utils.pandas_utils import retornar_atualizacoes

def atualizar_funcoes():
    """
    Função para obter as funções do banco de dados.

    Returns:
        list: Lista de dicionários com as funções.
    """

    # Obtém as funções do banco de dados
    df_banco = pd.read_sql("SELECT id, descricao, classificacao, data_inicio_da_vigencia, data_fim_da_vigencia FROM SGDP_FUNCOES;", con=db.engine, dtype="str")

    # Obtém as funções extraídas da modulação
    df_modulacao = pd.read_excel(relative_path, dtype="str")

    # Retorna as diferenças entre os DataFrames
    diff = retornar_atualizacoes(df_banco, df_modulacao, "id", ["descricao", "classificacao", "data_inicio_da_vigencia", "data_fim_da_vigencia"], ("_banco", "_modulacao"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    try:

        # Atualiza, insere ou remove as funções no banco de dados de acordo com as diferenças
        for row in diff.itertuples(index=False):
            if row.merge == "right_only":
                funcao = Funcao(
                    id=row.id,
                    descricao=row.descricao_modulacao,
                    classificacao=row.classificacao_modulacao,
                    data_inicio_da_vigencia=row.data_inicio_da_vigencia_modulacao,
                    data_fim_da_vigencia=row.data_fim_da_vigencia_modulacao,
                )
                db.session.add(funcao)
            elif row.merge == "both":
                funcao = Funcao.query.get(row.id)
                funcao.descricao = row.descricao_modulacao
                funcao.classificacao = row.classificacao_modulacao
                funcao.data_inicio_da_vigencia = row.data_inicio_da_vigencia_modulacao
                funcao.data_fim_da_vigencia = row.data_fim_da_vigencia_modulacao

        # Envia as alterações para o banco de dados
        db.session.commit()

    except Exception as e:

        # Registra o erro
        logging.error('Erro ao atualizar as funções: ' + str(e))

        # Retorna uma resposta
        return {"message": "Erro ao atualizar as funções."}

    # Retorna uma resposta
    return {"message": "Funções atualizadas com sucesso."}

