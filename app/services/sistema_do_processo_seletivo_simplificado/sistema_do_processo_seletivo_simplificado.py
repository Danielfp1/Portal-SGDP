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
                Inscricao.id.ilike(f"%{query}%"),
                Inscricao.posicao.ilike(f"%{query}%"),
                Inscricao.data_nascimento.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Inscricao.disciplina.ilike(f"%{query}%"),
                Inscricao.tipo_formacao.ilike(f"%{query}%"),
                Inscricao.pontuacao_formacao.ilike(f"%{query}%"),
                Inscricao.pontuacao_curso_complementar.ilike(f"%{query}%"),
                Inscricao.pontuacao_experiencia.ilike(f"%{query}%"),
                Inscricao.pontuacao_total.ilike(f"%{query}%"),
                Inscricao.concorrencia.ilike(f"%{query}%"),
                Inscricao.cnh.ilike(f"%{query}%"),
                Inscricao.situacao.ilike(f"%{query}%")
            )
        )

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=10)

    # Formata os dados do agendamento
    inscricoes = [
        {
            "id": inscricao.id,
            "posicao": inscricao.posicao,
            "nome": inscricao.nome,
            "data_nascimento": inscricao.data_nascimento.strftime("%d/%m/%Y"),
            "municipio": inscricao.municipio.nome,
            "disciplina": inscricao.disciplina,
            "tipo_formacao": inscricao.tipo_formacao,
            "pontuacao_formacao": inscricao.pontuacao_formacao,
            "pontuacao_curso_complementar": inscricao.pontuacao_curso_complementar,
            "pontuacao_experiencia": inscricao.pontuacao_experiencia,
            "pontuacao_total": inscricao.pontuacao_total,
            "concorrencia": inscricao.concorrencia,
            "cnh": inscricao.cnh,
            "situacao": inscricao.situacao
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
