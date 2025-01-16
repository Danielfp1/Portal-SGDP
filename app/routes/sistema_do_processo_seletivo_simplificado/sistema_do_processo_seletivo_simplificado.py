# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import os
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
# from app.services.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import (
#     get_processos,
    # get_inscricoes_by_processo_id_and_query,
    # get_solicitacoes_by_processo_id_and_query,
    # get_processo_by_id, get_municipios_by_lotacao_usuario,
    # get_disciplinas_by_processo_id,
    # criar_solicitacao,
    # cancelar_solicitacao,
    # atualizar_solicitacao,
    # atualizar_inscricao,
    # atualizar_status_solicitacao,
    # get_solicitacao_status_list,
    # get_solicitacao_by_id,
    # selecionar_inscricao,
    # lancar_convocacao,
    # get_convocacao_status_list,
    # concluir_convocacao,
    # get_documentos
# )
from app.config.requests import requests_session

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
            return render_template("sistema_do_processo_seletivo_simplificado/selecionar_processo/selecionar_processo.html")

        # Renderiza a página
        return render_template("sistema_do_processo_seletivo_simplificado/selecionar_processo/selecionar_processo.html", processos=data["records"])
    
    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao buscar os processos seletivos simplificados.", "error")

        # Redireciona para a página inicial
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))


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

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Busca os argumentos da URL
#     status = request.args.get('status', default="Pendentes", type=str)
#     processo_id = request.args.get('processo_id', default=None, type=str)
#     query = request.args.get('query', default=None, type=str)
#     page = request.args.get('page', default=1, type=int)

#     # Verifica se um processo foi selecionado
#     if not processo_id:
#         flash("Selecione um processo seletivo.", "warning")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Verifica se os parâmetros são válidos
#     if status not in get_solicitacao_status_list():
#         flash("Parâmetros inválidos.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Busca os dados da página
#     processo = get_processo_by_id(processo_id)
#     status_list = get_solicitacao_status_list()
#     solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, session["usuario"]["id"])
#     municipios = get_municipios_by_lotacao_usuario()
#     disciplinas = get_disciplinas_by_processo_id(processo_id)

#     # Renderiza a página
#     return render_template("sistema_do_processo_seletivo_simplificado/criar_solicitacoes/criar_solicitacoes.html", 
#                            processo=processo, 
#                            solicitacoes=solicitacoes_paginated["solicitacoes"],
#                            status=status,
#                            query=query,
#                            pages=solicitacoes_paginated["pages"],
#                            page=solicitacoes_paginated["page"],
#                            municipios=municipios,
#                            disciplinas=disciplinas,
#                            status_list=status_list)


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

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Valida a ação
#     if request.form.get("action") not in ["criar_solicitacao", "editar_solicitacao", "cancelar_solicitacao"]:
#         flash("Ação inválida.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
    
#     # Valida os parâmetros de acordo com a ação
#     if (request.form.get("action") == "criar_solicitacao" and (not request.form.get("municipio") or not request.form.get("disciplina") or not request.form.get("processo")))\
#     or (request.form.get("action") == "editar_solicitacao" and (not request.form.get("municipio") or not request.form.get("disciplina") or not request.form.get("processo") or not request.form.get("solicitacao_id")))\
#     or (request.form.get("action") == "cancelar_solicitacao" and not request.form.get("solicitacao_id")):
#         flash("Preencha todos os campos.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

#     # Cria a solicitação de acordo com a ação passada no formulário da requisição
#     if request.form.get("action") == "criar_solicitacao":
#         result = criar_solicitacao(request.args.get('processo_id'), request.form.get("municipio"), request.form.get("disciplina"), request.form.get("processo"), session["usuario"]["id"])
#     elif request.form.get("action") == "editar_solicitacao":
#         result = atualizar_solicitacao(request.form.get("solicitacao_id"), request.form.get("municipio"), request.form.get("disciplina"), request.form.get("processo"), session["usuario"]["id"])
#     elif request.form.get("action") == "cancelar_solicitacao":
#         result = cancelar_solicitacao(request.form.get("solicitacao_id"))

#     # Exibe modal com resultado e prossegue para a página de solicitações
#     flash(result["message"], result["status"])

#     # Redireciona para a página de solicitações
#     return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/concluir_convocacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def criar_solicitacoes_page_concluir_convocacao():
    """
    Rota para concluir a convocação de uma inscrição.

    - / (POST) - Rota para concluir a convocação de uma inscrição.

    Returns:
        redirect: Redireciona para a página de criar solicitações.
    """

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Valida os parâmetros
#     if not request.form.get("conclusao_solicitacao_id") or not request.form.get("conclusao_status_convocacao"):
#         flash("Preencha todos os campos.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
    
#     if request.form.get("conclusao_status_convocacao") not in get_convocacao_status_list():
#         flash("Status de convocação inválido.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

