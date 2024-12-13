# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, redirect, request, url_for, render_template
from flask_login import login_required, current_user

# Imports locais
from app.utils.acessos_utils import acesso_requerido
from app.services.sistema_de_agendamentos.sistema_de_agendamentos import get_agendamentos, cancelar_agendamento_service, concluir_agendamento_service, get_coordenacao_regional_by_usuario

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_agendamentos_blueprint = Blueprint('sistema_de_agendamentos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_agendamentos_blueprint.route("/")
@login_required
@acesso_requerido(sistema="Sistema de Agendamentos", descricao_nivel_minimo="Usuário")
def home():
    """
    Rota para a página principal do sistema de agendamentos.

    - / (GET) - Rota para a página principal do sistema de agendamentos.

    Returns:
        render_template: Template HTML da página principal do sistema de agendamentos.
    """

    # Pega os parâmetros
    status = request.args.get('status', default="Pendentes", type=str)
    query = request.args.get('query', default='', type=str)
    page = request.args.get('page', default=1, type=int)

    # Verifica se os parâmetros são válidos
    if status not in ["Pendentes", "Concluídos", "Todos"]:
        flash("Parâmetros inválidos.", "danger")
        return redirect(url_for('sistema_de_agendamentos.home'))

    # Busca a coordenação regional do usuário
    coordenacao_regional = get_coordenacao_regional_by_usuario(current_user)

    # Busca os agendamentos da coordenação regional
    query_result = get_agendamentos(coordenacao_regional.id, status, query, page)

    # Renderiza a página
    return render_template("sistema_de_agendamentos/home.html", agendamentos=query_result["agendamentos"], coordenacao_regional=coordenacao_regional.nome, status=status, query=query, page=query_result["page"], pages=query_result["pages"], total=query_result["total"])


@sistema_de_agendamentos_blueprint.route("/cancelar_agendamento/<int:id>", methods=["POST"])
@login_required
@acesso_requerido(sistema="Sistema de Agendamentos", descricao_nivel_minimo="Usuário")
def cancelar_agendamento(id: int):
    """
    Rota para cancelar um agendamento.

    - /agendamentos/<int:id> (DELETE) - Cancela um agendamento.

    Args:
        id (int): ID do agendamento.

    Returns:
        redirect: Redireciona para a página de agendamentos.
    """
    
    # Cancela o agendamento
    result = cancelar_agendamento_service(id)

    # Exibe a mensagem de sucesso ou erro
    flash(result["message"], result["status"])

    # Redireciona para a página de agendamentos
    return redirect(url_for('sistema_de_agendamentos.home'))



@sistema_de_agendamentos_blueprint.route("/concluir_agendamento/<int:id>", methods=["POST"])
@login_required
@acesso_requerido(sistema="Sistema de Agendamentos", descricao_nivel_minimo="Usuário")
def concluir_agendamento(id: int):
    """
    Rota para cancelar um agendamento.

    - /agendamentos/<int:id> (DELETE) - Cancela um agendamento.

    Args:
        id (int): ID do agendamento.

    Returns:
        redirect: Redireciona para a página de agendamentos.
    """
    
    # Cancela o agendamento
    result = concluir_agendamento_service(id)

    # Exibe a mensagem de sucesso ou erro
    flash(result["message"], result["status"])

    # Redireciona para a página de agendamentos
    return redirect(url_for('sistema_de_agendamentos.home'))