# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import datetime
import logging
import traceback
import requests

import mailersend

# Imports de terceiros
from flask import send_from_directory, session
from sqlalchemy import func, or_, text

# Imports locais
from app.config.db import db
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Documento import Documento
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
from app.models.sistema_processo_seletivo_simplificado.SolicitacaoStatus import SolicitacaoStatus
from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.sistema_de_acessos.Usuario import Usuario
from app.utils.selenium_utils import iniciar_chrome
from app.config.requests import requests_session


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def get_processos():
    """Retorna todos os processos seletivos simplificados cadastrados no banco de dados."""

    # Busca os processos no banco de dados
    response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/crud/Processo")

    # Verifica se a requisição foi bem sucedida
    if response.status_code == 200:
        return response.json()["records"]
    
    # Retorna uma lista vazia em caso de erro
    return []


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


def get_solicitacao_by_id(solicitacao_id: str):
    """Retorna uma solicitação de um processo seletivo simplificado pelo seu ID."""
    return Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()


def get_solicitacao_status_list():
    """Retorna a lista de status de uma solicitação."""
    status = SolicitacaoStatus.query.all()
    return [s.status for s in status] + ["Pendentes", "Todos"]


def get_convocacao_status_list():
    """Retorna a lista de status de uma convocação."""
    status = ConvocacaoStatus.query.all()
    return [s.status for s in status]


def get_solicitacoes_by_processo_id_and_query(processo_id: str, status: str, query: str, page: int, current_user_id: Usuario = None, analise: bool = False, convocacao: bool = False, entrevista: bool = False):
    """
    Retorna todas as solicitações de um processo seletivo simplificado feitas pelo usuário logado.
    
    Args:
        processo_id (str): ID do processo seletivo simplificado.
        status (str): Status da solicitação. Pode ser "Pendentes", "Todos" ou um status de SolicitacaoStatus.
        query (str): Query de busca.
        page (int): Página da paginação.
        current_user_id (Usuario): Id do usuário logado.
        analise (bool): Flag para indicar o filtro de solicitações pendentes.
        convocacao (bool): Flag para indicar o filtro de solicitações pendentes.
        entrevista (bool): Flag para indicar o filtro  de solicitções pendentes.
    """

    # Inicia a query
    query_obj = Solicitacao.query\
        .join(Municipio, Municipio.id == Solicitacao.municipio_id)\
        .join(Usuario, Usuario.id == Solicitacao.usuario_id)\
        .join(Servidor, Servidor.id == Usuario.servidor_id)\
        .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
        .join(SolicitacaoStatus, SolicitacaoStatus.id == Solicitacao.status_id)\
        .filter(Solicitacao.processo_id == processo_id)
    
    # Filtra pelo usuário
    if current_user_id:
        query_obj = query_obj.filter(Usuario.id == current_user_id)
    
    # Filtra pelo status
    if status:
        match status:
            case "Pendentes":

                if analise:
                    query_obj = query_obj.filter(SolicitacaoStatus.pendente_analise)
                elif convocacao:
                    query_obj = query_obj.filter(SolicitacaoStatus.pendente_convocacao)
                elif entrevista:
                    query_obj = query_obj.filter(SolicitacaoStatus.pendente_entrevista)
                else:
                    query_obj = query_obj.filter(SolicitacaoStatus.pendente_cre)

            case "Todos":
                pass
            case _:
                query_obj = query_obj.filter(SolicitacaoStatus.status == status)

    # Filtra pela query
    if query:
        query_obj = query_obj.filter(
            db.or_(
                Solicitacao.id.ilike(f"%{query}%"),
                Municipio.nome.ilike(f"%{query}%"),
                Solicitacao.disciplina.ilike(f"%{query}%"),
                Solicitacao.processo_sei.ilike(f"%{query}%")
            )
        )


    # Ordena os resultados
    query_obj = query_obj.order_by(Solicitacao.id.desc())

    # Pagina os resultados
    query_result = query_obj.paginate(page=page, per_page=15)

    # Retorna os atendimentos
    return {
        "solicitacoes": query_result.items,
        "page": query_result.page,
        "pages": query_result.pages,
        "total": query_result.total
    }