#     if request.form.get("conclusao_status_convocacao") != "Aprovado na entrevista" and not request.form.get("conclusao_documento"):
#         flash("Preencha o documento da conclusão.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
    
#     # Envia a solicitação para o serviço
#     result = concluir_convocacao(request.form.get("conclusao_solicitacao_id"), request.form.get("conclusao_status_convocacao"), request.form.get("conclusao_documento"))

#     # Exibe modal com resultado e prossegue para a página de solicitações
#     flash(result["message"], result["status"])
#     return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def consultar_inscricoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.
    - / (POST) - Rota para editar uma inscrição.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Requisição para editar uma inscrição
#     if request.method == "POST":

#         # Valida os parâmetros
#         if not request.form.get("id") or not request.form.get("municipio"):
#             flash("Preencha todos os campos.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))

#         # Atualiza o registro
#         result = atualizar_inscricao(request.form.get("id"), request.form.get("municipio"))
        
#         # Exibe modal com resultado e prossegue para a página de consulta de inscrições
#         flash(result["message"], result["status"])

#     # Busca os argumentos da URL
#     processo_id = request.args.get('processo_id', default=None, type=str)
#     query = request.args.get('query', default=None, type=str)
#     page = request.args.get('page', default=1, type=int)

#     # Verifica se um processo foi selecionado
#     if not processo_id:
#         flash("Selecione um processo seletivo.", "warning")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Busca os dados da página
#     processo = get_processo_by_id(processo_id)
#     municipios = get_municipios_by_lotacao_usuario()
#     inscricoes_paginated = get_inscricoes_by_processo_id_and_query(processo_id, query, page)

#     # Renderiza a página
#     return render_template("sistema_do_processo_seletivo_simplificado/consultar_inscricoes/consultar_inscricoes.html", 
#                            processo=processo,
#                            municipios=municipios, 
#                            inscricoes=inscricoes_paginated["inscricoes"], 
#                            pages=inscricoes_paginated["pages"], 
#                            page=inscricoes_paginated["page"], 
#                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id))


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

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

#     # Requisição para criar uma nova solicitação
#     if request.method == "POST":

#         # Valida os parâmetros de acordo com a ação
#         if not request.form.get("id") or not request.form.get("status-solicitacao"):
#             flash("Preencha todos os campos.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
        
#         solicitacao = get_solicitacao_by_id(request.form.get("id"))
#         if solicitacao.status.status != "Em análise":
#             flash("Solicitação já foi analisada.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
        
#         if request.form.get("status-solicitacao") == "Indeferido" and not request.form.get("observacao"):
#             flash("Preencha o motivo do indeferimento.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

#         # Cria a solicitação de acordo com a ação
#         result = atualizar_status_solicitacao(request.form.get("id"), request.form.get("status-solicitacao"), request.form.get("observacao"))
        
#         # Exibe modal com resultado e prossegue para a página de solicitações
#         flash(result["message"], result["status"])

#     # Busca os argumentos da URL
#     status = request.args.get('status', default="Pendentes", type=str)
#     processo_id = request.args.get('processo_id', default=None, type=str)
#     query = request.args.get('query', default=None, type=str)
#     page = request.args.get('page', default=1, type=int)

#     # Verifica se um processo foi selecionado
#     if not processo_id:
#         flash("Selecione um processo seletivo.", "warning")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Verifica se os parâmetros são válidos
#     if status not in get_solicitacao_status_list():
#         flash("Parâmetros inválidos.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Busca os dados da página
#     processo = get_processo_by_id(processo_id)
#     solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, analise=True)
#     municipios = get_municipios_by_lotacao_usuario()
#     disciplinas = get_disciplinas_by_processo_id(processo_id)
#     status_list = get_solicitacao_status_list()

#     # Renderiza a página
#     return render_template("sistema_do_processo_seletivo_simplificado/analisar_solicitacoes/analisar_solicitacoes.html", 
#                            processo=processo,
#                            solicitacoes=solicitacoes_paginated["solicitacoes"],
#                            status=status,
#                            query=query,
#                            pages=solicitacoes_paginated["pages"],
#                            page=solicitacoes_paginated["page"],
#                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id),
#                            municipios=municipios,
#                            disciplinas=disciplinas,
#                            status_list=status_list)

