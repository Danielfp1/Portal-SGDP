# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import traceback

# Imports de terceiros
from sqlalchemy import func, text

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
                Inscricao.disciplina.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%")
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
            "municipio_id": inscricao.municipio_id,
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
            "status": [convocacao.status for convocacao in inscricao.convocacoes][-1] if inscricao.convocacoes else "Aguardando convocação",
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


def get_solicitacoes_by_processo_id_and_query(processo_id: str, status: str, query: str, page: int, current_user: Usuario):
    """Retorna todas as solicitações de um processo seletivo simplificado feitas pelo usuário logado."""

    # Inicia a query
    query_obj = Solicitacao.query\
        .join(Municipio, Municipio.id == Solicitacao.municipio_id)\
        .join(Usuario, Usuario.id == Solicitacao.usuario_id)\
        .join(Servidor, Servidor.id == Usuario.servidor_id)\
        .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
        .filter(Solicitacao.processo_id == processo_id, Solicitacao.usuario_id == current_user.id)
    
    # Filtra pelo status
    if status:
        match status:
            case "Pendentes":
                query_obj = query_obj.filter(Solicitacao.status == "Pendente")
            case "Deferidos":
                query_obj = query_obj.filter(Solicitacao.status == "Deferido")
            case "Indeferidos":
                query_obj = query_obj.filter(Solicitacao.status == "Indeferido")
            case "Cancelados":
                query_obj = query_obj.filter(Solicitacao.status == "Cancelado pelo usuário.")

    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Solicitacao.id.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Solicitacao.disciplina.ilike(f"%{query}%"),
                Solicitacao.motivo.ilike(f"%{query}%")
            )
        )


    # Ordena os resultados
    query_obj = query_obj.order_by(Solicitacao.id.desc())

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=15)

    # Formata os dados do agendamento
    solicitacoes = [
        {
            "id": solicitacao.id,
            "municipio": solicitacao.municipio.nome,
            "municipio_id": solicitacao.municipio.id,
            "disciplina": solicitacao.disciplina,
            "motivo": solicitacao.motivo,
            "data_solicitacao": solicitacao.data_solicitacao.strftime("%d/%m/%Y"),
            "status": solicitacao.status,
            "observacao": solicitacao.observacao if solicitacao.observacao else ""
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


def get_solicitacoes_deferidas_by_processo_id_and_query(processo_id: str, query: str, page: int):
    """Retorna todas as solicitações de um processo seletivo simplificado feitas pelo usuário logado."""

    # Inicia a query
    query_obj = Solicitacao.query\
        .join(Municipio, Municipio.id == Solicitacao.municipio_id)\
        .join(Usuario, Usuario.id == Solicitacao.usuario_id)\
        .join(Servidor, Servidor.id == Usuario.servidor_id)\
        .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
        .filter(Solicitacao.processo_id == processo_id, Solicitacao.status == "Deferido")
    
    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Solicitacao.id.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Solicitacao.disciplina.ilike(f"%{query}%"),
                Solicitacao.motivo.ilike(f"%{query}%")
            )
        )

    # Ordena os resultados
    query_obj = query_obj.order_by(Solicitacao.id.desc())

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=15)

    # Formata os dados do agendamento
    solicitacoes = []
    for solicitacao in query_result.items:
        ultima_convocacao = Convocacao.query.filter(Convocacao.solicitacao_id == solicitacao.id).order_by(Convocacao.id.desc()).first()
        # habilitar_nova_convocacao = ultima_convocacao.status in ["Aguardando publicação", "Convocado", "Desistencia Formal", "Desistencia Informal", "Finalizado sem possibilidade de retorno", "Prazo contratual finalizado"]
        solicitacoes.append({
            "id": solicitacao.id,
            "municipio": solicitacao.municipio.nome,
            "municipio_id": solicitacao.municipio.id,
            "disciplina": solicitacao.disciplina,
            "motivo": solicitacao.motivo,
            "data_solicitacao": solicitacao.data_solicitacao.strftime("%d/%m/%Y"),
            "status": ultima_convocacao.status,
        })

    # Retorna os atendimentos
    return {
        "solicitacoes": solicitacoes,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }


def get_municipios_by_lotacao_usuario(current_user: Usuario):
    """Retorna todos os municípios da coordenação que o usuário logado está lotado."""

    # Busca o vínculo ativo do usuário
    sql = text("SELECT id FROM SGDP_VIEW_VINCULOS_ATIVOS WHERE servidor_id = :servidor_id")
    vinculo_id = db.session.execute(sql, {"servidor_id": current_user.servidor.id}).first()[0]

    # Busca a unidade de lotação do usuário
    unidade = Unidade.query.join(Modulacao, Modulacao.unidade_id == Unidade.id).filter(Modulacao.vinculo_id == vinculo_id).first()

    # Verifica se o usuário é da CENTRALIZADA
    if unidade.coordenacao_regional_id == 1:
        return Municipio.query.all()

    # Busca os municipios das unidades inferiores a unidade de lotação do usuário
    return Municipio.query.join(Unidade, Unidade.municipio_id == Municipio.id).filter(Unidade.unidade_superior == unidade.mdl).all()


