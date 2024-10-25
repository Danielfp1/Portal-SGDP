# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.config.db import db
from app.models.Servidor import Servidor
from app.models.Vinculo import Vinculo
from app.models.Cargo import Cargo
from app.models.LogVinculo import LogVinculo
from app.services.sistema_banco_de_dados.page_info.page_info import PATH_VINCULOS_ANALITICO, PATH_VINCULOS_FOLHA, PATH_CONTRATOS_SEM_VINCULOS_FOLHA
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""
    query = """
        SELECT
            SGDP_VINCULOS.vinculo,
            SGDP_SERVIDORES.cpf,
            SGDP_VINCULOS.situacao_vinculo,
            SGDP_VINCULOS.data_inicio,
            SGDP_VINCULOS.data_fim,
            SGDP_VINCULOS.cargo_id,
            'banco' as source
        FROM 
            SGDP_VINCULOS
        LEFT JOIN
            SGDP_SERVIDORES ON SGDP_SERVIDORES.id = SGDP_VINCULOS.servidor_id
        WHERE
            SGDP_VINCULOS.vinculo IS NOT NULL AND
            (SGDP_VINCULOS.data_fim IS NULL OR SGDP_VINCULOS.data_fim > NOW());
        """
    df = pd.read_sql(query, con=db.engine, dtype="str")
    
    # Remove o .0 no final do vinculo e cargo_id
    df['vinculo'] = df['vinculo'].str.replace(r'\.0$', '', regex=True)
    df['cargo_id'] = df['cargo_id'].str.replace(r'\.0$', '', regex=True)

    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_folha = pd.read_csv(PATH_VINCULOS_FOLHA, dtype="str")
    df_analitico = pd.read_csv(PATH_VINCULOS_ANALITICO, dtype="str")
    df_estagiarios = pd.read_csv(PATH_CONTRATOS_SEM_VINCULOS_FOLHA, dtype="str")

    # Verificando os servidores modulados que não estão na folha
    apenas_no_analitico = df_analitico[df_analitico['vinculo'].isin(set(df_analitico['vinculo']) - set(df_folha['vinculo']))]

    # Concatenando os DataFrames
    df_folha = pd.concat([df_folha, apenas_no_analitico], ignore_index=True)

    # Retornando o DataFrame
    return df_folha, df_estagiarios


def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_folha, "vinculo", ["cpf", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id"], ("_banco", "_folha"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos vínculos
    novos_vinculos = []

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se o vínculo ainda não existe no banco de dados
        if row.merge == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            vinculo = _adicionar_novo_registro(row)

            # Adiciona o registro à lista de vínculos a serem adicionados
            if vinculo:
                novos_vinculos.append(vinculo)

        # Verifica se o vínculo já existe no banco de dados, mas foi modificada
        elif row.merge == "both" and row.source_folha != "analitico":

            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
            _verificar_registro(row)
            
    # Adiciona os novos vínculos ao banco de dados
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

    # Verifica se o vínculo já existe no banco de dados (pode não ter sido buscado devido à já estar inativo)
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    # Verifica se o vínculo já existe no banco de dados
    if vinculo:
        return None

    # Busca o servidor no banco de dados
    servidor = Servidor.query.filter(Servidor.cpf == row.cpf_folha).first()

    # Cria o vínculo
    vinculo = Vinculo(vinculo=row.vinculo, servidor_id=servidor.id, cargo_id=row.cargo_id_folha, situacao_vinculo=row.situacao_vinculo_folha, data_inicio=row.data_inicio_folha, data_fim=row.data_fim_folha)

    # Retorna o servidor
    return vinculo


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o vínculo no banco de dados
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    # Atualiza os dados
    vinculo.cargo_id = row.cargo_id_folha
    vinculo.situacao_vinculo = row.situacao_vinculo_folha
    vinculo.data_inicio = row.data_inicio_folha
    vinculo.data_fim = row.data_fim_folha


def _verificar_registro(row: pd.Series) -> None:
    """
    Salva um log para verificar um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
    """

    servidor = Servidor.query.filter(Servidor.cpf == row.cpf).first()
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo and Vinculo.servidor_id == servidor.id).first()
    vinculo.update_logs.append(LogVinculo(mensagem="Verificar por data de exclusão."))


def _atualizar_pessoas_sem_vinculo(df_estagiarios):
    """Atualiza as pessoas sem vínculo no banco de dados."""

    # Itera sobre as pessoas sem vínculo
    for row in df_estagiarios.itertuples(index=False):

        # Busca o servidor no banco de dados
        servidor = Servidor.query.filter(Servidor.cpf == row.cpf).first()

        # Busca o vínculo no banco de dados
        vinculo = Vinculo.query.filter(Vinculo.servidor_id == servidor.id).first()

        # Verifica se o vínculo existe
        if vinculo:

            # Atualiza o vínculo
            vinculo.situacao_vinculo = row.situacao_vinculo
            vinculo.data_inicio = row.data_inicio
            vinculo.data_fim = row.data_fim

        else:

            # Cria um novo vínculo
            vinculo = Vinculo(vinculo=None, servidor_id=servidor.id, cargo_id=None, situacao_vinculo=row.situacao_vinculo, data_inicio=row.data_inicio, data_fim=row.data_fim)

            # Adiciona o novo vínculo ao banco de dados
            db.session.add(vinculo)

    # Envia as alterações para o banco de dados
    db.session.commit()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def atualizar_vinculos():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados.")
    df_banco = _obter_dados_banco()
    df_folha, df_estagiarios = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_folha)
    _atualizar_dados(diff)
    _atualizar_pessoas_sem_vinculo(df_estagiarios)

    logging.info("Atualização de vínculos finalizada.")
    return {
        "html": update_to_html(diff, "vinculo", ("_banco", "_folha"), ["cpf", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }