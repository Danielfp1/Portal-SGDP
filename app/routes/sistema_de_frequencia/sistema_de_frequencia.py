# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_frequencia_blueprint = Blueprint('sistema_de_frequencia', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_frequencia_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de frequência.
    """

    # Renderiza a página
    return render_template("sistema_de_frequencia/home/home.html", hide_btn_voltar=True)


@sistema_de_frequencia_blueprint.route("/ajustes_sfr")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def ajustes_sfr_page():
    """
    Rota para a página de devoluções.
    """

    # Busca os dados da página
    page = request.args.get("page", 1, int)
    query = request.args.get("query")

    # Dados de desenvolvimento
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR

    # Busca os dados
    solicitacoes = PendenciaSFR.query.filter(PendenciaSFR.status == "Pendente").order_by(PendenciaSFR.id)
    solicitacoes = solicitacoes.paginate(page=page, per_page=15)

    # Serializa para enviar pela rede
    solicitacoes_serialized = [{
        **solicitacao.to_dict(),
        "servidor": solicitacao.servidor,
        "usuario": {
            **solicitacao.usuario.to_dict(),
            **solicitacao.usuario.servidor.to_dict()
        } if solicitacao.usuario else None,
    } for solicitacao in solicitacoes]

    # Renderiza a página
    return render_template("sistema_de_frequencia/ajustes_sfr/ajustes_sfr.html", solicitacoes=solicitacoes_serialized)