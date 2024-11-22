# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, redirect, request, url_for, render_template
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
    atualizar_solicitacao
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
        motivo = request.form.get("motivo")

        # Valida a ação
        if not action or action not in ["create", "update", "delete"]:
            flash("Ação inválida.", "danger")
            return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

        # Valida os parâmetros de acordo com a ação
        match action:
            case "create":
                if not processo_id or not municipio_id or not disciplina or not motivo:
                    flash("Preencha todos os campos.", "danger")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
            case "update":
                if not id or not municipio_id or not disciplina or not motivo:
                    flash("Preencha todos os campos.", "danger")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))
            case "delete":
                if not id:
                    flash("ID inválido.", "danger")
                    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))

        # Cria a solicitação de acordo com a ação
        match action:
            case "create":
                result = criar_solicitacao(processo_id, municipio_id, disciplina, motivo, current_user.id)
            case "update":
                result = atualizar_solicitacao(id, municipio_id, disciplina, motivo, current_user)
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
    if status not in ["Pendentes", "Concluídos", "Todos"]:
        flash("Parâmetros inválidos.", "danger")
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))

    # Busca os dados da página
    processo = get_processo_by_id(processo_id)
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
                           disciplinas=disciplinas)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/cancelar_solicitacao_request/int:id", methods=["POST"])
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Usuário")
def cancelar_solicitacao_request():
    """
    Rota para cancelar uma solicitação.

    - /solicitacoes/<int:id> (DELETE) - Cancela uma solicitação.

    Args:
        id (int): ID do agendamento.

    Returns:
        redirect: Redireciona para a página de solicitacoes.
    """

    # Busca o ID da solicitação
    id = request.form.get("id")
    
    # Cancela a solicitação
    result = cancelar_solicitacao(id)

    # Exibe a mensagem de sucesso ou erro
    flash(result["message"], result["status"])

    # Redireciona para a página de agendamentos
    return redirect(url_for("sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Administrador")
def consultar_inscricoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.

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
        return redirect(url_for("sistema_do_processo_seletivo_simplificado.home_page"))

    # Busca o processo a que o id se refere
    processo = get_processo_by_id(processo_id)

    # Busca as inscrições do processo seletivo
    query_result = get_inscricoes_by_processo_id_and_query(processo_id, query, page)

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/consultar_inscricoes/consultar_inscricoes.html", 
                           processo=processo, 
                           inscricoes=query_result["inscricoes"], 
                           pages=query_result["pages"], 
                           page=query_result["page"], 
                           voltar_href=url_for("sistema_do_processo_seletivo_simplificado.home_page", **request.args))


@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Analista")
def analisar_solicitacoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = [acesso.nivel_acesso for acesso in current_user.acessos if acesso.sistema.nome == "Sistema do Processo Seletivo Simplificado"][0].id

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/home/home.html", nivel_acesso=nivel_acesso)


@sistema_do_processo_seletivo_simplificado_blueprint.route("/consultar_inscricoes")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo Simplificado", nivel_minimo="Analista")
def lancar_convocacoes_page():
    """
    Rota para a página de consulta do processo seletivo.

    - / (GET) - Rota para a página de consulta do processo seletivo.

    Returns:
        render_template: Template HTML da página de consulta do processo seletivo.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = [acesso.nivel_acesso for acesso in current_user.acessos if acesso.sistema.nome == "Sistema do Processo Seletivo Simplificado"][0].id

    # Renderiza a página
    return render_template("sistema_do_processo_seletivo_simplificado/home/home.html", nivel_acesso=nivel_acesso)