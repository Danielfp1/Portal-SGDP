# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session
from sqlalchemy.exc import DBAPIError

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.config.requests import requests_session
from app.services.sistema_de_frequencia.sistema_de_frequencia import executar_alteracoes_sfr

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

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Frequência")

    # Renderiza a página
    return render_template("sistema_de_frequencia/home/home.html", hide_btn_voltar=True, nivel_acesso=nivel_acesso)


@sistema_de_frequencia_blueprint.route("/consultar_servidor")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def consultar_servidor_page():
    """
    Rota para a página de devoluções.
    """

    # Busca os dados da página
    query = request.args.get("query")

    # Renderiza a página inicialmente
    if not query:
        return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html")

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_servidor", json={"query": query})
    data = response.json()

    # Verifica se houve erro na consulta
    if data.get("status") == "error":
        flash(data["message"], "error")
        return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html", query=query)
    
    # Renderiza a página
    return render_template("sistema_de_frequencia/consultar_servidor/consultar_servidor.html", query=query, data=data.get("data"))


@sistema_de_frequencia_blueprint.route("/consultar_servidor_page_consultar_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def consultar_servidor_page_consultar_ocorrencias():
    """
    Rota para a consulta de ocorrências do servidor.
    """

    # Busca os dados da página
    vinculo_id = request.json.get("vinculo_id")

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_ocorrencias", json={"vinculo_id": vinculo_id})
    data = response.json()

    # Verifica se houve erro na consulta
    return data, response.status_code
    

@sistema_de_frequencia_blueprint.route("/ajustes_sfr")
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page():
    """
    Rota para a página de devoluções.
    """

    # Busca os dados da página
    query = request.args.get("query")
    status = request.args.get("status", "Pendente")
    page = request.args.get("page", 1, int)

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_pendencias", json={"query": query, "status": status, "page": page})
    data = response.json()
    solicitacoes = data.get("data", [])
    pages = data.get("pages", 1)

    # Renderiza a página
    return render_template("sistema_de_frequencia/ajustes_sfr/ajustes_sfr.html", solicitacoes=solicitacoes, status=status, page=page, pages=pages, query=query)


@sistema_de_frequencia_blueprint.route("/ajustes_sfr_page_consultar_servidor_pendencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page_consultar_servidor_pendencia():
    """
    Rota para consultar os dados do servidor de modo unificado entre SFR, MDL e RHNet.
    """

    # Busca os dados da requisição
    pendencia_id = request.json.get("pendencia_id")

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_servidor_pendencia", json={"pendencia_id": pendencia_id})
    data = response.json()
    data = data.get("data", [])

    # Renderiza a página
    return data, response.status_code


@sistema_de_frequencia_blueprint.route("/ajustes_sfr_page_concluir_pendencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page_concluir_pendencia():
    """
    Rota para concluir uma solicitação de ajuste no SFR.
    """

    # Busca os dados da página
    pendencia_id = request.json.get("pendencia_id")
    status = request.json.get("status", "Concluído")
    observacao = request.json.get("observacao")
    observacao_para_afin = request.json.get("observacao_para_afin")

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/concluir_pendencia", json={"pendencia_id": pendencia_id, "status": status, "observacao": observacao, "observacao_para_afin": observacao_para_afin})
    data = response.json()

    # Renderiza a página
    return {"status": data.get("status"), "message": data.get("message")}, response.status_code


@sistema_de_frequencia_blueprint.route("/ajustes_sfr_page_salvar_sugestao_ajuste", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page_salvar_sugestao_ajuste():
    """
    Rota para salvar a sugestão de ajuste.
    """

    # Busca os dados da página
    pendencia_id = request.json.get("pendencia_id")
    tipo_de_ajuste = request.json.get("tipo_de_ajuste")
    sugestao = request.json.get("sugestao")
    observacao = request.json.get("observacao")
    observacao_para_afin = request.json.get("observacao_para_afin")

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/salvar_sugestao_ajuste", json={"pendencia_id": pendencia_id, "tipo_de_ajuste": tipo_de_ajuste, "sugestao": sugestao, "observacao": observacao, "observacao_para_afin": observacao_para_afin})
    data = response.json()

    # Renderiza a página
    return {"status": data.get("status"), "message": data.get("message")}, response.status_code


@sistema_de_frequencia_blueprint.route("/ajustes_sfr_page_executar_alteracoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page_executar_alteracoes():
    """
    Rota para executar as alterações sugeridas no SFR.
    """

    if os.getenv("DEBUG") == "True":

        # Executa as alterações
        if not executar_alteracoes_sfr():
            return {"status": "error", "message": "Erro durante o login."}, 500

        # Renderiza a página
        return {"status": "success", "message": "Alterações finalizadas."}, 200

    else:

        try:

            # Executa as alterações
            if not executar_alteracoes_sfr():
                return {"status": "error", "message": "Erro durante o login."}, 500

            # Renderiza a página
            return {"status": "success", "message": "Alterações finalizadas."}, 200
        
        except Exception as e:
            return {"status": "error", "message": str(e)}, 500


@sistema_de_frequencia_blueprint.route("/ajustes_sfr_page_analise_automatica", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
def ajustes_sfr_page_analise_automatica():
    """
    Rota para executar as alterações sugeridas no SFR.
    """

    try:

        # Busca os dados
        response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/analise_automatica", json={})
        response.raise_for_status()

        # Retorna uma resposta
        return {"status": "success", "message": "Alterações finalizadas."}, 200
    
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_page():
    """
    Rota para solicitar ajustes no SFR.
    """

    # Busca os dados da página
    query = request.args.get("query")
    status = request.args.get("status", "Pendente")
    page = request.args.get("page", 1, int)

    # Busca os dados
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_pendencias", json={"query": query, "status": status, "page": page, "usuario_id": session["usuario"]["id"]})
    data = response.json()
    solicitacoes = data.get("data", [])
    pages = data.get("pages", 1)

    # Retorna uma resposta
    return render_template("sistema_de_frequencia/solicitar_ajustes_sfr/solicitar_ajustes_sfr.html", query=query, status=status, page=page, solicitacoes=solicitacoes, pages=pages)


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr_consultar_servidores", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_page_consultar_servidores():
    """
    Rota para consultar servidores para validação do CPF no modal.
    """

    # Busca os dados da página
    cpf = request.json.get("cpf")

    # Busca os servidores com o CPF informado
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_servidores_com_cpf", json={"cpf": cpf})
    data = response.json()

    # Retorna uma resposta
    return data


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr_consultar_lotacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_page_consultar_lotacoes():
    """
    Rota para consultar lotacoes para validação do CPF no modal.
    """

    # Busca os dados da página
    mdl = request.json.get("mdl")

    # Busca os lotacoes com o MDL informado
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_lotacoes_com_mdl", json={"mdl": mdl})
    data = response.json()

    # Retorna uma resposta
    return data


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr_consultar_vinculos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_page_consultar_vinculos():
    """
    Rota para consultar vinculos para validação do CPF no modal.
    """

    # Busca os dados da página
    vinculo = request.json.get("vinculo")
    cpf = request.json.get("cpf")

    # Busca os vinculos com o MDL informado
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/consultar_vinculos_com_vinculo", json={"vinculo": vinculo, "cpf": cpf})
    data = response.json()

    # Retorna uma resposta
    return data


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr_excluir_ajuste", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_excluir_ajuste():
    """
    Rota para solicitar exclusão de ajustes no SFR.
    """

    # Busca os dados da requisição
    pendencia_id = request.json.get("pendencia_id")

    # Faz a requisição para excluir a pendência
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/excluir_solicitacao", json={"pendencia_id": pendencia_id, "usuario_id": session["usuario"]["id"]})
    data = response.json()

    # Retorna uma resposta
    return data


@sistema_de_frequencia_blueprint.route("/solicitar_ajustes_sfr_solicitar_ajuste", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Usuário")
def solicitar_ajustes_sfr_page_solicitar_ajuste():
    """
    Rota para solicitar ajustes no SFR.
    """

    # Busca os dados da requisição
    cpf = request.json.get("cpf")
    tipo_de_ajuste = request.json.get("tipo_de_ajuste")
    sugestao = request.json.get("sugestao")
    pendencia_id = request.json.get("pendencia_id")

    # Busca os servidores com o CPF informado
    response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/solicitar_ajuste", json={"cpf": cpf, "tipo_de_ajuste": tipo_de_ajuste, "sugestao": sugestao, "pendencia_id": pendencia_id, "usuario_id": session["usuario"]["id"]})
    data = response.json()

    # Retorna uma resposta
    return data

# @sistema_de_frequencia_blueprint.route("/verificar_afastamentos")
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
# def verificar_afastamentos_page():
#     """
#     Rota para a página de afastamentos.
#     """

#     # Busca os dados da página
#     page = request.args.get("page", 1, int)
#     referencia_selecionada_id = int(request.args.get("filtro_referencia")) if request.args.get("filtro_referencia") else None

#     # Dados de desenvolvimento
#     import calendar
#     from datetime import date
#     from app.models.base.Vinculo import Vinculo
#     from sqlalchemy import func
#     from app.models.base.Ocorrencia import Ocorrencia
#     from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
#     from app.models.base.Referencia import Referencia
#     from app.models.sistema_de_frequencia.ExpressaoCalculoDevolucao import ExpressaoCalculoDevolucao

#     # Busca os dados
#     referencias = Referencia.query.all()
#     tipos_de_ocorrencias = TipoOcorrenciaDevolucao.query.all()
#     expressoes = ExpressaoCalculoDevolucao.query.all()
#     if referencia_selecionada_id:

#         # Busca a referencia atual
#         referencia_atual = Referencia.query.filter(Referencia.id == referencia_selecionada_id).first()
#         mes = referencia_atual.mes
#         ano = referencia_atual.ano
#         num_days = calendar.monthrange(ano, mes)[1]
#         primeiro_dia = date(ano, mes, 1)
#         ultimo_dia = date(ano, mes, num_days)

#         # Filtra ocorrências de afastamento
#         ocorrencias = Ocorrencia.query\
#             .filter(Ocorrencia.grupo_de_ocorrencia == "Afastamento", Ocorrencia.data_de_invalidacao.is_not(None))\
        
#         # Filtra as ocorrências
#         ocorrencias_dentro_do_mes_apos_fechamento_da_folha = ocorrencias\
#             .filter(Ocorrencia.data_da_transacao > referencia_atual.fechamento_real,
#                     Ocorrencia.data_de_inicio <= ultimo_dia, Ocorrencia.data_de_termino >= primeiro_dia)

#         ocorrencias_lancadas_em_referencias_passadas = ocorrencias\
#             .filter(func.format(Ocorrencia.data_da_transacao, 'yyyy-MM') == func.format(referencia_atual.fechamento_real, 'yyyy-MM'),
#                     Ocorrencia.data_de_inicio < primeiro_dia)
        
#         # Junta os filtros
#         ocorrencias = ocorrencias_dentro_do_mes_apos_fechamento_da_folha.union(ocorrencias_lancadas_em_referencias_passadas)
        
#         # Paginação do resultado
#         while True:
#             try:
#                 ocorrencias = ocorrencias.order_by(Ocorrencia.data_da_transacao).paginate(page=page, per_page=15)
#                 break
#             except DBAPIError:
#                 pass
#     else:
#         ocorrencias = []
    
#     # Serializa para enviar pela rede
#     ocorrencias_serializable = [{**ocorrencia.to_dict(),
#                                  "data_da_transacao": ocorrencia.data_da_transacao.strftime("%d/%m/%Y"),
#                                  "data_de_inicio": ocorrencia.data_de_inicio.strftime("%d/%m/%Y"),
#                                  "data_de_termino": ocorrencia.data_de_termino.strftime("%d/%m/%Y") if ocorrencia.data_de_termino else "-",                                 
#                                  "vinculo": ocorrencia.vinculo.to_dict(),
#                                  "servidor": ocorrencia.vinculo.servidor.to_dict()} for ocorrencia in ocorrencias]
#     tipos_de_ocorrencias_serializable = [tipo.to_dict() for tipo in tipos_de_ocorrencias]
#     referencias_serializable = [referencia.to_dict() for referencia in referencias]
#     expressoes_serializable = {expressao.devolucao: expressao.expressao for expressao in expressoes}

#     # Renderiza a página
#     return render_template("sistema_de_frequencia/verificar_afastamentos/verificar_afastamentos.html",
#                             page=page,
#                             pages=ocorrencias.pages if referencia_selecionada_id else 1,
#                            ocorrencias=ocorrencias_serializable, 
#                            tipos_de_ocorrencias=tipos_de_ocorrencias_serializable, 
#                            referencia_selecionada_id=referencia_selecionada_id, 
#                            referencias=referencias_serializable, 
#                            expressoes=expressoes_serializable)


# @sistema_de_frequencia_blueprint.route("/alterar_configuracoes", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
# def verificar_afastamentos_page_alterar_configuracoes():
#     """
#     Rota para a página de configurações.
#     """

#     # Busca os dados da página
#     referencia_id = request.form.get("referencia")
#     fechamento_folha = request.form.get("fechamento_folha")
#     fechamento_frequencia = request.form.get("fechamento_frequencia")
#     expressao_ali = request.form.get("expressao_ali")
#     expressao_gdpi = request.form.get("expressao_gdpi")
#     expressao_geerc = request.form.get("expressao_geerc")
#     expressao_gratcp = request.form.get("expressao_gratcp")
#     expressao_loc_gestor = request.form.get("expressao_loc_gestor")

#     # Organiza os dados da tabela
#     checkbox = {}
#     for key, value in request.form.items():
#         if key.startswith('checkbox-'):
#             parts = key.split('-', 2)
#             if len(parts) == 3:
#                 checkbox_id = parts[1]
#                 checkbox_type = parts[2].replace('devolucao_', '')
                
#                 # Inicializa a chave
#                 if checkbox_id not in checkbox:
#                     checkbox[checkbox_id] = {}
                
#                 # Armazena o valor
#                 checkbox[checkbox_id][checkbox_type] = value


#     # Dados de desenvolvimento
#     from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
#     from app.models.sistema_de_frequencia.ExpressaoCalculoDevolucao import ExpressaoCalculoDevolucao
#     from app.models.base.Referencia import Referencia
#     from app.config.db import db

#     # Atualiza o fechamento
#     if referencia_id:
#         referencia = Referencia.query.filter(Referencia.id == referencia_id).first()
#         referencia.fechamento_real = fechamento_folha
#         referencia.fechamento_frequencia = fechamento_frequencia

#     # Atualiza as expressões
#     expressoes = ExpressaoCalculoDevolucao.query.all()
#     expressoes_serializable = {expressao.devolucao: expressao for expressao in expressoes}
#     for devolucao, expressao in [("Alimentação", expressao_ali), ("GDPI", expressao_gdpi), ("GEERC", expressao_geerc), ("GRATCP", expressao_gratcp), ("Locomoção Gestor", expressao_loc_gestor)]:
#         expressoes_serializable[devolucao].expressao = expressao

#     # Atualiza as devoluções para cada tipo de ocorrência
#     tipos_de_ocorrencias = TipoOcorrenciaDevolucao.query.all()
#     for tipo in tipos_de_ocorrencias:
#         tipo.devolucao_alimentacao = False
#         tipo.devolucao_gdpi = False
#         tipo.devolucao_geerc = False
#         tipo.devolucao_gratcp = False
#         tipo.devolucao_locomocao_gestor = False
#         if str(tipo.id) in checkbox:
#             tipo.devolucao_alimentacao = True if checkbox[str(tipo.id)].get("alimentacao") == "1" else False
#             tipo.devolucao_gdpi = True if checkbox[str(tipo.id)].get("gdpi") == "1" else False
#             tipo.devolucao_geerc = True if checkbox[str(tipo.id)].get("geerc") == "1" else False
#             tipo.devolucao_gratcp = True if checkbox[str(tipo.id)].get("gratcp") == "1" else False
#             tipo.devolucao_locomocao_gestor = True if checkbox[str(tipo.id)].get("locomocao_gestor") == "1" else False

#     # Salva as alterações
#     db.session.commit()

#     # Renderiza a página
#     flash("Configurações atualizadas com sucesso!", "success")
#     return redirect(url_for("sistema_de_frequencia.verificar_afastamentos_page"))


# @sistema_de_frequencia_blueprint.route("/get_fechamentos/<int:referencia_id>", methods=["GET"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Frequência", descricao_nivel_minimo="Analista")
# def verificar_afastamentos_page_get_fechamentos(referencia_id):
#     """
#     Rota para obter as datas de fechamento de uma referência.
#     """

#     # Dados de desenvolvimento
#     from app.models.base.Vinculo import Vinculo
#     from app.models.base.Ocorrencia import Ocorrencia
#     from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
#     from app.models.base.Referencia import Referencia

#     # Busca os dados
#     referencia = Referencia.query.filter(Referencia.id == referencia_id).first()
    
#     # Serializa para enviar pela rede
#     referencias_serializable = {"fechamento_folha": referencia.fechamento_real.strftime("%Y-%m-%d") if referencia.fechamento_real else None, "fechamento_frequencia": referencia.fechamento_frequencia.strftime("%Y-%m-%d") if referencia.fechamento_frequencia else None} if referencia else None

#     # Retorna os dados
#     return referencias_serializable, 200