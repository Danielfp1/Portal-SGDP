from app.config.db import db
from app.models.sistema_de_registro_de_admissao_tce.DadosServidores import DadosServidores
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
            servidores = DadosServidores.query.filter(
                DadosServidores.admitido == 1,
                or_(
                    DadosServidores.nome.ilike(f"%{pesquisa}%"),
                    DadosServidores.cpf.ilike(f"%{pesquisa}%"),
                    DadosServidores.processo.ilike(f"%{pesquisa}%")
                )
            ).order_by(DadosServidores.nome).all()
        else:
            # Filtra por status
            servidores = DadosServidores.query.filter(
                DadosServidores.status == status,
                DadosServidores.admitido == 1,
                or_(
                    DadosServidores.nome.ilike(f"%{pesquisa}%"),
                    DadosServidores.cpf.ilike(f"%{pesquisa}%"),
                    DadosServidores.processo.ilike(f"%{pesquisa}%")
                )
            ).order_by(DadosServidores.nome).all()
    else:  
        if status == 'Todos':
            # Retorna todos os servidores
            servidores = DadosServidores.query.filter(DadosServidores.admitido == 1).order_by(DadosServidores.nome).all()
        else:
            # Filtra por status
            servidores = DadosServidores.query.filter(DadosServidores.status == status, DadosServidores.admitido == 1).order_by(DadosServidores.nome).all()


    return servidores