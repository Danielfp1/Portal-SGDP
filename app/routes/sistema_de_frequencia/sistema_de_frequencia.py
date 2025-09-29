# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template
from sqlalchemy.exc import DBAPIError

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.mdl_utils import sugerir_dados_para_insercao_no_sfr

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


@sistema_de_frequencia_blueprint.route("/consultar_servidor")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def consultar_servidor_page():
    """
    Rota para a página de devoluções.
    """

    # Busca os dados da página
    query = request.args.get("query")

    # Renderiza a página inicialmente
    if not query:
        return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html")

    # Dados de desenvolvimento
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
    from datetime import datetime
    from app.models.base.Vinculo import Vinculo
    from sqlalchemy import or_

    # Busca os dados
    servidor = Servidor.query\
        .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        .filter(or_(Servidor.cpf.ilike(f"%{query}%"), 
                    Servidor.nome.ilike(f"%{query}%"), 
                    Vinculo.vinculo.ilike(f"%{query}%"))).first()
    
    # Verifica se o servidor foi encontrado
    if not servidor:
        flash("Servidor não encontrado.", "warning")
        return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html", query=query, data=None)

    # Busca os dados relacionados
    vinculo = servidor.vinculos_ativos[0] if servidor.vinculos_ativos else servidor.vinculos[-1]
    dados_servidor = servidor.dados_servidor if servidor.dados_servidor else None
    vinculos_servidor = servidor.vinculos
    modulacoes = []
    for v in servidor.vinculos_ativos:
        modulacoes.extend(v.modulacoes_ativas)
    while True: # Insiste na consulta quando o sqlalchemy sacrificar essa transação durante a atualização do banco
        try:
            ocorrencias = vinculo.ocorrencias if vinculo else []
            break
        except DBAPIError:
            pass

    # Serializa para enviar pela rede
    dados_servidor_serializable = dados_servidor.to_dict() if dados_servidor else None
    modulacoes_serializable = [{**modulacao.to_dict(), "data_inicio": modulacao.data_inicio.strftime("%d/%m/%Y"), "unidade": modulacao.unidade.to_dict(), "funcao": modulacao.funcao.to_dict(), "vinculo": modulacao.vinculo.vinculo} for modulacao in modulacoes]
    ocorrencias_serializable = [{**ocorrencia.to_dict(), "data_da_transacao": ocorrencia.data_da_transacao.strftime("%d/%m/%Y"), "data_de_inicio": ocorrencia.data_de_inicio.strftime("%d/%m/%Y"), "data_de_termino": ocorrencia.data_de_termino.strftime("%d/%m/%Y") if ocorrencia.data_de_termino else "-", "data_de_invalidacao": ocorrencia.data_de_invalidacao.strftime("%d/%m/%Y") if ocorrencia.data_de_invalidacao else "-"} for ocorrencia in ocorrencias]
    vinculos_servidor_serializable = [{**vinculo.to_dict(), "cargo": vinculo.cargo.to_dict()} for vinculo in vinculos_servidor]
    vinculo_serializable = vinculo.to_dict() if vinculo else None
    data = {
        "sfr": dados_servidor_serializable, 
        "vinculo": vinculo_serializable,
        "vinculos": vinculos_servidor_serializable,
        "modulacoes": modulacoes_serializable, 
        "ocorrencias": ocorrencias_serializable,
        "servidor": servidor.to_dict()
    } if servidor else None

    # Renderiza a página
    return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html", query=query, data=data)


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
    return render_template("sistema_de_frequencia/ajustes_sfr/ajustes_sfr.html", solicitacoes=solicitacoes_serialized, page=page, pages=solicitacoes.pages, query=query)


@sistema_de_frequencia_blueprint.route("/get_dados_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def ajustes_sfr_page_get_dados_servidor():
    """
    Rota para consultar os dados do servidor de modo unificado entre SFR, MDL e RHNet.
    """

    # Busca os dados da requisição
    servidor_id = request.json.get("servidor_id")
    vinculo_id = request.json.get("vinculo_id")
    pendencia_id = request.json.get("pendencia_id")

    # Dados de desenvolvimento
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
    from datetime import datetime
    from app.models.base.Vinculo import Vinculo

    # Busca os dados
    solicitacao = PendenciaSFR.query.filter(PendenciaSFR.id == pendencia_id).first() if pendencia_id else None
    if servidor_id:
        servidor = Servidor.query.filter(Servidor.id == servidor_id).first()
        vinculo = servidor.vinculos_ativos[0] if servidor.vinculos_ativos else servidor.vinculos[-1]
    else:
        vinculo = Vinculo.query.filter(Vinculo.id == vinculo_id).first()
        servidor = vinculo.servidor

    sugestao = sugerir_dados_para_insercao_no_sfr(solicitacao.dados["modulacoes"])
    dados_servidor = servidor.dados_servidor
    vinculos_servidor = servidor.vinculos

    modulacoes = []
    for v in servidor.vinculos_ativos:
        modulacoes.extend(v.modulacoes_ativas)

    while True: # Insiste na consulta quando o sqlalchemy sacrificar essa transação durante a atualização do banco
        try:
            ocorrencias = vinculo.ocorrencias if vinculo else []
            break
        except DBAPIError:
            pass

    # Serializa para enviar pela rede
    solicitacao_serialized = {**solicitacao.to_dict()} if solicitacao else None
    dados_servidor_serializable = dados_servidor.to_dict() if dados_servidor else None
    modulacoes_serializable = [{**modulacao.to_dict(), "data_inicio": modulacao.data_inicio.strftime("%d/%m/%Y"), "unidade": modulacao.unidade.to_dict(), "funcao": modulacao.funcao.to_dict(), "vinculo": modulacao.vinculo.vinculo} for modulacao in modulacoes]
    ocorrencias_serializable = [{**ocorrencia.to_dict(), "data_da_transacao": ocorrencia.data_da_transacao.strftime("%d/%m/%Y"), "data_de_inicio": ocorrencia.data_de_inicio.strftime("%d/%m/%Y"), "data_de_termino": ocorrencia.data_de_termino.strftime("%d/%m/%Y") if ocorrencia.data_de_termino else "-", "data_de_invalidacao": ocorrencia.data_de_invalidacao.strftime("%d/%m/%Y") if ocorrencia.data_de_invalidacao else "-"} for ocorrencia in ocorrencias]
    vinculos_servidor_serializable = [{**vinculo.to_dict(), "cargo": vinculo.cargo.to_dict()} for vinculo in vinculos_servidor]
    vinculo_serializable = vinculo.to_dict() if vinculo else None
    data = {
        "sfr": dados_servidor_serializable, 
        "vinculo": vinculo_serializable,
        "vinculos": vinculos_servidor_serializable,
        "modulacoes": modulacoes_serializable, 
        "ocorrencias": ocorrencias_serializable,
        "servidor": servidor.to_dict(),
        "solicitacao": solicitacao_serialized,
        "sugestao": sugestao
    }

    # Renderiza a página
    return data, 200


@sistema_de_frequencia_blueprint.route("/concluir_solicitacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def ajustes_sfr_page_concluir_solicitacao():
    """
    Rota para concluir uma solicitação de ajuste no SFR.
    """

    # Busca os dados da página
    solicitacao_id = request.json.get("solicitacao_id")

    # Dados de desenvolvimento
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR

    # Busca os dados
    solicitacao = PendenciaSFR.query.filter(PendenciaSFR.id == solicitacao_id).first()

    # Atualiza a solicitação
    solicitacao.status = "Concluído"
    solicitacao.save()

    # Renderiza a página
    return {"status": "success", "message": "Solicitação concluída com sucesso!"}, 200


@sistema_de_frequencia_blueprint.route("/verificar_afastamentos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def verificar_afastamentos_page():
    """
    Rota para a página de afastamentos.
    """

    # Busca os dados da página
    page = request.args.get("page", 1, int)
    referencia_selecionada_id = int(request.args.get("filtro_referencia")) if request.args.get("filtro_referencia") else None

    # Dados de desenvolvimento
    import calendar
    from datetime import date
    from app.models.base.Vinculo import Vinculo
    from sqlalchemy import func
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_frequencia.ExpressaoCalculoDevolucao import ExpressaoCalculoDevolucao

    # Busca os dados
    referencias = Referencia.query.all()
    tipos_de_ocorrencias = TipoOcorrenciaDevolucao.query.all()
    expressoes = ExpressaoCalculoDevolucao.query.all()
    if referencia_selecionada_id:

        # Busca a referencia atual
        referencia_atual = Referencia.query.filter(Referencia.id == referencia_selecionada_id).first()
        mes = referencia_atual.mes
        ano = referencia_atual.ano
        num_days = calendar.monthrange(ano, mes)[1]
        primeiro_dia = date(ano, mes, 1)
        ultimo_dia = date(ano, mes, num_days)

        # Filtra ocorrências de afastamento
        ocorrencias = Ocorrencia.query\
            .filter(Ocorrencia.grupo_de_ocorrencia == "Afastamento", Ocorrencia.data_de_invalidacao.is_not(None))\
        
        # Filtra as ocorrências
        ocorrencias_dentro_do_mes_apos_fechamento_da_folha = ocorrencias\
            .filter(Ocorrencia.data_da_transacao > referencia_atual.fechamento_real,
                    Ocorrencia.data_de_inicio <= ultimo_dia, Ocorrencia.data_de_termino >= primeiro_dia)

        ocorrencias_lancadas_em_referencias_passadas = ocorrencias\
            .filter(func.format(Ocorrencia.data_da_transacao, 'yyyy-MM') == func.format(referencia_atual.fechamento_real, 'yyyy-MM'),
                    Ocorrencia.data_de_inicio < primeiro_dia)
        
        # Junta os filtros
        ocorrencias = ocorrencias_dentro_do_mes_apos_fechamento_da_folha.union(ocorrencias_lancadas_em_referencias_passadas)
        
        # Paginação do resultado
        while True:
            try:
                ocorrencias = ocorrencias.order_by(Ocorrencia.data_da_transacao).paginate(page=page, per_page=15)
                break
            except DBAPIError:
                pass
    else:
        ocorrencias = []
    
    # Serializa para enviar pela rede
    ocorrencias_serializable = [{**ocorrencia.to_dict(),
                                 "data_da_transacao": ocorrencia.data_da_transacao.strftime("%d/%m/%Y"),
                                 "data_de_inicio": ocorrencia.data_de_inicio.strftime("%d/%m/%Y"),
                                 "data_de_termino": ocorrencia.data_de_termino.strftime("%d/%m/%Y") if ocorrencia.data_de_termino else "-",                                 
                                 "vinculo": ocorrencia.vinculo.to_dict(),
                                 "servidor": ocorrencia.vinculo.servidor.to_dict()} for ocorrencia in ocorrencias]
    tipos_de_ocorrencias_serializable = [tipo.to_dict() for tipo in tipos_de_ocorrencias]
    referencias_serializable = [referencia.to_dict() for referencia in referencias]
    expressoes_serializable = {expressao.devolucao: expressao.expressao for expressao in expressoes}

    # Renderiza a página
    return render_template("sistema_de_frequencia/verificar_afastamentos/verificar_afastamentos.html",
                            page=page,
                            pages=ocorrencias.pages if referencia_selecionada_id else 1,
                           ocorrencias=ocorrencias_serializable, 
                           tipos_de_ocorrencias=tipos_de_ocorrencias_serializable, 
                           referencia_selecionada_id=referencia_selecionada_id, 
                           referencias=referencias_serializable, 
                           expressoes=expressoes_serializable)


@sistema_de_frequencia_blueprint.route("/alterar_configuracoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def verificar_afastamentos_page_alterar_configuracoes():
    """
    Rota para a página de configurações.
    """

    # Busca os dados da página
    referencia_id = request.form.get("referencia")
    fechamento_folha = request.form.get("fechamento_folha")
    fechamento_frequencia = request.form.get("fechamento_frequencia")
    expressao_ali = request.form.get("expressao_ali")
    expressao_gdpi = request.form.get("expressao_gdpi")
    expressao_geerc = request.form.get("expressao_geerc")
    expressao_gratcp = request.form.get("expressao_gratcp")
    expressao_loc_gestor = request.form.get("expressao_loc_gestor")

    # Organiza os dados da tabela
    checkbox = {}
    for key, value in request.form.items():
        if key.startswith('checkbox-'):
            parts = key.split('-', 2)
            if len(parts) == 3:
                checkbox_id = parts[1]
                checkbox_type = parts[2].replace('devolucao_', '')
                
                # Inicializa a chave
                if checkbox_id not in checkbox:
                    checkbox[checkbox_id] = {}
                
                # Armazena o valor
                checkbox[checkbox_id][checkbox_type] = value


    # Dados de desenvolvimento
    from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
    from app.models.sistema_de_frequencia.ExpressaoCalculoDevolucao import ExpressaoCalculoDevolucao
    from app.models.base.Referencia import Referencia
    from app.config.db import db

    # Atualiza o fechamento
    if referencia_id:
        referencia = Referencia.query.filter(Referencia.id == referencia_id).first()
        referencia.fechamento_real = fechamento_folha
        referencia.fechamento_frequencia = fechamento_frequencia

    # Atualiza as expressões
    expressoes = ExpressaoCalculoDevolucao.query.all()
    expressoes_serializable = {expressao.devolucao: expressao for expressao in expressoes}
    for devolucao, expressao in [("Alimentação", expressao_ali), ("GDPI", expressao_gdpi), ("GEERC", expressao_geerc), ("GRATCP", expressao_gratcp), ("Locomoção Gestor", expressao_loc_gestor)]:
        expressoes_serializable[devolucao].expressao = expressao

    # Atualiza as devoluções para cada tipo de ocorrência
    tipos_de_ocorrencias = TipoOcorrenciaDevolucao.query.all()
    for tipo in tipos_de_ocorrencias:
        tipo.devolucao_alimentacao = False
        tipo.devolucao_gdpi = False
        tipo.devolucao_geerc = False
        tipo.devolucao_gratcp = False
        tipo.devolucao_locomocao_gestor = False
        if str(tipo.id) in checkbox:
            tipo.devolucao_alimentacao = True if checkbox[str(tipo.id)].get("alimentacao") == "1" else False
            tipo.devolucao_gdpi = True if checkbox[str(tipo.id)].get("gdpi") == "1" else False
            tipo.devolucao_geerc = True if checkbox[str(tipo.id)].get("geerc") == "1" else False
            tipo.devolucao_gratcp = True if checkbox[str(tipo.id)].get("gratcp") == "1" else False
            tipo.devolucao_locomocao_gestor = True if checkbox[str(tipo.id)].get("locomocao_gestor") == "1" else False

    # Salva as alterações
    db.session.commit()

    # Renderiza a página
    flash("Configurações atualizadas com sucesso!", "success")
    return redirect(url_for("sistema_de_frequencia.verificar_afastamentos_page"))


@sistema_de_frequencia_blueprint.route("/get_fechamentos/<int:referencia_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def verificar_afastamentos_page_get_fechamentos(referencia_id):
    """
    Rota para obter as datas de fechamento de uma referência.
    """

    # Dados de desenvolvimento
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
    from app.models.base.Referencia import Referencia

    # Busca os dados
    referencia = Referencia.query.filter(Referencia.id == referencia_id).first()
    
    # Serializa para enviar pela rede
    referencias_serializable = {"fechamento_folha": referencia.fechamento_real.strftime("%Y-%m-%d") if referencia.fechamento_real else None, "fechamento_frequencia": referencia.fechamento_frequencia.strftime("%Y-%m-%d") if referencia.fechamento_frequencia else None} if referencia else None

    # Retorna os dados
    return referencias_serializable, 200