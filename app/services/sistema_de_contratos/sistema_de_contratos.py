# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.models.base.Cargo import Cargo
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

def get_contratos_prestes_a_vencer(query: str = None, page: int = 1):
    """
    Função para retornar os contratos prestes a completar 5 anos.
    """

    # Inicia a query
    query_obj = Vinculo.query\
        .join(Servidor, Servidor.id == Vinculo.servidor_id)\
        .join(Cargo, Cargo.id == Vinculo.cargo_id)

    # Filtra pela query
    if query:
        query_obj = query_obj.filter(Servidor.cpf.ilike(f"%{query}%") | Cargo.descricao.ilike(f"%{query}%"))
        
    # Filtra os contratos prestes a vencer
    primeiro_dia_mes_atual = datetime.now().replace(day=1).date()
    limite = primeiro_dia_mes_atual - timedelta(days=5 * 12 * 30)
    referencia_vencimento = primeiro_dia_mes_atual - timedelta(days=(5 * 12 * 30 + 2 * 30))
    query_obj = query_obj.filter(
        Vinculo.situacao_vinculo.in_(["Contratado Temporário", "CONTRATO TEMPORÁRIO"]),
        Vinculo.data_inicio.between(referencia_vencimento, limite))
    
    # Ordena os resultados
    query_obj = query_obj.order_by(Vinculo.data_inicio.asc())

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=10)
    
    # Retorna os contratos
    return {
        "contratos": query_result.items,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }