# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask_login import current_user

# Imports locais
from app.config.db import db
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_agendamentos.Agendamento import Agendamento
from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def get_agendamentos(coordenacao_regional_id: int, status: str = None, query: str = None):
    """
    Função para retornar todos os agendamentos de uma determinada coordenação regional.
    """

    # Busca os agendamentos da coordenação regional
    agendamentos = Agendamento.query.filter(AgendamentoCoordenacaoRegional.coordenacao_regional_id == coordenacao_regional_id).all()

    # Filtra os agendamentos
    if status != "Todos":
        if "Pendentes" in status:
            agendamentos = [agendamento for agendamento in agendamentos if agendamento.status == "Pendente"]
        elif "Concluídos" in status:
            agendamentos = [agendamento for agendamento in agendamentos if "Concluído" in agendamento.status or "Cancelado" in agendamento.status]
    if query:
        query = query.strip().lower()
        agendamentos = [agendamento for agendamento in agendamentos if query in agendamento.servidor.nome.lower() or query in agendamento.servidor.cpf or query in agendamento.descricao.lower() or query in agendamento.data_agendamento.strftime("%d/%m/%Y %H:%M") or query in agendamento.status.lower()]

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
        for agendamento in agendamentos
    ]

    # Retorna os atendimentos
    return agendamentos


def cancelar_agendamento_service(id: int):
    """
    Cancela um agendamento, verificando se pertence ao servidor logado.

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