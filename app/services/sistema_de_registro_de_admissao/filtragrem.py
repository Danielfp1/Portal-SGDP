from app.config.db import db
from app.models.sistema_de_registro_de_admissao.dadosPS import dados_servidores
from sqlalchemy import or_

def get_servidores(status, pesquisa=None):
    """
    Retorna a lista de atendimentos de acordo com o status.

    Args:
        status (str): Status que será filtrado.

    Returns:
       servidores: Lista de servidores com status requerido.
    """
    if not pesquisa is None:
        if status == 'Todos':
            # Retorna todos os servidores
            servidores = dados_servidores.query.filter(
                dados_servidores.admitido == 1,
                or_(
                    dados_servidores.nome.ilike(f"%{pesquisa}%"),
                    dados_servidores.cpf.ilike(f"%{pesquisa}%"),
                    dados_servidores.processo.ilike(f"%{pesquisa}%")
                )
            ).order_by(dados_servidores.nome).all()
        else:
            # Filtra por status
            servidores = dados_servidores.query.filter(
                dados_servidores.status == status,
                dados_servidores.admitido == 1,
                or_(
                    dados_servidores.nome.ilike(f"%{pesquisa}%"),
                    dados_servidores.cpf.ilike(f"%{pesquisa}%"),
                    dados_servidores.processo.ilike(f"%{pesquisa}%")
                )
            ).order_by(dados_servidores.nome).all()
    else:  
        if status == 'Todos':
            # Retorna todos os servidores
            servidores = dados_servidores.query.filter(dados_servidores.admitido == 1).order_by(dados_servidores.nome).all()
        else:
            # Filtra por status
            servidores = dados_servidores.query.filter(dados_servidores.status == status, dados_servidores.admitido == 1).order_by(dados_servidores.nome).all()


    return servidores