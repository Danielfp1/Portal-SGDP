# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
import logging

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.config.db import db
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Municipio import Municipio
from app.models.base.Referencia import Referencia
from app.models.base.ReferenciaModulacao import ReferenciaModulacao
from app.models.base.Unidade import Unidade
from app.models.base.UnidadeHistorico import UnidadeHistorico
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_REFERENCIAS, PATH_REFERENCIAS_MODULACAO
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""
    query = str(Referencia.query.statement)
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    return pd.read_excel(PATH_REFERENCIAS, dtype="str")


def _calcular_diferencas(df_banco, df_rhnet):
    """Calcula as diferenças entre os DataFrames."""

    # Remove registros iguais
    diff = return_diff(df_banco, df_rhnet, ["mes", "ano", "comparativos_de_diferencas", "comparativos", "bloqueios", "entrega_tesouro"], ["banco", "rhnet"])

    # Retorna as diferenças
    diff = diff_to_return_updates(diff, ["mes", "ano"], ("banco", "rhnet"), ["_banco", "_rhnet"])

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Remove os registros que estão apenas no banco de dados
    diff = diff[diff["merge"] != "left_only"]

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o registro ainda não existe no banco de dados
        if row.merge == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            _adicionar_novo_registro(row)

        # Verifica se a unidade já existe no banco de dados, mas foi modificada
        elif row.merge == "both":

            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se a unidade está ativa no banco de dados, mas não apareceu no rhnet
        else:

            # Não ocorrerão essas situações
            pass

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> None:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.
    """

    # Cria o registro
    referencia = Referencia(
        mes=row.mes,
        ano=row.ano,
        comparativos_de_diferencas=row.comparativos_de_diferencas_rhnet,
        comparativos=row.comparativos_rhnet,
        bloqueios=row.bloqueios_rhnet,
        entrega_tesouro=row.entrega_tesouro_rhnet
    )
    db.session.add(referencia)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura a referência no banco de dados
    referencia = Referencia.query.filter_by(mes=row.mes, ano=row.ano).first()

    # Atualiza os dados
    referencia.comparativos_de_diferencas = row.comparativos_de_diferencas_rhnet
    referencia.comparativos = row.comparativos_rhnet
    referencia.bloqueios = row.bloqueios_rhnet
    referencia.entrega_tesouro = row.entrega_tesouro_rhnet


def _registrar_status_folha(df_rhnet: pd.DataFrame) -> None:
    """
    Registra a data em que a folha de pagamento abriu ou fechou.

    Args:
        df_rhnet (pd.DataFrame): Dados extraídos do RHNet.
    """

    # A planilha traz só a referência que o RHNet mostra na página inicial
    linha = df_rhnet.iloc[0]

    # Ignora a execução em que o webscraping não conseguiu verificar a folha
    if pd.isna(linha.status_folha):
        return

    # Busca a referência da planilha
    referencia = Referencia.query.filter_by(mes=linha.mes, ano=linha.ano).first()
    hoje = date.today()

    # A folha fecha por volta do dia 21 e passa de 5 a 7 dias fechada: do dia 24 em diante o
    # fechamento observado ainda é o mesmo, por isso a data só é gravada até o dia 23
    if linha.status_folha == "False" and hoje.day <= 23:
        referencia.fechamento_real = hoje

    # A abertura é o dia em que o RHNet passa a mostrar a referência nova com a folha aberta, por
    # isso a data entra uma vez só, enquanto a coluna ainda está vazia
    elif linha.status_folha == "True" and not referencia.abertura_real:
        referencia.abertura_real = hoje

    # Envia as alterações para o banco de dados
    db.session.commit()


def _registrar_calendario_modulacao() -> None:
    """
    Grava o calendário de modulação lido do site da modulação. A planilha fica vazia quando a imagem não pôde ser lida.
    """

    # Cria ou atualiza o registro do mês e ano lidos da imagem
    for linha in pd.read_excel(PATH_REFERENCIAS_MODULACAO, dtype="str").replace({np.nan: None}).itertuples():
        referencia_modulacao = ReferenciaModulacao.query.filter_by(mes=linha.mes, ano=linha.ano).first()
        if not referencia_modulacao:
            referencia_modulacao = ReferenciaModulacao(mes=linha.mes, ano=linha.ano)
            db.session.add(referencia_modulacao)
        referencia_modulacao.modulacao = linha.modulacao
        referencia_modulacao.bloqueio_sige = linha.bloqueio_sige
        referencia_modulacao.validacoes_finais = linha.validacoes_finais
        referencia_modulacao.comparativo = linha.comparativo

    # Envia as alterações para o banco de dados
    db.session.commit()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_referencias():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de referências.")
    df_banco = _obter_dados_banco()
    df_rhnet = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências de referências.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    _registrar_status_folha(df_rhnet)

    logging.info("Atualizando o calendário de modulação.")
    _registrar_calendario_modulacao()

    set_ultima_atualizacao("SGDP_REFERENCIAS")

    logging.info("Atualização de referências finalizada.")
    return {
        "html": diff_updates_to_html(diff, ["mes", "ano"], ["mes", "ano", "comparativos_de_diferencas", "comparativos", "bloqueios", "entrega_tesouro"], ["_banco", "_rhnet"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }