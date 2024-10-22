import logging
import pandas as pd

from app.config.db import db
from app.models.Vinculo import Vinculo
from app.models.Cargo import Cargo

from app.services.sistema_banco_de_dados.preprocessing.preprocessar_analitico import relative_path_vinculos as path_vinculos_analitico
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_folha import relative_path_vinculos as path_vinculos_folha

from app.utils.pandas_utils import return_updates, update_to_html

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""
    query = """
        SELECT
            SGDP_VINCULOS.vinculo,
            SGDP_SERVIDORES.cpf,
            SGDP_VINCULOS.situacao_vinculo,
            SGDP_VINCULOS.data_inicio as data_inicio_vinculo,
            SGDP_VINCULOS.data_fim as data_fim_vinculo,
            (SELECT SGDP_VINCULOS_CARGOS.cargo_id FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 0,1) AS cargo_id_primario,
            (SELECT SGDP_VINCULOS_CARGOS.data_inicio FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 0,1) AS data_inicio_cargo_primario,
            (SELECT SGDP_VINCULOS_CARGOS.data_fim FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 0,1) AS data_fim_cargo_primario,
            (SELECT SGDP_VINCULOS_CARGOS.cargo_id FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 1,1) AS cargo_id_secundario,
            (SELECT SGDP_VINCULOS_CARGOS.data_inicio FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 1,1) AS data_inicio_cargo_primario_secundario,
            (SELECT SGDP_VINCULOS_CARGOS.data_fim FROM SGDP_VINCULOS_CARGOS WHERE SGDP_VINCULOS_CARGOS.vinculo_id = SGDP_VINCULOS.id AND SGDP_VINCULOS_CARGOS.data_fim IS NULL OR SGDP_VINCULOS_CARGOS.data_fim  LIMIT 1,1) AS data_fim_cargo_primario_secundario
        FROM 
            SGDP_VINCULOS
        LEFT JOIN
            SGDP_SERVIDORES ON SGDP_VINCULOS.servidor_id = SGDP_SERVIDORES.id;
        """
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_folha = pd.read_csv(path_vinculos_folha, dtype="str")
    df_analitico = pd.read_csv(path_vinculos_analitico, dtype="str")

    # Verificando os servidores modulados que não estão na folha
    apenas_no_analitico = df_analitico[df_analitico['vinculo'].isin(set(df_analitico['vinculo']) - set(df_folha['vinculo']))]

    # Concatenando os DataFrames
    df_folha = pd.concat([df_folha, apenas_no_analitico], ignore_index=True)

    # Retornando o DataFrame
    return df_folha


def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_folha, "vinculo", ["cpf", "situacao_vinculo", "data_inicio_vinculo", "data_fim_vinculo", "cargo_id_primario", "data_inicio_cargo_primario", "data_fim_cargo_primario", "cargo_id_secundario", "data_inicio_cargo_primario_secundario", "data_fim_cargo_primario_secundario"], ("_banco", "_folha"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos vínculos
    novos_vinculos = []

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            servidor = _adicionar_novo_registro(row)
            novos_vinculos.append(servidor)

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both" and row.data_nascimento_folha is not None:

            # Atualiza o registro
            _atualizar_registro(row)

    # Adiciona os novos servidores ao banco de dados
    if novos_vinculos:
        db.session.add_all(novos_vinculos)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Vinculo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

    Returns:
        Vinculo: Objeto Vinculo criado.
    """

    # Cria o servidor
    vinculo = Vinculo(vinculo=row.vinculo_folha, situacao_vinculo=row.situacao_vinculo_folha, data_inicio=row.data_inicio_vinculo_folha, data_fim=row.data_fim_vinculo_folha)
        
    # Retorna o servidor
    return vinculo


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """

    # Procura o vínculo no banco de dados
    vinculo = Vinculo.query.filter_by(vinculo=row.vinculo_banco).first()

    # Atualiza os dados
    vinculo.situacao_vinculo = row.situacao_vinculo_folha
    vinculo.data_inicio = row.data_inicio_vinculo_folha
    vinculo.data_fim = row.data_fim_vinculo_folha

    # Atualiza os cargos
    for cargo in vinculo.cargos:
        pass


def atualizar_vinculos():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo os vínculos do banco de dados.")
    df_banco = _obter_dados_banco()

    logging.info("Obtendo os vínculos extraídos das fontes de dados.")
    df_folha = _obter_dados_datasource()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_folha)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_dados(diff)

    logging.info("Atualização finalizada.")
    return {"html": update_to_html(diff, "cpf", ("_banco", "_folha"), ["cpf", "nome", "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep"], "merge")}