def get_municipios_by_lotacao_usuario():
    """Retorna todos os municípios da coordenação que o usuário logado está lotado."""

    # Busca o vínculo ativo do usuário
    vinculo_id = Vinculo.query.filter(Vinculo.servidor_id == session["servidor"]["id"], or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date())).first().id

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


def criar_solicitacao(processo_id: str, municipio_id: str, disciplina: str, processo_sei: str, usuario: int):
    """Cria uma solicitação de um processo seletivo simplificado."""

    try:
        # Cria a solicitação
        status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == "Em análise").first().id
        solicitacao = Solicitacao(
            processo_id=processo_id,
            municipio_id=municipio_id,
            disciplina=disciplina,
            processo_sei=processo_sei,
            data_solicitacao=datetime.now(),
            status_id=status_id,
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

        # Altera o status da solicitação
        solicitacao.status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == "Cancelado pelo usuário").first().id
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
    

def atualizar_solicitacao(solicitacao_id: str, municipio_id: int, disciplina: str, processo_sei: str, usuario_id: int):
    """Atualiza uma solicitação de um processo seletivo simplificado."""
    
    try:
        # Busca a solicitação
        solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()

        # Verifica se a solicitação está pendente
        if solicitacao.status.status != "Em análise":
            return {"message": "Solicitação não pode ser atualizada pois não está pendente.", "status": "error"}
        
        # Verifica se a solicitação pertence ao usuário
        if solicitacao.usuario_id != usuario_id:
            return {"message": "Solicitação não pode ser atualizada pois não pertence ao usuário.", "status": "error"}

        # Atualiza a solicitação
        solicitacao.municipio_id = municipio_id
        solicitacao.disciplina = disciplina
        solicitacao.processo_sei = processo_sei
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

        # Busca os status de convocação que permitem edição
        status = [convocacao_status.status for convocacao_status in ConvocacaoStatus.query.filter(ConvocacaoStatus.edicao).all()]

        # Verifica se a inscrição possui convocações
        if inscricao.convocacoes:

            # Verifica o status da última convocação
            if inscricao.convocacoes[-1].status not in status:
                return {"message": "Inscrição não pode ser atualizada: " + inscricao.convocacoes[-1].status, "status": "error"}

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


def selecionar_inscricao(processo_id: int, municipio: str, disciplina: str) -> dict:
    """
    Seleciona uma inscrição de um processo seletivo simplificado de acordo com a ordem de classificação na ampla concorrência e no sistema de cotas.
    
    Args:
        processo_id (int): ID do processo seletivo simplificado.
        municipio (str): Município da inscrição.
        disciplina (str): Disciplina da inscrição.

    Returns:
        dict: Dicionário com a mensagem de retorno e o status da operação.
    """

    try:
        # Verificar regras de seleção
        # Busca a primeira inscrição habilitada
        inscricao = Inscricao.query\
            .join(Processo, Processo.id == Inscricao.processo_id)\
            .filter(Inscricao.situacao == "Habilitado(a)").first()
        
        if not inscricao:
            return {"message": "Não há inscrições que atendam aos critérios de seleção.", "inscricao": None}

        return {
            "message": "Inscrição selecionada com sucesso.", 
            "inscricao": {
                "id": inscricao.id,
                "concorrência": inscricao.concorrencia,
                "posicao_ampla_concorrencia": inscricao.posicao_ampla_concorrencia,
                "posicao_sistema_cotas": inscricao.posicao_sistema_cotas,
            }
        }
    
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
        if status == "Deferido":
            status = "Aguardando convocação"
        solicitacao.status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == status).first().id
        solicitacao.observacao = observacao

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
    

def lancar_convocacao(solicitacao_id: int, inscricao_id: int) -> dict:
    """Cria uma convocação de um processo seletivo simplificado."""

    try:
        # Lança a convocação no Portal Educa
        # if not lancar_convocacao_bot():
        #     return {"message": "Erro ao lançar convocação no Portal Educa.", "status": "error"}
        
        # Envia os emails 
        enviarEmail()


        # # Cria a convocação
        # convocacao = Convocacao(
        #     solicitacao_id=solicitacao_id,
        #     inscricao_id=inscricao_id,
        #     status_id=ConvocacaoStatus.query.filter(ConvocacaoStatus.status == "Candidato convocado").first().id,
        #     data_convocacao=datetime.now()
        # )
        # db.session.add(convocacao)

        # # Altera o status da solicitação
        # solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()
        # solicitacao.status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == "Candidato convocado").first().id

        # Commita a transação
        db.session.commit()

        # Retorna o resultado
        return {"message": "Convocação lançada com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao lançar convocação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao lançar convocação.", "status": "error"}
    

