# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
# from app.services.sistema_do_processo_seletivo_simplificado.despacho_concluir_solicitacao import concluir_solicitacao_service
# from app.services.sistema_do_processo_seletivo_simplificado.despacho_resultado_analise import resultado_analise_contratacao
# from app.services.sistema_do_processo_seletivo_simplificado.resposta_entrevista_sei import despacho_entrevista_sei
from app.services.sistema_do_processo_seletivo_simplificado.email import *
# from app.services.sistema_do_processo_seletivo_simplificado.despacho_convocacao import inserir_despacho_convocacao
from app.services.sistema_do_processo_seletivo_simplificado.zoom import agendar_entrevista_convocado, excluir_reuniao_zoom
from app.services.sistema_do_processo_seletivo_simplificado.informativo_convocacao_emergencial import gerar_informativo_convocacao_emergencial
# from app.services.sistema_do_processo_seletivo_simplificado.despacho_convocacao_aptos_inaptos import declaracao_aptos_inaptos
from app.services.sistema_do_processo_seletivo_simplificado.lancar_convocacoes import publica_convocacao, publica_convocacao_emergencial, publica_convocacao_emergencial_especifico
from app.utils.exceptions import ErroEncaminharEmail, ErroCriarReuniao
from app.utils.email_utils import testar_conexao_smtp
from app.utils.sei_API_utils import requisicao_consultar_processo

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_do_processo_seletivo_simplificado_blueprint = Blueprint('sistema_do_processo_seletivo_simplificado', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_do_processo_seletivo_simplificado_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def selecionar_processo_page():
    """
    Rota para a página de seleção do processo seletivo.

    - / (GET) - Rota para a página de seleção do processo seletivo.

    Returns:
        render_template: Template HTML da página de seleção do processo seletivo.
    """

    try:

        # Faz uma requisição para buscar os processos seletivos
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/crud/ProcessoSeletivo")

        # Verifica se a requisição foi bem sucedida
        data = response.json()
        if data["status"] == "error":
            flash(data["message"], data["status"])
            return redirect(url_for("home_page.home"))
        
        # Processos seletivos
        processos = data["records"]

        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/selecionar_processo/selecionar_processo.html", processos=processos)
    
    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao buscar os processos seletivos simplificados.", "error")

        # Loga o erro
        logging.error('Erro ao buscar os processos seletivos simplificados: ' + str(e) + '\n' + traceback.format_exc())

        # Redireciona para a página inicial
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
    
@sistema_do_processo_seletivo_simplificado_blueprint.route("/get_processo_ativo")
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def consultar_processo_ativo():
    """
    Rota para retornar o processo seletivo ativo.

    - / (GET) - Rota para retornar o id do processo seletivo ativo.

    Returns:
        processoId: Id do processo seletivo que está atualmente com status "ativo".
    """
    try:
        # Faz uma requisição para buscar o processo seletivo ativo
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/sistema_do_processo_seletivo_simplificado/get_processo_ativo")

        # Tenta extrair os dados da resposta
        data = response.json()

        # Verifica se houve erro na resposta
        if data["status"] == "error":
            return "Erro ao recuperar o processo ativo."

        # Retorna o id do processo ativo como texto simples (ou usa como quiser)
        return str(data["data"]["processo_id"])

    except Exception as e:
        return "Erro ao recuperar o processo ativo."
       

@sistema_do_processo_seletivo_simplificado_blueprint.route("/home")
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema do processo seletivo simplificado.

    - / (GET) - Rota para a página inicial do sistema do processo seletivo simplificado.

    Returns:
        render_template: Template HTML da página inicial do sistema do processo seletivo simplificado.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema do Processo Seletivo Simplificado")

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/home/home.html", nivel_acesso=nivel_acesso)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/criar_solicitacoes", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def criar_solicitacoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Busca os dados da página
    try:

        # Busca o processo seletivo
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/crud/ProcessoSeletivo/{processo_id}")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Processo seletivo
        processo = data["record"]
        
        # Busca a lista de status de solicitação
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacao_status_list")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Lista de status de solicitação
        status_list = data["data"]

        # Verifica se os parâmetros são válidos
        if status not in status_list:
            logging.error(f"Parâmetro inválido: {status}")
            flash("Parâmetros inválidos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

        # Busca as solicitações do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacoes_by_processo_id_and_query", json={"processo_id": processo_id, "status": status, "query": query, "page": page, "page_size": 15, "usuario_id": session["usuario"]["id"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as solicitações do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Solicitações paginadas
        solicitacoes_paginated = data["data"]

        # Busca os municípios do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/municipios_by_lotacao_usuario", json={"servidor_id": session["servidor"]["id"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar os municípios do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

        # Municípios
        municipios = data["data"]

        # Busca as disciplinas do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/disciplinas_by_processo_id", json={"processo_id": processo_id})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as disciplinas do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Disciplinas
        disciplinas = data["data"]

        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/criar_solicitacoes/criar_solicitacoes.html", 
                            processo=processo, 
                            solicitacoes=solicitacoes_paginated["solicitacoes"],
                            status=status,
                            query=query,
                            pages=solicitacoes_paginated["pages"],
                            page=solicitacoes_paginated["page"],
                            municipios=municipios,
                            disciplinas=disciplinas,
                            status_list=status_list)

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao buscar os dados para a solicitação.", "error")

        # Loga o erro
        logging.error('Erro ao buscar os dados para a solicitação: ' + str(e) + '\n' + traceback.format_exc())

        # Redireciona para a página inicial
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/criar_solicitacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def criar_solicitacoes_page_crud_solicitacoes():
    """
    Rota para criar, editar ou deletar uma solicitação.

    - / (POST) - Rota para criar, editar ou deletar uma solicitação.

    Returns:
        redirect: Redireciona para a página de criar solicitações.
    """
    
    # Valida a ação
    if request.form.get("action") not in ["criar_solicitacao", "editar_solicitacao", "cancelar_solicitacao", "concluir_solicitacao"]:
        flash("Ação inválida.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
    
    # Valida os parâmetros de acordo com a ação
    if (request.form.get("action") == "criar_solicitacao" and (not request.form.get("municipio") or not request.form.get("disciplina") or not request.form.get("processo") or not request.form.get("carga_horaria") or not request.form.get("turno") or not request.form.get("motivo")))\
    or (request.form.get("action") == "editar_solicitacao" and (not request.form.get("municipio") or not request.form.get("disciplina") or not request.form.get("processo") or not request.form.get("solicitacao_id") or not request.form.get("carga_horaria") or not request.form.get("turno")))\
    or (request.form.get("action") == "cancelar_solicitacao" and not request.form.get("solicitacao_id"))\
    or (request.form.get("action") == "concluir_solicitacao" and not request.form.get("solicitacao_id-concluir-solicitacao")):
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

    # Busca os dados da página
    try:

        # Cria a solicitação de acordo com a ação passada no formulário da requisição
        if request.form.get("action") == "criar_solicitacao":
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/criar_solicitacao", json={"processo_id": request.args.get('processo_id'), "municipio_id": request.form.get("municipio"), "disciplina": request.form.get("disciplina"), "processo_sei": request.form.get("processo"), "usuario_id": session["usuario"]["id"], "carga_horaria": request.form.get("carga_horaria"), "turno": request.form.get("turno"), "motivo": request.form.get("motivo"), "qtd_meses": request.form.get("qtd_meses")})
            data = response.json()
        elif request.form.get("action") == "editar_solicitacao":
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/atualizar_solicitacao", json={"solicitacao_id": request.form.get("solicitacao_id"), "municipio_id": request.form.get("municipio"), "disciplina": request.form.get("disciplina"), "processo_sei": request.form.get("processo"), "usuario_id": session["usuario"]["id"], "carga_horaria": request.form.get("carga_horaria"), "turno": request.form.get("turno"), "motivo": request.form.get("motivo"), "qtd_meses": request.form.get("qtd_meses")})
            data = response.json()
        elif request.form.get("action") == "cancelar_solicitacao":
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/cancelar_solicitacao", json={"solicitacao_id": request.form.get("solicitacao_id")})
            data = response.json()
        elif request.form.get("action") == "concluir_solicitacao":
            # # Faz a inclusão do despacho no processo de contratação
            # response = concluir_solicitacao_service(session["modulacao"]['unidade']['mdl'], request.form.get("inscricao_nome-concluir-solicitacao"), request.form.get("inscricao_id-concluir-solicitacao"), request.form.get("processo_sei-concluir-solicitacao"), session["modulacao"]['unidade']['coordenacao_regional']['nome'])
            # data = response[0]
            
            # # Verifica se a requisição foi bem sucedida
            # if data["status"] == "error":
            #     logging.error(f"Erro ao inserir documento de conclusão no processo: {data['message']} - {data['traceback']}")
            #     flash(data["message"], data["status"])
            #     return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
                    
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/concluir_solicitacao", json={"solicitacao_id": request.form.get("solicitacao_id-concluir-solicitacao"), "status": request.form.get("status")})
            data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

        # Registra log
        registrar_log("info", f"Usuário {session['servidor']['nome']} realizou a ação {request.form.get('action')} no sistema do processo seletivo simplificado.")

        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao criar a solicitação.", "error")

        # Loga o erro
        logging.error('Erro ao criar a solicitação: ' + str(e) + '\n' + traceback.format_exc())

        # Volta para a página de criar solicitações
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/buscar_inscricao_convocacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def criar_solicitacoes_page_buscar_inscricao_convocacao():
    """
    Rota para buscar a inscrição relacionada à última convocação de uma solicitação.

    - / (POST) - Rota para buscar a inscrição relacionada à última convocação de uma solicitação.

    Returns:
        jsonify: JSON com a próxima inscrição a ser convocada.
    """

    # Busca os argumentos da requisição
    data = request.get_json()

    # Verifica se os parâmetros são válidos
    if not data.get("solicitacao_id"):
        return {"message": "Parâmetros inválidos.", "status": "error"}, 400

    try:

        # Busca a próxima inscrição
        solicitacao_id = data["solicitacao_id"]
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_inscricao_convocacao", json={"solicitacao_id": solicitacao_id})
        response.raise_for_status()
        data = response.json()

        # Retorna a inscrição
        return data["data"], 200
    
    except Exception as e:

        # Retorna mensagem de erro
        logging.error('Erro ao buscar a inscrição: ' + str(e) + '\n' + traceback.format_exc())
        return {"message": "Erro ao buscar a inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500
    

@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def consultar_inscricoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.
    - / (POST) - Rota para editar uma inscrição.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Busca os argumentos da URL
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
    
    # Verifica o acesso à pasta Z:\SUPGDP\PSS_REGIONAIS
    if not os.path.exists(r"Z:\SUPGDP\PSS_REGIONAIS"):
        flash("Verifique o seu acesso à pasta Z.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    try:
        # Busca os dados da página
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_consultar_inscricoes_page_data", json={"processo_id": processo_id, "servidor_id": session["servidor"]["id"], "query": query, "page": page, "page_size": 15})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

        # Busca os dados da página
        processo = data["processo"]
        regioes = data["regioes"]
        inscricoes_paginated = data["inscricoes"]
        pages = data["pages"]
        page = data["page"]

        # Verificação de declaração de bom comportamento cadastrada para cada inscrição na pasta Z
        for inscricao in inscricoes_paginated:
            arquivo = os.path.join(f"Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\DECLARACOES_PSS_2024", f"{inscricao['inscricao']}.pdf")
            if os.path.exists(arquivo):
                inscricao["declaracao"] = True
                
        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/consultar_inscricoes/consultar_inscricoes.html", 
                            processo=processo,
                            regioes=regioes,
                            query=query if query else "",
                            nivel_acesso=get_nivel_acesso_usuario("Sistema do Processo Seletivo Simplificado"),
                            inscricoes=inscricoes_paginated, 
                            pages=pages, 
                            page=page,
                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id))
    
    except Exception as e:

        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao buscar os dados para a inscrição.", "error")
        logging.error('Erro ao buscar os dados para a inscrição: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/analisar_solicitacoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista")
def analisar_solicitacoes_page():
    """
    Rota para a página de análise de solicitações do processo seletivo.

    - / (GET) - Rota para a página de análise de solicitações do processo seletivo.
    - / (POST) - Rota para editar o status de uma solicitação.

    Returns:
        render_template: Template HTML da página de análise de solicitações do processo seletivo.
    """

    # Requisição para criar uma nova solicitação
    if request.method == "POST":

        # Valida os parâmetros de acordo com a ação
        if not request.form.get("id") or not request.form.get("status-solicitacao"):
            flash("Preencha todos os campos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

        if request.form.get("status-solicitacao") == "Indeferido" and not request.form.get("observacao"):
            flash("Preencha o motivo do indeferimento.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

        try:
            # # Verifica se o status é de deferido
            # if request.form.get("status-solicitacao") ==  "Deferido":
            #     # Inseri o despacho do resultado no processo
            #     response =  resultado_analise_contratacao(request.form.get("municipio"), session["modulacao"]['unidade']['mdl'], request.form.get("processo"))
                 
            #     data = response[0]
            #     if data["status"] == "error":
            #         raise Exception("não foi posivel gerar despacho")
                
            # Requisição para buscar a solicitação
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_solicitacao_by_id", json={"solicitacao_id": request.form.get("id")})
            data = response.json()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"Erro ao buscar a solicitação: {data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
            
            # Solicitação
            solicitacao = data["data"]

            # Verifica se a solicitação já foi analisada
            if solicitacao["status"]["status"] != "Em análise":
                flash("Solicitação já foi analisada.", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

            # Requisição para atualizar o status da solicitação
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/atualizar_status_solicitacao", json={"solicitacao_id": request.form.get("id"), "status": request.form.get("status-solicitacao"), "observacao": request.form.get("observacao")})
            data = response.json()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"Erro ao atualizar o status da solicitação: {data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
            
            # Registra log
            registrar_log("info", f"Usuário {session['servidor']['nome']} atualizou o status da solicitação {request.form.get('id')} no sistema do processo seletivo simplificado.")
            
            # Exibe modal com resultado e prossegue para a página de solicitações
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

        except Exception as e:

            # Exibe mensagem de erro
            flash("Erro ao analisar a solicitação.", "error")

            # Loga o erro
            logging.error('Erro ao analisar a solicitação: ' + str(e) + '\n' + traceback.format_exc())

            # Volta para a página de solicitações
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    try:

        # Busca a lista de status de solicitação
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacao_status_list")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Lista de status de solicitação
        status_list = data["data"]

        # Verifica se os parâmetros são válidos
        if status not in status_list:
            flash("Parâmetros inválidos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

        # Busca o processo seletivo
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/crud/ProcessoSeletivo/{processo_id}")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Processo seletivo
        processo = data["record"]

        # Busca as solicitações do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacoes_by_processo_id_and_query", json={"processo_id": processo_id, "status": status, "query": query, "page": page, "page_size": 15, "analise": True, "usuario_id": session["usuario"]["id"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as solicitações do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Solicitações paginadas
        solicitacoes_paginated = data["data"]

        # Busca os municípios do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/municipios_by_lotacao_usuario", json={"servidor_id": session["servidor"]["id"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar os municípios do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

        # Municípios
        municipios = data["data"]

        # Busca as disciplinas do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/disciplinas_by_processo_id", json={"processo_id": processo_id})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as disciplinas do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Disciplinas
        disciplinas = data["data"]

        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/analisar_solicitacoes/analisar_solicitacoes.html", 
                            processo=processo,
                            solicitacoes=solicitacoes_paginated["solicitacoes"],
                            status=status,
                            query=query,
                            pages=solicitacoes_paginated["pages"],
                            page=solicitacoes_paginated["page"],
                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id),
                            municipios=municipios,
                            disciplinas=disciplinas,
                            status_list=status_list)
    
    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao buscar os dados para a solicitação.", "error")

        # Loga o erro
        logging.error('Erro ao buscar os dados para a solicitação: ' + str(e) + '\n' + traceback.format_exc())

        # Volta para a página inicial
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
    

@sistema_do_processo_seletivo_simplificado_blueprint.route("/lancar_convocacoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista 2")
def lancar_convocacoes_page():
    """
    Rota para a página de lançamento de convocações do processo seletivo.

    - / (GET) - Rota para a página de lançamento de convocações do processo seletivo.
    - / (POST) - Rota para lançar a convocação de uma inscrição.

    Returns:
        render_template: Template HTML da página de lançamento de convocações do processo seletivo.
    """

    # Requisição para criar uma nova solicitação
    if request.method == "POST":

        try:
            linksReuniao = None

            # Valida a ação
            if request.form.get("action") not in ["lancar_convocacao", "apenas_concluir"]:
                flash("Ação inválida.", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

            # Faz a publicação de uma convocação emergencial
            if request.form.get("inscricao") == "Não há inscrições que atendam aos critérios de seleção.":

                # Busca os dados da solicitação
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_solicitacao_by_id", json={"solicitacao_id": request.form.get("solicitacao_id")})
                json = response.json()

                if json["status"] == "error":
                    flash(json["message"], json["status"])
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
                
                # Verifica se o pss é específico para convocação emergencial
                if request.form.get('pss_id') == '3':
                    resposta = publica_convocacao_emergencial_especifico(request.form.get('disciplina'),
                                                request.form.get("municipio"),
                                                request.form.get("inputLotacao"),
                                                json["data"]["carga_horaria"],
                                                json["data"]["turno"],
                                                json['data']['motivo'],
                                                json['data']['qtd_meses'])
                else:                        
                    # Faz a publicação da convocação emergencial no site da SEDUC
                    resposta = publica_convocacao_emergencial(request.form.get('disciplina'),
                                                request.form.get("municipio"),
                                                request.form.get("inputLotacao"),
                                                json["data"]["carga_horaria"],
                                                json["data"]["turno"])

                # Verifica se a convocação foi bem sucedida
                if resposta['status'] == "error":
                    raise Exception(resposta['message'])

                # Insere um documento no SEI
                resposta_ = gerar_informativo_convocacao_emergencial(request.form.get('disciplina'),
                                                                    request.form.get("municipio"),
                                                                    request.form.get('processo_sei'))
                
                # Verifica se a convocação foi bem sucedida
                if resposta_['status'] == "error":
                    raise Exception("Não foi possível incluir o informativo no processo, exclua a publicação no site da SEDUC e tente novamente.")

                # Faz a requsição para concluir a convocação no banco e encmainhar o email
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/concluir_solicitacao_sem_convocacao", json={"solicitacao_id": request.form.get("solicitacao_id"), "motivo": "Não há inscrições que atendam aos critérios de seleção. Contrato Emergencial", "link": resposta["link"]})
                data = response.json()
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            
            # Apenas conclui a solicitação
            if request.form.get("action") == "apenas_concluir":
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/concluir_solicitacao_sem_convocacao", json={"solicitacao_id": request.form.get("solicitacao_id_concluir_sem_convocacao"), "motivo": "Solicitação concluída a pedido."})
                data = response.json()
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            
            # Valida a inscrição
            if request.form.get("inscricao") == "Erro ao selecionar inscrição.":
                flash(request.form.get("inscricao"), "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            
            # Verifica o entrevistador
            if request.form.get("entrevistador") not in ["SEDUC", "Stefania", "Suzete", "Florescer", "Celia", "Julliane", "Eliane", "CRE"] and request.form.get('inscricao') != "Não há inscrições que atendam aos critérios de seleção.":
                flash("Entrevistador inválido.", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

            # Verifica os parâmetros
            if not request.form.get("disciplina") and not request.form.get("inscricao") or not request.form.get("modalidade") or not request.form.get("entrevistador") or not request.form.get("posicao") or not request.form.get("referencia"):
                flash("Preencha todos os campos.", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

            if request.form.get("disciplina") != "Intérprete de Libras" and (not request.form.get("diaReuniao") or not request.form.get("horaInicio")):
                flash("Preencha a data da entrevista.", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            
            # Testa a conexão para ver se o usuário está apto a encaminhar o email (Solicitar desbloqueio para a TI ou atualizar para enviar pelo server)
            testar_conexao_smtp(os.getenv('EMAIL_PSS'), os.getenv('EMAIL_PSS_KEY'))

            # Busca os dados do candidato para publicar a convocação no site da SEDUC no WordPress
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/inscricoes_by_processo_id_and_query", json={"processo_id": request.args.get('processo_id'), "query": request.form.get('inscricao'), "page": 1, "page_size": 15, "servidor_id": session["servidor"]["id"]})
            dados_inscricao = response.json()
            
            if dados_inscricao["status"] == "error":
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

            url_page_convocacao = publica_convocacao(nome_convocado = dados_inscricao["data"]["inscricoes"][0]['nome'],
                                                     nro_inscricao = dados_inscricao["data"]["inscricoes"][0]['inscricao'],
                                                     posicao = str(request.form.get("posicao")),
                                                     modalidade = request.form.get("modalidade"),
                                                     data = request.form.get('diaReuniao'),
                                                     hora = request.form.get('horaInicio'),
                                                     materia = dados_inscricao["data"]["inscricoes"][0]['disciplina'],
                                                     url = dados_inscricao["data"]["inscricoes"][0]['regiao']['link_wordpress'])
            
            # Gera uma sala de reunião no Zoom
            entrevistador = request.form.get('entrevistador')
            if entrevistador == 'SEDUC':
                client_id = os.getenv('ZOOM_PSS_SEDUC_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_SEDUC_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_SEDUC_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador == 'Stefania':
                client_id = os.getenv('ZOOM_PSS_STEFANIA_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_STEFANIA_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_STEFANIA_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador == 'Suzete':
                client_id = os.getenv('ZOOM_PSS_SUZETE_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_SUZETE_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_SUZETE_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador == 'Celia':
                client_id = os.getenv('ZOOM_PSS_CELIA_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_CELIA_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_CELIA_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador == 'Julliane':
                client_id = os.getenv('ZOOM_PSS_JULLIANE_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_JULLIANE_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_JULLIANE_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador == 'Eliane':
                client_id = os.getenv('ZOOM_PSS_ELIANE_CLIENT_ID')
                client_secret = os.getenv('ZOOM_PSS_ELIANE_CLIENT_SECRET')
                account_id = os.getenv('ZOOM_PSS_ELIANE_ACCOUNT_ID')
                linksReuniao = agendar_entrevista_convocado(
                    request.form.get('diaReuniao'), 
                    request.form.get('horaInicio'), 
                    dados_inscricao["data"]["inscricoes"][0]['nome'],
                    client_id,
                    client_secret,
                    account_id)
            elif entrevistador in ['Florescer', 'CRE']:
                pass
            else:
                raise ErroCriarReuniao('Entrevistador inválido.')

            # Busca os contatos e envia os avisos da convocação por email
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_contato_coordenacao_regional", json={"coordenacao_regional_id": dados_inscricao['data']['inscricoes'][0]['cre']['id'], "nome_coordenacao_regional": "CENTRO DE ATEND. ED. FLORESCER"})
            contato = response.json()
            if contato["status"] == "error":
                flash(data["message"], data["status"])
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            
            if eval(request.form.get('ciranda')):
                email_afin = "euzamary.gouveia@seduc.go.gov.br"
            else:
                email_afin = contato['afin']['contato']

            if('Libras' in request.form.get('disciplina')):
                encaminhar_email_convocacao_interprete(dados_inscricao["data"]["inscricoes"][0]['email'], 
                                            request.form.get('inscricao'), 
                                            dados_inscricao["data"]["inscricoes"][0]['nome'], 
                                            dados_inscricao['data']['inscricoes'][0]['cre']['nome'], 
                                            dados_inscricao["data"]["inscricoes"][0]['regiao']['regiao'], 
                                            dados_inscricao["data"]["inscricoes"][0]['disciplina'], 
                                            request.form.get('posicao'),
                                            request.form.get('modalidade'),
                                            url_page_convocacao)
                encaminhar_email_afin_interprete(email_afin, 
                                      request.form.get('processo_sei'), 
                                      dados_inscricao["data"]["inscricoes"][0]['nome'])
                encaminhar_email_afin_interprete("casgoiania@seduc.go.gov.br", 
                                      request.form.get('processo_sei'), 
                                      dados_inscricao["data"]["inscricoes"][0]['nome'])
            elif entrevistador == 'CRE':
                encaminhar_email_convocacao_alterado(dados_inscricao["data"]["inscricoes"][0]['email'], 
                                            request.form.get('inscricao'), 
                                            dados_inscricao["data"]["inscricoes"][0]['nome'], 
                                            dados_inscricao['data']['inscricoes'][0]['cre']['nome'], 
                                            dados_inscricao["data"]["inscricoes"][0]['regiao']['regiao'], 
                                            dados_inscricao["data"]["inscricoes"][0]['disciplina'], 
                                            request.form.get('posicao'),
                                            request.form.get('modalidade'),
                                            request.form.get('diaReuniao'),
                                            request.form.get('horaInicio'),
                                            url_page_convocacao)
                encaminhar_email_afin_alterado(email_afin, 
                                      request.form.get('processo_sei'), 
                                      request.form.get('diaReuniao'), 
                                      request.form.get('horaInicio'), 
                                      dados_inscricao["data"]["inscricoes"][0]['nome'])
            else:
                encaminhar_email_convocacao(dados_inscricao["data"]["inscricoes"][0]['email'], 
                                            request.form.get('inscricao'), 
                                            dados_inscricao["data"]["inscricoes"][0]['nome'], 
                                            dados_inscricao['data']['inscricoes'][0]['cre']['nome'], 
                                            dados_inscricao["data"]["inscricoes"][0]['regiao']['regiao'], 
                                            dados_inscricao["data"]["inscricoes"][0]['disciplina'], 
                                            request.form.get('posicao'),
                                            request.form.get('modalidade'),
                                            request.form.get('diaReuniao'),
                                            request.form.get('horaInicio'),
                                            linksReuniao['linkCandidato'],
                                            url_page_convocacao)
                encaminhar_email_afin(email_afin, 
                                      request.form.get('processo_sei'), 
                                      request.form.get('diaReuniao'), 
                                      request.form.get('horaInicio'), 
                                      linksReuniao['linkCandidato'], 
                                      dados_inscricao["data"]["inscricoes"][0]['nome'])

            # # Insere o despacho de convocação no SEI
            # response = inserir_despacho_convocacao(dados_inscricao["data"]["inscricoes"][0]['nome'], 
            #                                        request.form.get('inscricao'), 
            #                                        request.form.get('posicao'),
            #                                        dados_inscricao["data"]["inscricoes"][0]['disciplina'],
            #                                        request.form.get("municipio"),
            #                                        request.form.get('diaReuniao'),
            #                                        request.form.get('horaInicio'),
            #                                        request.form.get('processo_sei'),
            #                                        session["modulacao"]['unidade']['mdl'])
            # data = response[0]
            # if data["status"] == "error":
            #     raise Exception("não foi posivel gerar despacho")
            
            # Altera o registro no banco de dados
            if request.form.get("action") == "lancar_convocacao":
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/lancar_convocacao", 
                                                 json={
                                                        "solicitacao_id": request.form.get("solicitacao_id"), 
                                                        "inscricao": request.form.get("inscricao"), 
                                                        "dia_reuniao": request.form.get('diaReuniao'), 
                                                        "horario_entrevista": request.form.get('horaInicio'), 
                                                        "link_entrevistador": linksReuniao['linkEntrevistador'] if linksReuniao else None,
                                                        "entrevistador": entrevistador,
                                                        "processo_id": request.args.get('processo_id'),
                                                        "referencia": request.form.get("referencia"),
                                                       })
                data = response.json()
            
            # Retorna para a página de solicitações e exibe o status
            registrar_log("info", f"Usuário {session['servidor']['nome']} convocou o candidato {request.form.get('inscricao')} para o(a) {entrevistador} no dia {request.form.get('diaReuniao')} às {request.form.get('horaInicio')}.")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
        
        except (ErroEncaminharEmail, ErroCriarReuniao) as e:

            # Deleta a sala de reunião caso ocorra algum erro
            if(linksReuniao and linksReuniao.get("idReuniao")):
                excluir_reuniao_zoom(linksReuniao["idReuniao"], client_id, client_secret, account_id)

            # Exibe mensagem de erro e volta para a página de lançar convocações
            flash(str(e), "error")
            logging.error('Erro ao convocar candidato: ' + str(e) + '\n' + traceback.format_exc())
            registrar_log("error", f"Usuário {session['servidor']['nome']} tentou convocar o candidato {request.form.get('inscricao')} mas houve um erro: {str(e)} - {traceback.format_exc()}")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
        
        except Exception as e:

            # Deleta a sala de reunião caso ocorra algum erro
            if(linksReuniao and linksReuniao.get("idReuniao")):
                excluir_reuniao_zoom(linksReuniao["idReuniao"])

            # Exibe mensagem de erro e volta para a página de lançar convocações
            flash(f"Erro ao criar a solicitação.", "error")
            logging.error('Erro ao convocar candidato: ' + str(e) + '\n' + traceback.format_exc())
            registrar_log("error", f"Usuário {session['servidor']['nome']} tentou convocar o candidato {request.form.get('inscricao')} mas houve um erro: {str(e)} - {traceback.format_exc()}")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    try:

        # Busca a lista de status de solicitação e verifica se os parâmetros são válidos
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacao_status_list")
        data = response.json()

        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        status_list = data["data"]
        if status not in status_list:
            flash("Parâmetros inválidos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Busca o processo seletivo
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/crud/ProcessoSeletivo/{processo_id}")
        data = response.json()

        if data["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        processo = data["record"]

        # Busca as solicitações do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacoes_by_processo_id_and_query", json={"processo_id": processo_id, "status": status, "query": query, "page": page, "page_size": 15, "convocacao": True, "usuario_id": session["usuario"]["id"]})
        data = response.json()

        if data["status"] == "error":
            logging.error(f"Erro ao buscar as solicitações do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        solicitacoes_paginated = data["data"]

        # Renderiza a página
        registrar_log("info", f"Usuário {session['servidor']['nome']} acessou a página de lançamento de convocações do processo seletivo {processo_id}")
        return render_template("sistema_do_processo_seletivo_simplificado/lancar_convocacoes/lancar_convocacoes.html", 
                            processo=processo,
                            solicitacoes=solicitacoes_paginated["solicitacoes"],
                            status=status,
                            query=query,
                            pages=solicitacoes_paginated["pages"],
                            page=solicitacoes_paginated["page"],
                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id),
                            status_list=status_list)
    
    except Exception as e:

        # Exibe mensagem de erro e volta para a página de lançar convocações
        flash("Erro ao buscar os dados para a solicitação.", "error")
        logging.error('Erro ao buscar os dados para a solicitação: ' + str(e) + '\n' + traceback.format_exc())
        registrar_log("error", f"Usuário {session['servidor']['nome']} tentou acessar a página de lançamento de convocações do processo seletivo {processo_id} mas houve um erro: {str(e)} - {traceback.format_exc()}")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
    
    
@sistema_do_processo_seletivo_simplificado_blueprint.route("/proxima_inscricao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista 2")
def lancar_convocacoes_page_selecionar_proxima_inscricao():
    """
    Rota para buscar a próxima inscrição a ser convocada.

    - / (POST) - Rota para buscar a próxima inscrição a ser convocada.

    Returns:
        jsonify: JSON com a próxima inscrição a ser convocada.
    """

    # Busca os argumentos da requisição
    json = request.get_json()

    # Verifica se os parâmetros são válidos
    if not json["processo_seletivo_id"] or not json["municipio"] or not json["disciplina"]:
        return {"message": "Parâmetros inválidos.", "status": "error"}, 400

    try:

        # Busca a próxima inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/selecionar_inscricao", json={"processo_id": json["processo_seletivo_id"], "regiao": json["municipio"], "disciplina": json["disciplina"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a próxima inscrição: {data['message']} - {data['traceback']}")
            return data, 500

        # Retorna a próxima inscrição
        return data, 200
    
    except Exception as e:

        # Loga o erro
        logging.error('Erro ao buscar a próxima inscrição: ' + str(e) + '\n' + traceback.format_exc())

        # Retorna mensagem de erro
        return {"message": "Erro ao buscar a próxima inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500


@sistema_do_processo_seletivo_simplificado_blueprint.route("/entrevistar_convocados", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista")
def entrevistar_convocados_page():
    """
    Rota para a página de análise de entrevistados do processo seletivo.

    - / (GET) - Rota para a página de análise de entrevistados do processo seletivo.
    - / (POST) - Rota para lançar a a avaliação do entrevistado.

    Returns:
        render_template: Template HTML da página de análise de entrevistados do processo seletivo.
    """
    
    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica o acesso à pasta Z:\SUPGDP\PSS_REGIONAIS
    if not os.path.exists(r"Z:\SUPGDP\PSS_REGIONAIS"):
        flash("Verifique o seu acesso à pasta Z.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

    try:

        # Busca o processo seletivo
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/crud/ProcessoSeletivo/{processo_id}")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar o processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Processo seletivo
        processo = data["record"]

        # Busca a lista de status de solicitação
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacao_status_list")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Lista de status de solicitação
        status_list = data["data"]

        # Busca as solicitações do processo seletivo
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/solicitacoes_com_convocacao_by_processo_id_and_query", json={"processo_id": processo_id, "status": status, "query": query, "page": page, "page_size": 15, "entrevista": True, "usuario_id": session["usuario"]["id"]})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as solicitações do processo seletivo: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
        
        # Solicitações paginadas
        solicitacoes_paginated = data["data"]

        # Ajusta os dados recebidos da API
        for solicitacao in solicitacoes_paginated["solicitacoes"]:
            
            # Verifica se a solicitação possui uma declaração
            if solicitacao.get("ultima_convocacao") and os.path.exists(os.path.join(f"Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\DECLARACOES_PSS_2024", f"{solicitacao['ultima_convocacao']['inscricao']['inscricao']}.pdf")):
                    solicitacao["declaracao"] = True
                
        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/entrevistar_convocados/entrevistar_convocados.html", 
                            processo=processo, 
                            solicitacoes=solicitacoes_paginated["solicitacoes"],
                            status=status,
                            query=query,
                            pages=solicitacoes_paginated["pages"],
                            page=solicitacoes_paginated["page"],
                            status_list=status_list)

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao buscar os dados para a solicitação.", "error")

        # Loga o erro
        logging.error('Erro ao buscar os dados para a solicitação: ' + str(e) + '\n' + traceback.format_exc())

        # Volta para a página inicial
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))
    

@sistema_do_processo_seletivo_simplificado_blueprint.route("/concluir_convocacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista")
def entrevistar_convocados_page_concluir_convocacao():
    """
    Rota para concluir a convocação de uma inscrição.

    - / (POST) - Rota para concluir a convocação de uma inscrição.

    Returns:
        redirect: Redireciona para a página de criar solicitações.
    """

    # Busca os argumentos da requisição
    processo_id = request.form.get('conclusao_processo_id')
    solicitacao_id = request.form.get('conclusao_solicitacao_id')
    processo_sei = request.form.get('conclusao_processo_sei')
    inscricao = request.form.get('conclusao_inscricao_hidden')
    status_convocacao = request.form.get('conclusao_status_convocacao')
    motivo = request.form.get('conclusao_motivo')
    termino_licenca = request.form.get('conclusao_licenca')
    documento_comprobatorio_licenca = request.files.get("conclusao_documento")

    # Valida os parâmetros
    if not solicitacao_id or not status_convocacao:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))

    if status_convocacao != "Aprovado na entrevista" and status_convocacao != "Desistência formal" and not (motivo or termino_licenca):
        flash("Preencha o documento da conclusão.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))
    
    try:

        # Salva o documento comprobatória se for uma licença
        if status_convocacao == "Licença médica, paternidade ou maternidade" or status_convocacao == "Desistência formal":

            # Verifica se o arquivo é um PDF
            if documento_comprobatorio_licenca.mimetype not in {'application/pdf', 'image/png', 'image/jpeg'}:
                flash("O arquivo deve ser PDF ou imagem (png/jpeg).", "error")
                return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))

            # Salva o arquivo
            if status_convocacao == "Licença médica, paternidade ou maternidade":
                base_path = r"Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\LICENÇAS_PSS_2024"
            else:
                base_path = r"Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\DESISTENCIAS_PSS_2024"
            i = 1
            while os.path.exists(os.path.join(base_path, f"{inscricao}_{i}.pdf")):
                i += 1
            documento_comprobatorio_licenca.save(os.path.join(base_path, f"{inscricao}_{i}.pdf"))

        # Busca a lista de status de solicitação
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/convocacao_status_list")
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))
        
        # Lista de status de solicitação
        status_list = data["data"]

        # Valida o status de convocação
        if status_convocacao not in status_list:
            flash("Status de convocação inválido.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))
        
        # # Verifica se o status foi de reprovação ou aprovação
        # if not status_convocacao == "Licença médica, paternidade ou maternidade" and not status_convocacao == "Desistência formal":
            
        #     # Cria a declaração no SEI
        #     response = declaracao_aptos_inaptos(request.form.get('conclusao_inscricao_hidden'), session['modulacao']['unidade']['mdl'], status_convocacao, processo_sei)

        #     # Verifica a resposta da requisição
        #     data = response[0]
        #     if data["status"] == "error":
        #         raise Exception("não foi posivel gerar despacho")
        
        # Busca os dados do candidato
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/inscricoes_by_processo_id_and_query", json={"processo_id": processo_id, "query": inscricao, "page": 1, "page_size": 15, "servidor_id": session["servidor"]["id"]})
        dados_inscricao = response.json()
        
        if dados_inscricao["status"] == "error":
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

        # Busca os contatos da coordenação regional
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_contato_coordenacao_regional", json={"coordenacao_regional_id": dados_inscricao['data']['inscricoes'][0]['cre']['id'], "nome_coordenacao_regional": "CENTRO DE ATEND. ED. FLORESCER"})
        contato = response.json()
        
        if contato["status"] == "error":
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

        # Requisição para concluir a convocação
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/concluir_convocacao", json={"solicitacao_id": solicitacao_id, "status_convocacao": status_convocacao, "conclusao_motivo": motivo, "termino_licenca": termino_licenca})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a lista de status de solicitação: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))

        # Registra log
        registrar_log("info", f"Usuário {session['servidor']['nome']} concluiu a entrevista relacionada à solicitação {request.form.get('conclusao_solicitacao_id')} no sistema do processo seletivo simplificado.")
        
        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))
    
    except Exception as e:

        # Volta para a página de criar solicitações e loga o erro
        flash("Erro ao concluir solicitação.", "error")
        logging.error('Erro ao concluir solicitação: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page", **request.args))
    
@sistema_do_processo_seletivo_simplificado_blueprint.route("/anexar_declaracao", methods=['GET','POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuario")
def anexar_declaracao():
    
    # Busca os dados do servidor para salvar o arquivo
    nome = request.form.get("txtNome")
    cpf = request.form.get("txtCpf")
    id_inscricao = request.form.get("txtIdInscricao")
    inscricao = request.form.get("txtInscricao")
    arquivo = request.files["inputDeclaracao"]

    # Verifica se o arquivo foi enviado
    if arquivo.filename == "":
        flash("Selecione um arquivo.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))
    
    # Verifica se o arquivo é um PDF
    if arquivo.mimetype not in {'application/pdf', 'image/png', 'image/jpeg'}:
        flash("O arquivo deve ser PDF ou imagem (png/jpeg).", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))
    
    # Valida os parâmetros
    if not nome or not cpf or not id_inscricao or not inscricao:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))

    try:

        # Salva o arquivo em um diretório e exibe mensagem de sucesso
        arquivo.save(os.path.join("Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\DECLARACOES_PSS_2024", f"{inscricao}.pdf"))
        registrar_log("info", f"Usuário {session['servidor']['nome']} anexou a declaração de {nome} com o ID {id_inscricao} e inscrição {inscricao} no sistema do processo seletivo simplificado.")
        flash("Declaração anexada com sucesso.", "success")

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao salvar a declaração.", "error")
        logging.error('Erro ao salvar a declaração na pasta Z: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/anexar_mudanca_municipio", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuario")
def anexar_mudanca_municipio():
    
    # Busca os dados do servidor para salvar o arquivo
    id = request.form.get("id_modal_editar_inscricao")
    inscricao = request.form.get("inscricao_modal_editar_inscricao")
    municipio = request.form.get("municipio_modal_editar_inscricao")
    documento_mudanca_municipio = request.files["documento_modal_editar_inscricao"]

    # Verifica se o arquivo foi enviado
    if documento_mudanca_municipio.filename == "":
        flash("Selecione um arquivo.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))
    
    # Verifica se o arquivo é um PDF
    if documento_mudanca_municipio.mimetype not in {'application/pdf', 'image/png', 'image/jpeg'}:
        flash("O arquivo deve ser PDF ou imagem (png/jpeg).", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))

    # Valida os parâmetros
    if not id or not municipio:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))

    try:

        # Salva o arquivo em um diretório e exibe mensagem de sucesso
        base_path = r"Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\MUDANCA_MUNICIPIOS_PSS_2024"
        i = 1
        while os.path.exists(os.path.join(base_path, f"{inscricao}_{i}.pdf")):
            i += 1
        documento_mudanca_municipio.save(os.path.join(base_path, f"{inscricao}_{i}.pdf"))

        # Requisição para editar uma inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/atualizar_inscricao", json={"inscricao_id": id, "regiao_id": municipio})
        data = response.json()
        
        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao atualizar a inscrição: {data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))
        
        # Registra o log
        flash("Declaração anexada com sucesso.", "success")
        registrar_log("info", f"Usuário {session['servidor']['nome']} mudou o município da inscrição {inscricao} para {municipio} no sistema do processo seletivo simplificado.")

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao alterar o município.", "error")
        logging.error('Erro ao alterar o município: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/declaracao/<inscricao>")
# Não adicionar as verificações de acesso nessa rota.
# @login_requerido()
# @acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuario") 
def abrir_arquivo(inscricao):
    """
    Rota para abrir o arquivo de declaração.

    - /declaracao/<inscricao> (GET) - Rota para abrir o arquivo de declaração.

    Args:
        inscricao (str): Inscrição do candidato.

    Returns:
        send_file: Arquivo de declaração.
    """

    # Abre o arquivo
    return send_from_directory(r"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\DECLARACOES_PSS_2024", f'{inscricao}.pdf')


@sistema_do_processo_seletivo_simplificado_blueprint.route("/get_cargo_atual_servidor", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuario")
def get_cargo_atual_servidor():
    
    # Busca os dados do servidor
    cpf = request.json.get("cpf")

    # Verifica se o cpf foi informado
    if not cpf:
        logging.error("CPF não informado na rota get_cargo_atual_servidor.")
        return jsonify({"status": "error", "message": "CPF não informado."})

    try:

        # Busca o cargo atual do servidor
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/get_cargo_atual_servidor", json={"cpf": cpf})
        return response.json()

    except Exception as e:

        # Exibe mensagem de erro
        logging.error('Erro ao buscar o cargo atual do servidor: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro ao buscar o cargo atual do servidor."})


@sistema_do_processo_seletivo_simplificado_blueprint.route("/quantidade_de_convocacoes_por_horario_service", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista 2")
def quantidade_de_convocacoes_por_horario():
    """
    Rota para buscar a próxima inscrição a ser convocada.

    - / (POST) - Rota para buscar a próxima inscrição a ser convocada.

    Returns:
        jsonify: JSON com a próxima inscrição a ser convocada.
    """

    # Busca os argumentos da requisição
    data = request.json.get('data')
    hora = request.json.get('hora')
    entrevistador = request.json.get('entrevistador')

    # Verifica se os parâmetros são válidos
    if not data or not hora or not entrevistador:
        return {"message": "Parâmetros inválidos.", "status": "error"}, 400

    try:

        # Busca a próxima inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/quantidade_de_convocacoes_por_horario", json={"data": data, "hora": hora, "entrevistador": entrevistador})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a próxima inscrição: {data['message']} - {data['traceback']}")
            return data, 404

        # Retorna a próxima inscrição
        return data, 200
    
    except Exception as e:

        # Loga o erro
        logging.error('Erro ao buscar a próxima inscrição: ' + str(e) + '\n' + traceback.format_exc())

        # Retorna mensagem de erro
        return {"message": "Erro ao buscar a próxima inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500
    
@sistema_do_processo_seletivo_simplificado_blueprint.route("/escolas_por_regional", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista 2")
def escolas_por_regional():
    """
    Rota usada para buscar as escolas de uma regional.

    - / (POST) - Rota para buscar as escolas de uma regional.

    Returns:
        jsonify: JSON com as escolas de uma regional.
    """

    # Busca os argumentos da requisição
    municipio = request.json.get('municipio')

    # Verifica se os parâmetros são válidos
    if not municipio:
        return {"message": "Parâmetros inválidos.", "status": "error"}, 400

    try:

        # Busca as escolas da regional
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/escolas_por_regional", json={"municipio": municipio})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar as escolas da regional: {data['message']} - {data['traceback']}")
            return data, 404

        # Retorna as escolas da regional
        return data, 200
    
    except Exception as e:

        # Loga o erro
        logging.error('Erro ao buscar a próxima inscrição: ' + str(e) + '\n' + traceback.format_exc())

        # Retorna mensagem de erro
        return {"message": "Erro ao buscar a próxima inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500
    

@sistema_do_processo_seletivo_simplificado_blueprint.route("/buscar_detalhes_inscricao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def buscar_detalhes_inscricao():
    """
    Rota para buscar os detalhes uma inscrição.

    - / (POST) - Rota para buscar os detalhes uma inscrição.

    Returns:
        jsonify: JSON com os detalhes uma inscrição.
    """

    # Busca os argumentos da requisição
    inscricao_id = request.json.get('inscricao_id')

    # Verifica se os parâmetros são válidos
    if not inscricao_id:
        return {"message": "Informe todos os parâmetros.", "status": "error"}, 400

    try:

        # Busca a próxima inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_detalhes_inscricao", json={"inscricao_id": inscricao_id})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a próxima inscrição: {data['message']} - {data['traceback']}")
            return data, 404

        # Retorna a próxima inscrição
        return data, 200
    
    except Exception as e:

        # Retorna uma mensagem de erro
        logging.error('Erro ao buscar os detalhes da inscrição: ' + str(e) + '\n' + traceback.format_exc())
        return {"message": "Erro ao buscar os detalhes da inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500
    

@sistema_do_processo_seletivo_simplificado_blueprint.route("/retificar_inscricao")
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def retificar_inscricao_page():

    # Busca os dados da URL
    processo_id = request.args.get("processo_id")

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/retificar_inscricao/retificar_inscricao.html",
                           voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/retificar_inscricao_page_buscar_detalhes_inscricao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Usuário")
def retificar_inscricao_page_buscar_detalhes_inscricao():
    """
    Rota para buscar os detalhes uma inscrição.

    - / (POST) - Rota para buscar os detalhes uma inscrição.

    Returns:
        jsonify: JSON com os detalhes uma inscrição.
    """

    # Busca os argumentos da requisição
    processo_seletivo_id = request.args.get('processo_id')
    inscricao = request.json.get('inscricao')

    # Verifica se os parâmetros são válidos
    if not processo_seletivo_id or not inscricao:
        return {"message": "Informe todos os parâmetros.", "status": "error"}, 400

    try:

        # Busca os dados da inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_detalhes_inscricao_by_numero_inscricao", json={"inscricao": inscricao, "processo_seletivo_id": processo_seletivo_id})
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a inscrição: {data['message']} - {data['traceback']}")
            return data, 404

        # Retorna os dados da isncrição
        return data, 200
    
    except Exception as e:

        # Retorna uma mensagem de erro
        logging.error('Erro ao buscar os detalhes da inscrição: ' + str(e) + '\n' + traceback.format_exc())
        return {"message": "Erro ao buscar os detalhes da inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500


@sistema_do_processo_seletivo_simplificado_blueprint.route("/retificar_inscricao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def retificar_inscricao_page_retificar_inscricao():

    # Busca os dados do formulário
    processo_id = request.form.get("processo_id")
    inscricao = request.form.get("inscricao")
    tipo_formacao = request.form.get("tipo_formacao")
    pontuacao_formacao = request.form.get("pontuacao_formacao")
    pontuacao_curso_complementar = request.form.get("pontuacao_curso_complementar")
    pontuacao_experiencia = request.form.get("pontuacao_experiencia")
    pontuacao_total = request.form.get("pontuacao_total")
    posicao_ac = request.form.get("posicao_ac")
    posicao_pcd = request.form.get("posicao_pcd")
    posicao_rf = request.form.get("posicao_rf")
    situacao = request.form.get("situacao")
    documento = request.files.get("documento")
    action = request.form.get("action")

    # Verifica se os dados foram preenchidos
    if not processo_id or not inscricao or not tipo_formacao or not pontuacao_formacao\
    or not pontuacao_curso_complementar or not pontuacao_experiencia or not pontuacao_total\
    or not posicao_ac or not action:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.retificar_inscricao_page", **request.args))

    try:

        # Insere o documento na pasta Z
        base_path = "Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\ACAO_JUDICIAL_PSS_2024"
        i = 1
        while os.path.exists(os.path.join(base_path, f"{inscricao}_{i}.pdf")):
            i += 1
        documento.save(os.path.join("Z:\\SUPGDP\\PSS_REGIONAIS\\DOCUMENTOS\\ACAO_JUDICIAL_PSS_2024", f"{inscricao}_{i}.pdf"))

        # Requisição para retificar a inscrição
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/retificar_inscricao", json={
            "inscricao": inscricao,
            "processo_id": processo_id,
            "tipo_formacao": tipo_formacao,
            "pontuacao_formacao": pontuacao_formacao,
            "pontuacao_curso_complementar": pontuacao_curso_complementar,
            "pontuacao_experiencia": pontuacao_experiencia,
            "pontuacao_total": pontuacao_total,
            "posicao_ac": posicao_ac,
            "posicao_pcd": posicao_pcd,
            "posicao_rf": posicao_rf,
            "situacao": situacao,
            "action": action})
        data = response.json()
        if data["status"] == "error":
            logging.error(f"Erro ao buscar a inscrição: {data['message']} - {data['traceback']}")
            flash("Erro ao retificar a inscrição.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.retificar_inscricao_page", **request.args))

        # Registra o log e retorna o resultado
        registrar_log("info", f"Usuário {session['servidor']['nome']} alterou a inscrição do candidato de inscrição nº{inscricao}.")
        flash("Inscrição alterada com sucesso.", "success")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.retificar_inscricao_page", **request.args))

    except Exception as e:
        logging.error('Erro ao retificar a inscrição: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao retificar a inscrição.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.retificar_inscricao_page", **request.args))

@sistema_do_processo_seletivo_simplificado_blueprint.route("/get_link_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Analista")
def get_link_processo():
    """
    Retorna a URL do processo para o cliente para que uma janela no SEI possa ser aberta
    
    """
    dados = request.json # Busca os dados da requisição
    processo = dados['processo']
    
    try:
        # Pega o link do processo vi API 
        response_processo = requisicao_consultar_processo(10994, processo)
        response_processo_data = response_processo.json()
        link_processo = response_processo_data['data']['LinkAcesso']
        
        if link_processo:
            return {"status": "success", "link": link_processo}
        else:
            return {"status": "error", "message": "Link do processo não encontrado."}
      
    except Exception as e:
        logging.error('Erro ao recuperar o link do processo: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao recuperar o link do processo."}