@sistema_do_processo_seletivo_simplificado_blueprint.route("/analisar_entrevistados", methods=['GET', "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def analisar_entrevistados_page():
    """
    Rota para a página de análise de entrevistados do processo seletivo.

    - / (GET) - Rota para a página de análise de entrevistados do processo seletivo.
    - / (POST) - Rota para lançar a a avaliação do entrevistado.

    Returns:
        render_template: Template HTML da página de análise de entrevistados do processo seletivo.
    """

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page")) 
    
#     # Requisição para dar a resposta da análise
#     if request.method == "POST":
#         pass
    
#     # Busca os argumentos da URL
#     status = request.args.get('status', default="Pendentes", type=str)
#     processo_id = request.args.get('processo_id', default=None, type=str)
#     query = request.args.get('query', default=None, type=str)
#     page = request.args.get('page', default=1, type=int)

#     # Busca os dados da página
#     processo = get_processo_by_id(processo_id)
#     status_list = get_solicitacao_status_list()
#     solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, entrevista=True)
    
#     # Renderiza a página
#     return render_template("sistema_do_processo_seletivo_simplificado/analisar_entrevistados/analisar_entrevistados.html", 
#                            processo=processo, 
#                            solicitacoes=solicitacoes_paginated["solicitacoes"],
#                            status=status,
#                            query=query,
#                            pages=solicitacoes_paginated["pages"],
#                            page=solicitacoes_paginated["page"],
#                            status_list=status_list)


#     pass

@sistema_do_processo_seletivo_simplificado_blueprint.route("/lancar_convocacoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def lancar_convocacoes_page():
    """
    Rota para a página de lançamento de convocações do processo seletivo.

    - / (GET) - Rota para a página de lançamento de convocações do processo seletivo.
    - / (POST) - Rota para lançar a convocação de uma inscrição.

    Returns:
        render_template: Template HTML da página de lançamento de convocações do processo seletivo.
    """

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page")) 

#     # Requisição para criar uma nova solicitação
#     if request.method == "POST":

#         # Valida a ação
#         if request.form.get("action") not in ["lancar_convocacao"]:
#             flash("Ação inválida.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
        
#         # Valida os parâmetros de acordo com a ação
#         if request.form.get("action") == "lancar_convocacao" and (not request.form.get("solicitacao_id") or not request.form.get("inscricao_id")):
#             flash("Preencha todos os campos.", "error")
#             return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))

#         # Cria a solicitação de acordo com a ação
#         if request.form.get("action") == "lancar_convocacao":
#             result = lancar_convocacao(request.form.get("solicitacao_id"), request.form.get("inscricao_id"))
        
#         # Exibe modal com resultado e prossegue para a página de solicitações
#         flash(result["message"], result["status"])

#     # Busca os argumentos da URL
#     status = request.args.get('status', default="Pendentes", type=str)
#     processo_id = request.args.get('processo_id', default=None, type=str)
#     query = request.args.get('query', default=None, type=str)
#     page = request.args.get('page', default=1, type=int)
#     status_list = get_solicitacao_status_list()
#     solicitacao_id = request.args.get('solicitacao_id', default=None, type=str)
#     disciplina = request.args.get('disciplina', default=None, type=str)
#     municipio = request.args.get('municipio', default=None, type=str)

#     # Verifica se um processo foi selecionado
#     if not processo_id:
#         flash("Selecione um processo seletivo.", "warning")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Verifica se os parâmetros são válidos
#     if status not in get_solicitacao_status_list():
#         flash("Parâmetros inválidos.", "error")
#         return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

#     # Busca os dados da página
#     processo = get_processo_by_id(processo_id)
#     solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, convocacao=True)
#     solicitacao_selecionada = get_solicitacao_by_id(solicitacao_id)
#     proxima_inscricao = selecionar_inscricao(processo_id, municipio, disciplina)

#     # Renderiza a página
#     return render_template("sistema_do_processo_seletivo_simplificado/lancar_convocacoes/lancar_convocacoes.html", 
#                            processo=processo,
#                            solicitacoes=solicitacoes_paginated["solicitacoes"],
#                            status=status,
#                            query=query,
#                            pages=solicitacoes_paginated["pages"],
#                            page=solicitacoes_paginated["page"],
#                            voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id),
#                            status_list=status_list,
#                            solicitacao_selecionada=solicitacao_selecionada,
#                            proxima_inscricao=proxima_inscricao)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/proxima_inscricao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def lancar_convocacoes_page_selecionar_proxima_inscricao():
    """
    Rota para buscar a próxima inscrição a ser convocada.

    - / (POST) - Rota para buscar a próxima inscrição a ser convocada.

    Returns:
        jsonify: JSON com a próxima inscrição a ser convocada.
    """

    return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page")) 

#     # Busca os argumentos da requisição
#     data = request.get_json()

#     # Verifica se os parâmetros são válidos
#     if not data["processo_seletivo_id"] or not data["municipio"] or not data["disciplina"]:
#         return jsonify({"message": "Parâmetros inválidos.", "status": "error"})

#     # Busca a próxima inscrição
#     proxima_inscricao = selecionar_inscricao(data["processo_seletivo_id"], data["municipio"], data["disciplina"])

#     # Retorna a próxima inscrição
#     return jsonify(proxima_inscricao)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/buscar_documento", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", descricao_nivel_minimo="Administrador")
def lancar_convocacoes_page_buscar_documento():
    return send_from_directory(directory=r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Enzo", path="teste.pdf")