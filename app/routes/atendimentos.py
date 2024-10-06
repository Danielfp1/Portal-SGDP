from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.utils.formatacoes import formatar_em_timestamp
from app.services.atendimentos import create_atendimento, get_atendimentos_by_servidor, get_vagas_por_coordenacao_regional, checa_se_ha_vagas_disponiveis, valida_coordenacao_regional, cancelar_atendimento_service

atendimentos_page = Blueprint('atendimentos_page', __name__)

@atendimentos_page.route("/atendimentos")
@login_required
def atendimentos():
    """
    Rota para a página de atendimentos.

    - /atendimentos (GET) - Renderiza a página de atendimentos.

    Returns:

        render_template: Template HTML de atendimentos.
        redirect: Redireciona para a página de login.
    """
    
    # Recupera os atendimentos do servidor logado via o serviço
    atendimentos = get_atendimentos_by_servidor(current_user.id)
    
    # Renderiza a página de atendimentos, listando todos os atendimentos do servidor
    return render_template("atendimentos/atendimentos.html", atendimentos=atendimentos)


@atendimentos_page.route("/novo_atendimento", methods=["POST"])
@login_required
def novo_atendimento():
    """
    Rota para criar um novo atendimento.

    - /novo_atendimento (POST) - Cria um novo atendimento.

    Returns:
        redirect: Redireciona para a página de atendimentos.
    """
    
    # Pega os dados do formulário
    coordenacao_regional_id = request.form.get("coordenacao_regional")
    data = request.form.get("data")
    hora = request.form.get("hora")
    descricao = request.form.get("descricao")

    # Verificar se os campos foram preenchidos
    if not coordenacao_regional_id or not data or not hora or not descricao:
        flash("Preencha todos os campos.", "error")
        return redirect(url_for('atendimentos_page.atendimentos'))
    
    # Valida a data e hora
    data_atendimento = formatar_em_timestamp(data, hora)
    if not data_atendimento:
        flash("Data ou hora em formato inválido.", "error")
        return redirect(url_for('atendimentos_page.atendimentos'))
    
    # Valida a coordenação regional
    if not valida_coordenacao_regional(coordenacao_regional_id):
        flash("Coordenação regional inválida.", "error")
        return redirect(url_for('atendimentos_page.atendimentos'))
    
    # Valida se há vagas disponíveis
    if not checa_se_ha_vagas_disponiveis(coordenacao_regional_id, data, hora):
        flash("Não há mais vagas disponíveis para a data e hora selecionadas.", "error")
        return redirect(url_for('atendimentos_page.atendimentos'))

    # Cria um novo atendimento
    if create_atendimento(current_user.id, coordenacao_regional_id, data_atendimento, descricao):
        flash("Atendimento agendado.", "success")
    else:
        flash("Erro ao agendar atendimento.", "error")

    return redirect(url_for('atendimentos_page.atendimentos'))


@atendimentos_page.route("/cancelar_atendimento/<int:id>", methods=["POST"])
@login_required
def cancelar_atendimento(id: int):
    """
    Rota para cancelar um atendimento.

    - /atendimentos/<int:id> (DELETE) - Cancela um atendimento.

    Args:
        id (int): ID do atendimento.

    Returns:
        redirect: Redireciona para a página de atendimentos.
    """
    
    # Cancela o atendimento
    result = cancelar_atendimento_service(id)

    # Exibe a mensagem de sucesso ou erro
    flash(result["message"], result["status"])

    # Redireciona para a página de atendimentos
    return redirect(url_for('atendimentos_page.atendimentos'))


@atendimentos_page.route("/vagas_por_coordenacao_regional", methods=["GET"])
@login_required
def vagas_por_coordenacao_regional():
    """
    Rota para buscar todas as coordenações regionais.

    - /vagas_por_coordenacao_regional (GET) - Retorna as vagas disponíveis por coordenação regional.

    Returns:
        jsonify: JSON com as vagas disponíveis por coordenação
    """

    # Recupera as vagas disponíveis por coordenação regional
    vagas_por_coordenacao = get_vagas_por_coordenacao_regional()

    # Retorna as coordenações regionais em formato JSON
    return jsonify(vagas_por_coordenacao)