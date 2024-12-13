# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from flask_login import current_user
from sqlalchemy import func, or_, text

# Imports locais
from app.config.db import db
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_agendamentos.Agendamento import Agendamento
from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional
from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def get_coordenacao_regional_by_usuario(usuario: Usuario):
    """
    Função para retornar a coordenação regional da unidade em que um usuário está lotado.
    """
    
    # Busca o vínculo ativo do usuário
    servidor = current_user.servidor
    vinculo_id = Vinculo.query.filter(Vinculo.servidor_id == servidor.id, or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date())).first().id

    # Busca a unidade de lotação do usuário
    unidade = Unidade.query.join(Modulacao, Modulacao.unidade_id == Unidade.id).filter(Modulacao.vinculo_id == vinculo_id).first()

    # Retorna a coordenação regional da unidade
    return unidade.coordenacao_regional


def get_agendamentos(coordenacao_regional_id: int, status: str = None, query: str = None, page: int = 1):
    """
    Função para retornar todos os agendamentos de uma determinada coordenação regional.
    """

    # Inicia a query
    query_obj = Agendamento.query\
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Agendamento.coordenacao_regional_id)\
        .join(Servidor, Servidor.id == Agendamento.servidor_id)\
        .filter(Agendamento.coordenacao_regional_id == coordenacao_regional_id)

    # Filtra pelo status
    if status:
        if status == "Pendentes":
            query_obj = query_obj.filter(Agendamento.status.ilike("Pendente"))
        elif status == "Concluídos":
            query_obj = query_obj.filter(Agendamento.status.ilike("%Concluído%") | Agendamento.status.ilike("%Cancelado%"))

    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Servidor.nome.ilike(f"%{query}%"),
                Servidor.cpf.ilike(f"%{query}%"),
                Agendamento.descricao.ilike(f"%{query}%"),
                func.DATE_FORMAT(Agendamento.data_agendamento, '%d/%m/%Y %H:%M').ilike(f"%{query}%"),
                Agendamento.status.ilike(f"%{query}%")
            )
        )

    # Ordena os resultados
    query_obj = query_obj.order_by(Agendamento.data_agendamento.asc())

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=10)

    # Formata os dados do agendamento
    agendamentos = [
        {
            "id": agendamento.id,
            "data": agendamento.data_agendamento.strftime("%d/%m/%Y"),
            "hora": agendamento.data_agendamento.strftime("%H:%M"),
            "cpf": agendamento.servidor.cpf,
            "nome": agendamento.servidor.nome,
            "descricao": agendamento.descricao,
            "status": agendamento.status
        }
        for agendamento in query_result.items
    ]

    # Retorna os atendimentos
    return {
        "agendamentos": agendamentos,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }


def cancelar_agendamento_service(id: int):
    """
    Cancela um agendamento.

    Args:
        id (int): ID do agendamento.

    Returns:
        dict: Resultado da operação com status e mensagem.
    """

    try:
        # Recupera o agendamento a ser cancelado
        agendamento = Agendamento.query.get(id)

        # Verifica se o agendamento existe
        if not agendamento:
            return {"status": "error", "message": "Agendamento não encontrado."}

        # Altera o status do agendamento para cancelado
        agendamento.status = "Cancelado pela regional"

        # Salva as alterações no banco de dados
        db.session.commit()

        # Retorna a mensagem de sucesso
        return {"status": "success", "message": "Agendamento cancelado."}
    
    except Exception as e:

        # Desfaz as alterações no banco de dados
        db.session.rollback()

        # Retorna a mensagem de erro
        return {"status": "error", "message": "Erro ao cancelar agendamento."}
    

def concluir_agendamento_service(id: int):
    """
    Conclui um agendamento.

    Args:
        id (int): ID do agendamento.

    Returns:
        dict: Resultado da operação com status e mensagem.
    """

    try:
        # Recupera o agendamento a ser concluído
        agendamento = Agendamento.query.get(id)

        # Verifica se o agendamento existe
        if not agendamento:
            return {"status": "error", "message": "Agendamento não encontrado."}

        # Altera o status do agendamento para concluído
        agendamento.status = "Concluído"

        # Salva as alterações no banco de dados
        db.session.commit()

        # Retorna a mensagem de sucesso
        return {"status": "success", "message": "Agendamento concluído."}
    
    except Exception as e:

        # Desfaz as alterações no banco de dados
        db.session.rollback()

        # Retorna a mensagem de erro
        return {"status": "error", "message": "Erro ao concluir agendamento."}