def concluir_convocacao(solicitacao_id: int, status_convocacao: str, numero_documento: str) -> dict:
    """
    Conclui uma convocação de um processo seletivo simplificado.
    
    Args:
        solicitacao_id (int): ID da solicitação.
        status_convocacao (str): Status da convocação.
        numero_documento (str): Número do documento.

    Returns:
        dict: Dicionário com a mensagem de retorno e o status da operação.
    """

    try:

        # Busca os objetos necessários
        solicitacao = Solicitacao.query.filter(Solicitacao.id == solicitacao_id).first()
        convocacao = Convocacao.query.filter(Convocacao.solicitacao_id == solicitacao_id).first()

        # Atualiza os status
        if status_convocacao == "Aprovado na entrevista":
            convocacao.status_id = ConvocacaoStatus.query.filter(ConvocacaoStatus.status == "Aprovado na entrevista").first().id
            solicitacao.status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == "Concluído").first().id
            db.session.commit()
            return {"message": "Convocação concluída com sucesso.", "status": "success"}
        
        # Atualiza os status
        solicitacao.status_id = SolicitacaoStatus.query.filter(SolicitacaoStatus.status == "Analisando documentos").first().id
        documento = Documento(
            inscricao_id=convocacao.inscricao_id,
            tipo=status_convocacao,
            numero_documento=numero_documento)
        db.session.add(documento)
        db.session.commit()

        # Retorna o resultado
        return {"message": "Requisição concluída com sucesso.", "status": "success"}
    
    except Exception as e:

        # Desfaz a transação
        db.session.rollback()

        # Loga o erro
        logging.error("Erro ao concluir convocação: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao concluir convocação.", "status": "error"}
    
def get_documentos():
    return send_from_directory(directory=r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Enzo\teste.pdf", filename="teste.pdf", as_attachment=False)

def lancar_convocacao_bot():
    # Usuario: hudsonoliveira
    # Senha: 1702vovo#

    driver = iniciar_chrome()
    pass

def enviarEmail():
    # TOKEN: mlsn.61247117277b2ffa68f786684eae455db9f44b0cd8123d87ec617bb036750a93

    # Configurações do servidor e login
    # SMTP_SERVER = "smtp.office365.com"
    # SMTP_PORT = 587
    # EMAIL = "samuel.marques@seduc.go.gov.br"
    # PASSWORD = "1072697Ass"
    
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 465
    EMAIL = "samuelcostta2306@gmail.com"
    PASSWORD = "1072697Ass."
    
    mailer = mailersend.NewApiClient()

    from_email = "samuelcostta2306@gmail.com"
    from_password = "your_password"
    api_key= "mlsn.bca54b40811d98d8e31a9e23f6683fa84e4800cf440627a4c47465b82bac3911"

    text = "teste"
    html = "teste"
    subscriber_list = ["icaroccaetano@gmail.com"]
    subject="teste",
    plain_text_content="Teste de envio de email",

    # Configurar o e-mail
    # remetente = EMAIL
    # destinatario = "enzo.cunha@seduc.go.gov.br"
    # assunto = "teste"
    # conteudo = "Esta mensagem é um teste para ver se está tudo funcionando."


    # Criar a mensagem
    # mensagem = MIMEMultipart()
    # mensagem["From"] = remetente
    # mensagem["To"] = destinatario
    # mensagem["Subject"] = assunto
    # mensagem.attach(MIMEText(conteudo, "plain"))

    # try:
    #     with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
    #         server.starttls()
    #         server.login(EMAIL, PASSWORD)
    #         server.sendmail(remetente, destinatario, mensagem.as_string())
    #         return
    # except Exception as e:
    #     print(f"Erro ao enviar o email. Erro: {e}")

    
    
    # Send email and handle response
    try:
        mailer.send(from_email, subscriber_list, subject, html, text)
    except Exception as e:
        print(f"Erro ao enviar o email. Erro: {e}")
