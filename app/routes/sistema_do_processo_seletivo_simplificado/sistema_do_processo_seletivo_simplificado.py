# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.config.acessos import acesso_requerido
from app.services.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import (
    get_processos, 
    get_inscricoes_by_processo_id_and_query, 
    get_solicitacoes_by_processo_id_and_query, 
    get_processo_by_id, get_municipios_by_lotacao_usuario,
    get_disciplinas_by_processo_id,
    criar_solicitacao,
    cancelar_solicitacao,
    atualizar_solicitacao,
    atualizar_inscricao,
    atualizar_status_solicitacao,
    get_solicitacao_status_list,
    get_solicitacao_by_id,
    selecionar_inscricao,
    lancar_convocacao
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_do_processo_seletivo_simplificado_blueprint = Blueprint('sistema_do_processo_seletivo_simplificado', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_do_processo_seletivo_simplificado_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Usuário")
def selecionar_processo_page():
    """
    Rota para a página de seleção do processo seletivo.

    - / (GET) - Rota para a página de seleção do processo seletivo.

    Returns:
        render_template: Template HTML da página de seleção do processo seletivo.
    """

    # Busca os processos seletivos simplificados cadastrados no banco de dados
    processos = get_processos()

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/selecionar_processo/selecionar_processo.html", processos=processos)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/home")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema do processo seletivo simplificado.

    - / (GET) - Rota para a página inicial do sistema do processo seletivo simplificado.

    Returns:
        render_template: Template HTML da página inicial do sistema do processo seletivo simplificado.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = [acesso.nivel_acesso for acesso in current_user.acessos if acesso.sistema.nome == "Sistema do Processo Seletivo Simplificado"][0].id

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/home/home.html", nivel_acesso=nivel_acesso)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/criar_solicitacoes", methods=["GET", "POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Usuário")
def criar_solicitacoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.
    - / (POST) - Rota para criar, atualizar ou deletar uma solicitação.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Requisição para criar uma nova solicitação
    if request.method == "POST":

        # Busca os argumentos da requisição
        action = request.form.get("action")
        id = request.form.get("id")
        processo_id = request.args.get('processo_id', default=None, type=str)
        municipio_id = request.form.get("municipio")
        disciplina = request.form.get("disciplina")
        processo = request.form.get("processo")

        # Valida a ação
        if not action or action not in ["create", "update", "delete"]:
            flash("Ação inválida.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

        # Valida os parâmetros de acordo com a ação
        match action:
            case "create":
                if not processo_id or not municipio_id or not disciplina or not processo:
                    flash("Preencha todos os campos.", "error")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
            case "update":
                if not id or not municipio_id or not disciplina or not processo:
                    flash("Preencha todos os campos.", "error")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
            case "delete":
                if not id:
                    flash("ID inválido.", "error")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

        # Cria a solicitação de acordo com a ação
        match action:
            case "create":
                result = criar_solicitacao(processo_id, municipio_id, disciplina, processo, current_user.id)
            case "update":
                result = atualizar_solicitacao(id, municipio_id, disciplina, processo, current_user)
            case "delete":
                result = cancelar_solicitacao(id)
        
        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(result["message"], result["status"])

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Verifica se os parâmetros são válidos
    if status not in get_solicitacao_status_list():
        flash("Parâmetros inválidos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Busca os dados da página
    processo = get_processo_by_id(processo_id)
    status_list = get_solicitacao_status_list()
    solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, current_user)
    municipios = get_municipios_by_lotacao_usuario(current_user)
    disciplinas = get_disciplinas_by_processo_id(processo_id)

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


@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes", methods=["GET", "POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Administrador")
def consultar_inscricoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.
    - / (POST) - Rota para editar uma inscrição.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Requisição para editar uma inscrição
    if request.method == "POST":

        # Busca os argumentos da requisição
        id = request.form.get("id")
        municipio_id = request.form.get("municipio")

        # Valida os parâmetros
        if not id or not municipio_id:
            flash("Preencha todos os campos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page", **request.args))

        # Atualiza o registro
        result = atualizar_inscricao(id, municipio_id)
        
        # Exibe modal com resultado e prossegue para a página de consulta de inscrições
        flash(result["message"], result["status"])

    # Busca os argumentos da URL
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

    # Busca os dados da página
    processo = get_processo_by_id(processo_id)
    municipios = get_municipios_by_lotacao_usuario(current_user)
    inscricoes_paginated = get_inscricoes_by_processo_id_and_query(processo_id, query, page)

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/consultar_inscricoes/consultar_inscricoes.html", 
                           processo=processo,
                           municipios=municipios, 
                           inscricoes=inscricoes_paginated["inscricoes"], 
                           pages=inscricoes_paginated["pages"], 
                           page=inscricoes_paginated["page"], 
                           voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/analisar_solicitacoes", methods=["GET", "POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Analista")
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

        # Busca os argumentos da requisição
        id = request.form.get("id")
        status_solicitacao = request.form.get("status-solicitacao")
        observacao = request.form.get("observacao")

        # Valida os parâmetros de acordo com a ação
        if not id or not status_solicitacao:
            flash("Preencha todos os campos.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
        
        solicitacao = get_solicitacao_by_id(id)
        if solicitacao.status.status != "Em análise":
            flash("Solicitação já foi analisada.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))
        
        if status_solicitacao == "Indeferido" and not observacao:
            flash("Preencha o motivo do indeferimento.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page", **request.args))

        # Cria a solicitação de acordo com a ação
        result = atualizar_status_solicitacao(id, status_solicitacao, observacao)
        
        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(result["message"], result["status"])

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Verifica se os parâmetros são válidos
    if status not in get_solicitacao_status_list():
        flash("Parâmetros inválidos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Busca os dados da página
    processo = get_processo_by_id(processo_id)
    solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, analise=True)
    municipios = get_municipios_by_lotacao_usuario(current_user)
    disciplinas = get_disciplinas_by_processo_id(processo_id)
    status_list = get_solicitacao_status_list()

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


@sistema_do_processo_seletivo_simplificado_blueprint.route("/lancar_convocacoes", methods=["GET", "POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Administrador")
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

        # Busca os argumentos da requisição
        action = request.form.get("action")
        solicitacao_id = request.form.get("solicitacao_id")
        inscricao_id = request.form.get("inscricao_id")

        # Valida a ação
        if not action or action not in ["lancar_convocacao"]:
            flash("Ação inválida.", "error")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
        
        # Valida os parâmetros de acordo com a ação
        match action:
            case "lancar_convocacao":
                if not solicitacao_id or not inscricao_id:
                    flash("Preencha todos os campos.", "error")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page", **request.args))
            case _:
                pass

        # Cria a solicitação de acordo com a ação
        match action:
            case "lancar_convocacao":
                result = lancar_convocacao(solicitacao_id, inscricao_id)
            case _:
                pass
        
        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(result["message"], result["status"])

    # Busca os argumentos da URL
    status = request.args.get('status', default="Pendentes", type=str)
    processo_id = request.args.get('processo_id', default=None, type=str)
    query = request.args.get('query', default=None, type=str)
    page = request.args.get('page', default=1, type=int)
    status_list = get_solicitacao_status_list()
    solicitacao_id = request.args.get('solicitacao_id', default=None, type=str)
    disciplina = request.args.get('disciplina', default=None, type=str)
    municipio = request.args.get('municipio', default=None, type=str)

    # Verifica se um processo foi selecionado
    if not processo_id:
        flash("Selecione um processo seletivo.", "warning")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Verifica se os parâmetros são válidos
    if status not in get_solicitacao_status_list():
        flash("Parâmetros inválidos.", "error")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Busca os dados da página
    processo = get_processo_by_id(processo_id)
    solicitacoes_paginated = get_solicitacoes_by_processo_id_and_query(processo_id, status, query, page, convocacao=True)
    solicitacao_selecionada = get_solicitacao_by_id(solicitacao_id)
    proxima_inscricao = selecionar_inscricao(processo_id, municipio, disciplina)

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/lancar_convocacoes/lancar_convocacoes.html", 
                           processo=processo,
                           solicitacoes=solicitacoes_paginated["solicitacoes"],
                           status=status,
                           query=query,
                           pages=solicitacoes_paginated["pages"],
                           page=solicitacoes_paginated["page"],
                           voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", processo_id=processo_id),
                           status_list=status_list,
                           solicitacao_selecionada=solicitacao_selecionada,
                           proxima_inscricao=proxima_inscricao)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/proxima_inscricao", methods=["POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Administrador")
def lancar_convocacoes_page_selecionar_proxima_inscricao():
    """
    Rota para buscar a próxima inscrição a ser convocada.

    - / (POST) - Rota para buscar a próxima inscrição a ser convocada.

    Returns:
        jsonify: JSON com a próxima inscrição a ser convocada.
    """

    # Busca os argumentos da requisição
    data = request.get_json()

    # Verifica se os parâmetros são válidos
    if not data["processo_seletivo_id"] or not data["municipio"] or not data["disciplina"]:
        return jsonify({"message": "Parâmetros inválidos.", "status": "error"})

    # Busca a próxima inscrição
    proxima_inscricao = selecionar_inscricao(data["processo_seletivo_id"], data["municipio"], data["disciplina"])

    # Retorna a próxima inscrição
    return jsonify(proxima_inscricao)
