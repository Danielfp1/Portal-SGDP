# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def get_ultima_atualizacao_datetime(tabela: str) -> str:
    """
    Retorna a última atualização de uma tabela.

    Args:
        tabela (str): Nome da tabela a ser pesquisada.

    Returns:
        str: Data da última atualização.
    """

    # Busca a atualização
    atualizacao = Atualizacao.query.filter(Atualizacao.tabela == tabela).first()

    # Verifica se a atualização foi encontrada
    if not atualizacao:
        return None

    # Formata a data
    data_ultima_atualizacao = atualizacao.atualizado_em.strftime("%d/%m/%Y %H:%M:%S")

    # Retorna a última atualização
    return data_ultima_atualizacao


def get_ultima_atualizacao_date(tabela: str) -> date:
    """
    Retorna a última atualização de uma tabela.

    Args:
        tabela (str): Nome da tabela a ser pesquisada.

    Returns:
        str: Data da última atualização.
    """

    # Busca a atualização
    atualizacao = Atualizacao.query.filter(Atualizacao.tabela == tabela).first()

    # Verifica se a atualização foi encontrada
    if not atualizacao:
        return None

    # Retorna a última atualização
    return atualizacao.atualizado_em.date()


def set_ultima_atualizacao(tabela: str) -> None:
    """
    Atualiza a data da última atualização de uma tabela.

    Args:
        tabela (str): Nome da tabela a ser atualizada.
    """

    # Busca a atualização
    atualizacao = Atualizacao.query.filter(Atualizacao.tabela == tabela).first()

    # Verifica se a atualização foi encontrada
    if not atualizacao:
        
        # Cria uma nova atualização
        atualizacao = Atualizacao(tabela=tabela)
        db.session.add(atualizacao)

    # Atualiza a data da última atualização
    atualizacao.atualizado_em = datetime.now()

    # Atualiza a data da última atualização
    db.session.commit()