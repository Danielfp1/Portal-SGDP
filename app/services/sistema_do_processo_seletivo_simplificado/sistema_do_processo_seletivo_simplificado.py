# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from sqlalchemy import func

# Imports locais
from app.config.db import db
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.sistema_de_acessos.Usuario import Usuario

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
        .filter(Inscricao.processo_id == processo_id, Inscricao.situacao == "Habilitado(a)")
    
    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Inscricao.id.ilike(f"%{query}%"),
                Inscricao.posicao.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Inscricao.disciplina.ilike(f"%{query}%"),
            )
        )

    # Ordena os resultados por município e disciplina
    query_obj = query_obj.order_by(Municipio.nome, Inscricao.disciplina, Inscricao.posicao_ampla_concorrencia)

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=15)

    # Formata os dados do agendamento
    inscricoes = [
        {
            "id": inscricao.id,
            "cpf": inscricao.cpf,
            "nome": inscricao.nome,
            "nome_mae": inscricao.nome_mae,
            "sexo": inscricao.sexo,
            "rg": inscricao.rg,
            "email": inscricao.email,
            "telefone_residencial": inscricao.telefone_residencial,
            "telefone_celular": inscricao.telefone_celular,
            "data_nascimento": inscricao.data_nascimento.strftime("%d/%m/%Y"),
            "municipio": inscricao.municipio.nome,
            "disciplina": inscricao.disciplina,
            "tipo_formacao": inscricao.tipo_formacao,
            "pontuacao_formacao": inscricao.pontuacao_formacao,
            "pontuacao_curso_complementar": inscricao.pontuacao_curso_complementar,
            "pontuacao_experiencia": inscricao.pontuacao_experiencia,
            "pontuacao_total": inscricao.pontuacao_total,
            "concorrencia": inscricao.concorrencia,
            "posicao_ampla_concorrencia": inscricao.posicao_ampla_concorrencia,
            "posicao_sistema_cotas": inscricao.posicao_sistema_cotas if inscricao.posicao_sistema_cotas else "",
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



def get_solicitacoes_by_processo_id_and_query(processo_id: str, status: str, query: str, page: int, coordenacao_regional_id: int):
    """Retorna todas as solicitações de um processo seletivo simplificado."""

    # Inicia a query
    query_obj = Solicitacao.query\
        .join(Municipio, Municipio.id == Solicitacao.municipio_id)\
        .join(Usuario, Usuario.id == Solicitacao.usuario_id)\
        .join(Servidor, Servidor.id == Usuario.servidor_id)\
        .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
        .filter(Solicitacao.processo_id == processo_id, CoordenacaoRegional.id == coordenacao_regional_id)
    
    # Filtra pelo status
    if status:
        if status == "Pendentes":
            query_obj = query_obj.filter(Solicitacao.status.ilike("Pendente"))
        elif status == "Concluídos":
            query_obj = query_obj.filter(Solicitacao.status.ilike("%Concluído%") | Solicitacao.status.ilike("%Cancelado%"))

    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Solicitacao.id.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Solicitacao.disciplina.ilike(f"%{query}%"),
                Solicitacao.status.ilike(f"%{query}%"),
                Solicitacao.motivo.ilike(f"%{query}%"),
                func.DATE_FORMAT(Solicitacao.data_solicitacao, '%d/%m/%Y').ilike(f"%{query}%"),
            )
        )


    # Ordena os resultados por município e disciplina
    query_obj = query_obj.order_by(Solicitacao.id)

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=15)

    # Formata os dados do agendamento
    solicitacoes = [
        {
            "id": solicitacao.id,
            "municipio": solicitacao.municipio.nome,
            "disciplina": solicitacao.disciplina,
            "quantidade": solicitacao.quantidade,
            "data_solicitacao": solicitacao.data_solicitacao.strftime("%d/%m/%Y"),
            "status": solicitacao.status,
        }
        for solicitacao in query_result.items
    ]

    # Retorna os atendimentos
    return {
        "solicitacoes": solicitacoes,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }


def get_municipios_by_coordenacao_regional_id(coordenacao_regional_id: int):
    """Retorna todos os municípios de uma coordenação regional."""
    query_obj = Municipio.query.filter(Municipio.coordenacao_regional_id == coordenacao_regional_id).all()
    return [municipio.nome for municipio in query_obj]


def get_disciplinas_by_processo_id(processo_id: str):
    """Retorna todas as disciplinas de um processo seletivo simplificado."""
    query_obj = Inscricao.query.filter(Inscricao.processo_id == processo_id).with_entities(Inscricao.disciplina).distinct().all()
    return [inscricao.disciplina for inscricao in query_obj]