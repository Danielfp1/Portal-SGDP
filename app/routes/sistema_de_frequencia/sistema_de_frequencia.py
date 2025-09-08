# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from sqlalchemy.exc import DBAPIError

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
        "criado_em": solicitacao.criado_em.strftime("%d/%m/%Y"),
        "servidor": solicitacao.servidor,
        "usuario": {
            **solicitacao.usuario.to_dict(),
            **solicitacao.usuario.servidor.to_dict()
        } if solicitacao.usuario else None,
    } for solicitacao in solicitacoes]

    # Renderiza a página
    return render_template("sistema_de_frequencia/ajustes_sfr/ajustes_sfr.html", solicitacoes=solicitacoes_serialized)


@sistema_de_frequencia_blueprint.route("/get_dados_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def ajustes_sfr_page_get_dados_servidor():
    """
    Rota para consultar os dados do servidor de modo unificado entre SFR, MDL e RHNet.
    """

    # Busca os dados da requisição
    servidor_id = request.json.get("servidor_id")

    # Dados de desenvolvimento
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from datetime import datetime

    # Busca os dados
    servidor = Servidor.query.filter(Servidor.id == servidor_id).first()
    dados_servidor = servidor.dados_servidor
    vinculo = servidor.vinculos_ativos[0]
    modulacoes = vinculo.modulacoes_ativas

    # Insiste na consulta quando o sqlalchemy sacrificar essa transação durante a atualização do banco
    while True:
        try:
            ocorrencias = vinculo.ocorrencias
            break
        except DBAPIError:
            pass

    # Serializa para enviar pela rede
    dados_servidor_serializable = dados_servidor.to_dict() if dados_servidor else None
    modulacoes_serializable = [{**modulacao.to_dict(), "data_inicio": modulacao.data_inicio.strftime("%d/%m/%Y"), "unidade": modulacao.unidade.to_dict(), "funcao": modulacao.funcao.to_dict()} for modulacao in modulacoes]
    ocorrencias_serializable = [{**ocorrencia.to_dict(), "data_da_transacao": ocorrencia.data_da_transacao.strftime("%d/%m/%Y"), "data_de_inicio": ocorrencia.data_de_inicio.strftime("%d/%m/%Y"), "data_de_termino": ocorrencia.data_de_termino.strftime("%d/%m/%Y") if ocorrencia.data_de_termino else "-", "data_de_invalidacao": ocorrencia.data_de_invalidacao.strftime("%d/%m/%Y") if ocorrencia.data_de_invalidacao else "-"} for ocorrencia in ocorrencias]
    data = {"sfr": dados_servidor_serializable, 
            "vinculos": vinculo.to_dict(), 
            "modulacoes": modulacoes_serializable, 
            "ocorrencias": ocorrencias_serializable,
            "servidor": servidor.to_dict()}

    # Renderiza a página
    return data, 200