def get_disciplinas_by_processo_id(processo_id: str):
    """Retorna todas as disciplinas de um processo seletivo simplificado."""
    query_obj = Inscricao.query.filter(Inscricao.processo_id == processo_id).with_entities(Inscricao.disciplina).distinct().all()
    return [inscricao.disciplina for inscricao in query_obj]


def criar_solicitacao(processo_id: str, municipio_id: str, disciplina: str, motivo: str, usuario: int):
    """Cria uma solicitação de um processo seletivo simplificado."""

    try:
        # Cria a solicitação
        solicitacao = Solicitacao(
            processo_id=processo_id,
            municipio_id=municipio_id,
            disciplina=disciplina,
            motivo=motivo,
            data_solicitacao=datetime.now(),
            status="Pendente",
            usuario_id=usuario
        )
        db.session.add(solicitacao)
        db.session.commit()

        # Retorna o resultado
        return {"message": "Solicitação criada com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao criar uma nova solicitação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao criar solicitação.", "status": "error"}
    

def cancelar_solicitacao(solicitacao_id: str):
    """Cancela uma solicitação de um processo seletivo simplificado."""
    
    try:
        # Busca a solicitação
        solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()

        # Cancela a solicitação
        solicitacao.status = "Cancelado pelo usuário."
        db.session.commit()

        # Retorna o resultado
        return {"message": "Solicitação cancelada com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao cancelar uma solicitação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao cancelar solicitação.", "status": "error"}
    

def atualizar_solicitacao(solicitacao_id: str, municipio_id: int, disciplina: str, motivo: str, usuario: int):
    """Atualiza uma solicitação de um processo seletivo simplificado."""
    
    try:
        # Busca a solicitação
        solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()

        # Verifica se a solicitação está pendente
        if solicitacao.status != "Pendente":
            return {"message": "Solicitação não pode ser atualizada pois não está pendente.", "status": "error"}
        
        # Verifica se a solicitação pertence ao usuário
        if solicitacao.usuario_id != usuario.id:
            return {"message": "Solicitação não pode ser atualizada pois não pertence ao usuário.", "status": "error"}

        # Atualiza a solicitação
        solicitacao.municipio_id = municipio_id
        solicitacao.disciplina = disciplina
        solicitacao.motivo = motivo
        db.session.commit()

        # Retorna o resultado
        return {"message": "Solicitação atualizada com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao atualizar uma solicitação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao atualizar solicitação.", "status": "error"}
    

def atualizar_inscricao(inscricao_id: str, municipio_id: int):
    """Atualiza uma solicitação de um processo seletivo simplificado."""
    
    try:
        # Busca a solicitação
        inscricao = Inscricao.query.filter(Inscricao.id == inscricao_id).first()

        # Verifica se a inscrição possui convocações
        for convocacao in inscricao.convocacoes:
            if convocacao.status in ["Aguardando publicação", "Convocado", "Desistencia Formal", "Desistencia Informal", "Finalizado sem possibilidade de retorno", "Prazo contratual finalizado"]:
                return {"message": "Inscrição não pode ser atualizada: " + convocacao.status, "status": "error"}

        # Atualiza a inscrição
        inscricao.municipio_id = municipio_id
        db.session.commit()

        # Retorna o resultado
        return {"message": "Inscrição atualizada com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao atualizar uma solicitação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao atualizar solicitação.", "status": "error"}


def selecionar_inscricao():
    """Seleciona uma inscrição de um processo seletivo simplificado de acordo com a ordem de classificação na ampla concorrência e no sistema de cotas."""

    try:
        # Verificar regras de seleção
        # Busca a primeira inscrição habilitada
        return 36216
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao selecionar uma inscrição: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao selecionar inscrição.", "status": "error"}
    

def atualizar_status_solicitacao(solicitacao_id: str, status: str, observacao: str):
    """Atualiza o status de uma solicitação de um processo seletivo simplificado."""
        
    try:
        # Busca a solicitação
        solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()

        # Atualiza o status da solicitação
        solicitacao.status = status
        solicitacao.observacao = observacao

        # Cria uma convocação para as solicitações deferidas
        if status == "Deferido":
            convocacao = Convocacao(
                inscricao_id=selecionar_inscricao(),
                solicitacao_id=solicitacao_id,
                status="Aguardando publicação")
            db.session.add(convocacao)

        # Commita a transação
        db.session.commit()

        # Retorna o resultado
        return {"message": "Status da solicitação atualizado com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao atualizar o status de uma solicitação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao atualizar status da solicitação.", "status": "error"}