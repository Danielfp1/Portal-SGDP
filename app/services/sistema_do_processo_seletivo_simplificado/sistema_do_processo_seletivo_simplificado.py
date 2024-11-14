# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Chamado import Chamado
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.sistema_processo_seletivo_simplificado.Lista import Lista
from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def get_processos():
    """Retorna todos os processos seletivos simplificados cadastrados no banco de dados."""
    return Processo.query.all()


def get_processo_by_id(processo_id):
    """Retorna um processo seletivo simplificado pelo seu ID."""
    return Processo.query.filter(Processo.id == processo_id).first()


def get_inscricoes_by_processo_id_and_query(processo_id: str, query: str, page: int):
    """Retorna todas as inscrições de um processo seletivo simplificado."""

    # Inicia a query
    query_obj = Inscricao.query\
        .join(Municipio, Municipio.id == Inscricao.municipio_id)\
        .filter(Inscricao.processo_id == processo_id)
    
    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Inscricao.posicao.ilike(f"%{query}%"),
                Inscricao.id.ilike(f"%{query}%"),
                Inscricao.data_nascimento.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Inscricao.disciplina.ilike(f"%{query}%"),
                Inscricao.tipo_formacao.ilike(f"%{query}%"),
                Inscricao.pcd.ilike(f"%{query}%"),
                Inscricao.pontuacao_total.ilike(f"%{query}%"),
            )
        )

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=10)

    # Formata os dados do agendamento
    inscricoes = [
        {
            "posicao": inscricao.posicao,
            "inscricao": inscricao.id,
            "data_nascimento": inscricao.data_nascimento.strftime("%d/%m/%Y"),
            "municipio": inscricao.municipio.nome,
            "disciplina": inscricao.disciplina,
            "tipo_formacao": inscricao.tipo_formacao,
            "pcd": inscricao.pcd,
            "pontuacao_total": inscricao.pontuacao_total
        }
        for inscricao in query_result.items
    ]

    # Retorna os atendimentos
    return {
        "inscricoes": inscricoes,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }
