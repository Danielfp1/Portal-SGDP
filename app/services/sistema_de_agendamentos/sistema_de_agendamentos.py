# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros

# Imports locais
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_agendamentos.Agendamento import Agendamento
from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def get_agendamentos(coordenacao_regional_id: int):
    """
    Função para retornar todos os agendamentos de uma determinada coordenação regional.
    """

    # Busca os agendamentos da coordenação regional
    agendamentos = Agendamento.query.filter(AgendamentoCoordenacaoRegional.coordenacao_regional_id == coordenacao_regional_id).all()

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