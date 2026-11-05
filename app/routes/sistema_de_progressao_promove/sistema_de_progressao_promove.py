# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import base64
import logging
from datetime import date, datetime
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for, send_file, session, current_app

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.sei_API_utils import requisicao_consultar_documento
from ...forms.sistema_de_progressao_promove.calcular_progressao_page import Calcular_progressao_form
from ...templates.sistema_de_progressao_promove.calcular_progressao_page._tooltips import *
from ...forms.sistema_de_progressao_promove.controle_progressao_page import (
    Buscar_servidor,
    Docs_aperfeicoamento_servidor,
    Docs_titulacao_geral,
    Docs_assuncoes_unicas,
    Docs_assuncoes_mensais_agente_gestor,
    Docs_assuncoes_mensais_fcs_grats_conselho_prioritaria,
    Docs_dados_servidor_chefia
)
from ...forms.sistema_de_progressao_promove.portarias_page import Portaria_progressao, Anexar_portaria
from ...forms.sistema_de_progressao_promove.insercao_manual_page import (
    Quantia_acelerador,
    Atuacoes_unicas,
    Mensais_geral,
    Lista_aperfeicoamentos,
    Lista_titulacoes,
    Contratos_convenios,
    Servidor,
    Chefia,
    Efetivo_exercicio
)
from ...services.sistema_de_progressao_promove.calcular_progressao.calcular_progressao_page import (
    calcular_progressao_service,
    detalhar_servidor_service,
    gerar_requisicao_progressao_service,
    buscar_afastamentos_servidor_service
    # gerar_relatorio_calculo_pdf_service,
)
from ...services.sistema_de_progressao_promove.controle_progressao.controle_progressao_service import (
    buscar_dados_pessoais_service,
    buscar_lista_solicitados_service,
    buscar_progressoes_solicitadas,
    editar_aperfeicoamentos_service,
    editar_atuacoes_mensais_geral_service,
    editar_titulos_service,
    buscar_dados_aceleradores_service,
    encaminhar_para_chefia_service,
    incluir_documentos_service,
    editar_atuacoes_mensais_contratos_convenios_service,
    salvar_dados_pessoais_service,
    editar_atuacoes_unicas_service,
    validar_comissao_service,
    buscar_membros_comissao_service,
    buscar_blocos_assinatura_comissao_service,
    salvar_membros_comissao_service,
    confirmar_assinaturas_comissao_service,
    buscar_dados_chefia_service,
    excluir_progressao_service,
    calcular_pontuacao_validados_service,
    buscar_dados_recalculo_service,
    gerar_portaria_progressao_service,
    gerar_relatorio_progressao_pdf_service,
    concluir_progressoes_solicitadas_service,
    update_progressao_status_service,
    indeferir_solicitacao_service
)
from ...services.sistema_de_progressao_promove.inserir_progressao_manual.inserir_progressao_manual_service import salvar_progressao_realizada_manual
from ...services.sistema_de_progressao_promove.importar_progressao.importar_progressao_service import (
    LISTAS_FORMULARIOS,
    ROTULOS_LISTAS,
    STATUS_IMPORTACAO,
    STATUS_PADRAO,
    agrupar_documentos_service,
    buscar_importacao_service,
    extrair_importacao_service,
    ler_documentos_sei_service,
    salvar_importacao_service
)

from app.models.sistema_de_progressao_promove.Progressao import Progressao
from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
from app.models.sistema_de_progressao_promove.Acelerador import Acelerador


################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_promove_blueprint= Blueprint('sistema_de_progressao_promove', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def home_page():
    """
    #
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = session.get("nivel_acesso_atual").get("id")

    # Renderiza a página
    return render_template("sistema_de_progressao_promove/home.html",
                            nivel_acesso=nivel_acesso,
                            hide_btn_voltar=True,
                        )


################################################################################################################
################################## CÁLCULO DE PROGRESSÕES PROMOVE ##############################################
################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/calcular_progressao_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def calcular_progressao_page():
    """
    #
    """
    form_calcular_progressao = Calcular_progressao_form()

    # Renderiza a página
    return render_template("sistema_de_progressao_promove/calcular_progressao_page/calcular_progressao_page.html",
                            hide_btn_voltar=True,
                            form_calcular_progressao=form_calcular_progressao,
                            tooltip_efetivo_exercicio=TOOLTIP_EFETIVO_EXERCICIO,
                            tooltip_desempenho=TOOLTIP_DESEMPENHO,
                            tooltip_aperfeicoamento=TOOLTIP_APERFEICOAMENTO,
                            tooltip_titulacao_academica=TOOLTIP_TITULACAO_ACADEMICA,
                            tooltip_formacoes_encontradas=TOOLTIP_FORMACOES_ENCONTRADAS,
                            tooltip_fcs_grats=TOOLTIP_FCS_GRATS,
                            tooltip_cargo_comissao=TOOLTIP_CARGO_COMISSAO,
                            tooltip_funcao_designada=TOOLTIP_FUNCAO_DESIGNADA,
                            tooltip_atuacao_agente_contratacao=TOOLTIP_ATUACAO_AGENTE_CONTRATACAO,
                            tooltip_atuacao_gestor_fiscal=TOOLTIP_ATUACAO_GESTOR_FISCAL,
                            tooltip_conselho_comite_camara_comissao_grupo=TOOLTIP_CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO,
                            tooltip_prioritaria=TOOLTIP_PRIORITARIA,
                            tooltip_issn=TOOLTIP_ISSN,
                            tooltip_isbn=TOOLTIP_ISBN,
                            tooltip_eventos_cientificos=TOOLTIP_EVENTOS_CIENTIFICOS,
                            tooltip_patente_cultivar=TOOLTIP_PATENTE_CULTIVAR,
                            tooltip_pos_doutoral_no_orgao=TOOLTIP_POS_DOUTORAL_NO_ORGAO
                        )


@sistema_de_progressao_promove_blueprint.route("/calcular_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def calcular_progressao():
    _request = request.get_json()
    dados_form = _request["dados_form"]

    if not dados_form:
        return {"status": "error", "message": "Dados do formulário não enviados.", "data": "error"}, 400

    response = calcular_progressao_service(dados_form)
    if response["status"] == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/buscar_detalhes_servidor", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def buscar_detalhes_servidor():
    servidor_cpf = request.args.get("servidor_cpf")
    dt_inicio_pontos = request.args.get("dt_inicio_pontos")
    dt_enquadramento = request.args.get("dt_enquadramento")

    if not servidor_cpf:
        return {"status": "error", "message": "Dados do formulário não enviados.", "data": "error"}, 400

    response = detalhar_servidor_service(servidor_cpf=servidor_cpf, dt_inicio_pontos=dt_inicio_pontos, dt_enquadramento=dt_enquadramento)
    if response["status"] == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/gerar_requisicao_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def gerar_requisicao_progressao():
    json = request.get_json()
    dados_form = json.get("dados_form")

    response = gerar_requisicao_progressao_service(dados_form)
    if response["status"] == "success":
        return response, 200
    return response, 500


################################################################################################################
################################## CONTROLE DE PROGRESSÕES PROMOVE #############################################
################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/controle_progressao_page", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def controle_progressao_page():
    try:
        # Busca os dados vindo da requisição
        query = request.args.get("query", default="")
        status = request.args.get("status", default="TODOS")
        page = request.args.get("page", default=1)

        status_list = ["TODOS", "AGUARDANDO DOCUMENTAÇÃO", "AGUARDANDO ASSINATURA - SERIVDOR", "AGUARDANDO ANÁLISE - CHEFIA", "AGUARDANDO ASSINATURA - CHEFIA", "AGUARDANDO ANÁLISE - CSEF", "CONCLUIDO"]

        # Chama o serviço que busca as solicitações
        data = buscar_progressoes_solicitadas(query, status, page)

        if data['status'] == "error":
            flash(data['message'], data['status'])
            return redirect(url_for("sistema_de_progressao_promove.home_page"))

        return render_template("sistema_de_progressao_promove/controle_progressao_page/controle_progressao_page.html",
            hide_btn_voltar=True,
            progressoes_solicitadas=data["solicitacoes"],
            total_solicitacoes=data['total_solicitacoes'],
            pages=data["paginas_total"],
            page=int(page),
            status_list=status_list,
            status=status,
            query=query
        )
    
    except Exception as e:
        
        logging.error(f"Erro: {e}")
        flash(f"Não foi possível carregar as solicitações - Error: {str(e)}", "error")
        return redirect(url_for("sistema_de_progressao_promove.home_page"))
    

@sistema_de_progressao_promove_blueprint.route("/editar_aperfeicoamentos", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def editar_aperfeicoamentos():
    try:
        if request.method == "POST":

            id_progressao = request.form.get("progressao_id")
            ids_aceleradores = request.form.getlist("id[]")
            tipos = request.form.getlist("tipo[]")
            modalidades = request.form.getlist("modalidade[]")
            carga_horarias = request.form.getlist("carga_horaria[]")
            instituicoes = request.form.getlist("instituicao[]")
            acoes_educacionais = request.form.getlist("acao_educacional[]")
            datas_conclusao = request.form.getlist("data_conclusao[]")
            anexos = request.files.getlist("anexo[]")
            nome = request.form.get("editNome")
            status = request.form.get("status_aperfeicoamentos")
            query = request.form.get("query_aperfeicoamentos")
            page = request.form.get("page_aperfeicoamentos")
            
            response = editar_aperfeicoamentos_service(id_progressao, tipos, modalidades, carga_horarias, instituicoes, acoes_educacionais, datas_conclusao, anexos, nome, ids_aceleradores)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))

        # Busca os aperfeiçoamentos
        id_progressao = request.args.get("id_solicitacao")
        acelerador = request.args.get("acelerador")
        
        response = buscar_dados_aceleradores_service(id_progressao, acelerador)

        return response

    except Exception as e:
        
        flash(f"Erro ao editar aperfeicoamento - {str(e)}", "error")

        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))
    

@sistema_de_progressao_promove_blueprint.route("/editar_titulos", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def editar_titulos():
    try:
        if request.method == "POST":

            id_progressao = request.form.get("progressao_id_titulos")
            ids_aceleradores = request.form.getlist("id[]")
            tipos = request.form.getlist("tipo[]")
            nomes_titulos = request.form.getlist("nome_titulo[]")
            instituicoes = request.form.getlist("instituicao[]")
            areas_conhecimento = request.form.getlist("area_conhecimento[]")
            relacao_atribuicoes = request.form.getlist("relacao_atribuicoes[]")
            carga_horarias = request.form.getlist("carga_horaria[]")
            datas_conclusao = request.form.getlist("data_conclusao[]")
            usados = request.form.getlist("usado[]")
            anexos = request.files.getlist("anexo[]")
            nome = request.form.get("editNomeTitulos")
            status = request.form.get("status_titulos")
            query = request.form.get("query_titulos")
            page = request.form.get("page_titulos")
            
            response = editar_titulos_service(id_progressao, tipos, nomes_titulos, carga_horarias, instituicoes, areas_conhecimento, relacao_atribuicoes, usados, datas_conclusao, anexos, nome, ids_aceleradores)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))

        
        # Busca os aperfeiçoamentos
        id_progressao = request.args.get("id_solicitacao")
        acelerador = request.args.get("acelerador")
        
        response = buscar_dados_aceleradores_service(id_progressao, acelerador)

        return response
    
    except Exception as e:
        
        flash(f"Erro ao editar titulações - {str(e)}", "error")

        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))
    

@sistema_de_progressao_promove_blueprint.route("/visualizar_documento", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def visualizar_documento():
    """
    Rota utilizada para buscar o documento na pasta z para ser exibido na página
    """
    try:
        nome_servidor = request.args.get("nome_servidor")
        nome_arquivo = request.args.get("nome_arquivo")
        acelerador = request.args.get("acelerador")

        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = r"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE"
        else:    
            caminho = r"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE"

        caminho_arquivo = os.path.join (caminho, nome_servidor, acelerador, nome_arquivo)

        if not os.path.exists(caminho_arquivo):
            return render_template('base/error/arquivo_nao_encontrado.html'), 404
        
        return send_file(caminho_arquivo)
    
    except Exception as e:    
        logging.error(f"Não foi possível abrir o comprovante do servidor: {str(e)}")
        return render_template('base/error/arquivo_nao_encontrado.html'), 500


@sistema_de_progressao_promove_blueprint.route("/incluir_documentos_comissao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def incluir_documentos_comissao():
    """
    Rota para incluir a documentação dos "Aceleradores", incluindo os comprovantes, no processo do SEI.
    """
    json = request.get_json()
    dados_requisicao = json.get("dados_requisicao", None)

    if not dados_requisicao:
        return {"status": "error", "message": "Dados da requisição não enviados.", "data": "error"}, 400
    
    response = incluir_documentos_comissao_service(dados_requisicao)
    
    return response

@sistema_de_progressao_promove_blueprint.route("/incluir_documentos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def incluir_documentos():
    """
    Rota para incluir a documentação dos "Aceleradores", incluindo os comprovantes, no processo do SEI.
    """
    json = request.get_json()
    dados_requisicao = json.get("dados_requisicao", None)

    if not dados_requisicao:
        return {"status": "error", "message": "Dados da requisição não enviados.", "data": "error"}, 400
    
    response = incluir_documentos_service(dados_requisicao)
    
    return response

@sistema_de_progressao_promove_blueprint.route("/assinar_documentos_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def assinar_documentos_servidor():
    """
    Rota para incluir a documentação dos "Aceleradores", incluindo os comprovantes, no processo do SEI.
    """
    id_solicitacao = request.form.get("idSolicitacaoAssinar")
    processo = request.form.get("inputProcessoAssinar")

    response = encaminhar_para_chefia_service(id_solicitacao, processo)

    flash(response["message"], response["status"])
    return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", **request.args))

@sistema_de_progressao_promove_blueprint.route("/salvar_dados_pessoais_servidor", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def salvar_dados_pessoais_servidor():
    """
    Endpoint utilizado para salvar os dados pessoais que vão ser inseridos nos documentos do SEI
    """
    
    dados = request.json.get("dados")

    response = salvar_dados_pessoais_service(dados)

    return response.json()


@sistema_de_progressao_promove_blueprint.route("/editar_atuacoes_mensais_geral", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def editar_atuacoes_mensais_geral():
    try:
        if request.method == "POST":
            
            # Busca os dados vindos do front
            id_progressao = request.form.get("progressao_id_mensais_geral")
            nome = request.form.get("editNomeMensaisGeral")
            status = request.form.get("status_mensais_geral")
            query = request.form.get("query_mensais_geral")
            page = request.form.get("page_mensais_geral")

            # Dados de cargos comissionados - cc
            ids_cc = request.form.getlist("id_cargo_comissao[]")
            simbolos_cc = request.form.getlist("simbolo_cargo_comissao[]")
            portarias_cc = request.form.getlist("portaria_cargo_comissao[]")
            datas_inicio_cc = request.form.getlist("data_inicio_cargo_comissao[]")
            datas_fim_cc = request.form.getlist("data_fim_cargo_comissao[]")
            anexos_cc = request.files.getlist("anexo_cargo_comissao[]")
            cargos_comissao = [
                {
                    "id": id_cc,
                    "simbolo": simbolo,
                    "portaria": portaria,
                    "data_inicio": inicio,
                    "data_fim": fim,
                    "anexo": anexo,
                }
                for id_cc, simbolo, portaria, inicio, fim, anexo in zip(
                    ids_cc,
                    simbolos_cc,
                    portarias_cc,
                    datas_inicio_cc,
                    datas_fim_cc,
                    anexos_cc,
                )
            ]

            # Dados de FCs e Gratificadas - fc_grat
            ids_fc_grat = request.form.getlist("id_fc_grat[]")
            tipos_fc_grat = request.form.getlist("tipo_fc_grat[]")
            valores_fc_grat = request.form.getlist("valor_fc_grat[]")
            portarias_fc_grat = request.form.getlist("portaria_fc_grat[]")
            datas_inicio_fc_grat = request.form.getlist("data_inicio_fc_grat[]")
            datas_fim_fc_grat = request.form.getlist("data_fim_fc_grat[]")
            anexos_fc_grat = request.files.getlist("anexo_fc_grat[]")
            fcs_grat = [
                {
                    "id": id_fc_grat,
                    "tipo": tipo,
                    "valor": valor,
                    "portaria": portaria,
                    "data_inicio": inicio,
                    "data_fim": fim,
                    "anexo": anexo,
                }
                for id_fc_grat, tipo, valor, portaria, inicio, fim, anexo in zip(
                    ids_fc_grat,
                    tipos_fc_grat,
                    valores_fc_grat,
                    portarias_fc_grat,
                    datas_inicio_fc_grat,
                    datas_fim_fc_grat,
                    anexos_fc_grat
                )
            ]

            # Dados de funções designadas - fd
            ids_fd = request.form.getlist("id_designada[]")
            valores_fd = request.form.getlist("valor_funcao_designada[]")
            portarias_fd = request.form.getlist("portaria_funcao_designada[]")
            datas_inicio_fd = request.form.getlist("data_inicio_funcao_designada[]")
            datas_fim_fd = request.form.getlist("data_fim_funcao_designada[]")
            anexos_fd = request.files.getlist("anexo_funcao_designada[]")
            funcoes_designadas = [
                {
                    "id": id_fd,
                    "valor": valor,
                    "portaria": portaria,
                    "data_inicio": inicio,
                    "data_fim": fim,
                    "anexo": anexo,
                }
                for id_fd, valor, portaria, inicio, fim, anexo in zip(
                    ids_fd,
                    valores_fd,
                    portarias_fd,
                    datas_inicio_fd,
                    datas_fim_fd,
                    anexos_fd
                )
            ]

            # Dados de conselhos e comitês - con
            ids_con = request.form.getlist("id_conselhos_comites[]")
            tipos_con = request.form.getlist("tipo_conselhos_comites[]")
            objetos_con = request.form.getlist("objeto_conselhos_comites[]")
            portarias_con = request.form.getlist("portaria_conselhos_comites[]")
            datas_inicio_con = request.form.getlist("data_inicio_conselhos_comites[]")
            datas_fim_con = request.form.getlist("data_fim_conselhos_comites[]")
            anexos_con = request.files.getlist("anexo_conselhos_comites[]")
            conselhos_comites = [
                {
                    "id": id_con,
                    "tipo": tipo,
                    "objeto": objeto,
                    "portaria": portaria,
                    "data_inicio": inicio,
                    "data_fim": fim,
                    "anexo": anexo,
                }
                for id_con, tipo, objeto, portaria, inicio, fim, anexo in zip(
                    ids_con,
                    tipos_con,
                    objetos_con,
                    portarias_con,
                    datas_inicio_con,
                    datas_fim_con,
                    anexos_con
                )
            ]

            # Dados de prioritarias - pri
            ids_pri = request.form.getlist("id_prioritarias[]")
            descricoes_pri = request.form.getlist("descricao_prioritarias[]")
            portarias_pri = request.form.getlist("portaria_prioritarias[]")
            datas_inicio_pri = request.form.getlist("data_inicio_prioritarias[]")
            datas_fim_pri = request.form.getlist("data_fim_prioritarias[]")
            anexos_pri = request.files.getlist("anexo_prioritarias[]")
            prioritarias = [
                {
                    "id": id_pri,
                    "descricao": descricao,
                    "portaria": portaria,
                    "data_inicio": inicio,
                    "data_fim": fim,
                    "anexo": anexo,
                }
                for id_pri, descricao, portaria, inicio, fim, anexo in zip(
                    ids_pri,
                    descricoes_pri,
                    portarias_pri,
                    datas_inicio_pri,
                    datas_fim_pri,
                    anexos_pri
                )
            ]

            # Faz a requisição para API
            response = editar_atuacoes_mensais_geral_service(id_progressao, nome, cargos_comissao, fcs_grat, funcoes_designadas, conselhos_comites, prioritarias)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))
        
        id_progressao = request.args.get("id_solicitacao")
        acelerador = request.args.get("acelerador")

        response = buscar_dados_aceleradores_service(id_progressao, acelerador)

        return response
    except Exception as e:
        
        flash(f"Erro ao editar titulações - {str(e)}", "error")

        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))


@sistema_de_progressao_promove_blueprint.route("/editar_atuacoes_mensais_contratos_convenios", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def editar_atuacoes_mensais_contratos_convenios():
    try:
        if request.method == "POST":
            
            # Busca os dados vindos do front
            id_progressao = request.form.get("progressao_id_mensais_contratos_convenios")
            nome = request.form.get("editNomeMensaisContratosConvenios")
            status = request.form.get("status_mensais_contratos_convenios")
            page = request.form.get("page_mensais_contratos_convenios")
            query = request.form.get("query_mensais_contratos_convenios")

            # Dados de agente de contratação
            agente_contratacao = []
            faixas_agente_contratacao = request.form.getlist("faixa_agente_contratacao[]")
            ids_agente_contratacao = request.form.getlist("ids_agente_contratacao[]")
            for i in range(0, len(faixas_agente_contratacao)):

                designados_agente_contratacao = request.form.get(f"designado_agente_contratacao_{i}", default=False)
                periodo_agente_contratacao = request.form.get(f"periodo_agente_contratacao_{i}")
                ids_agente_contratacao_processos = request.form.getlist(f"ids_agente_contratacao_{i}")
                processo_agente_contratacao = request.form.getlist(f"processo_agente_contratacao_{i}")
                objeto_agente_contratacao = request.form.getlist(f"objeto_agente_contratacao_{i}")
                portaria_agente_contratacao = request.form.getlist(f"portaria_agente_contratacao_{i}")
                anexo_agente_contratacao = request.files.getlist(f"anexo_agente_contratacao_{i}")

                agente_contratacao.append({
                    "id": ids_agente_contratacao[i],
                    "designado": "" if not designados_agente_contratacao else "checked",
                    "periodo": periodo_agente_contratacao,
                    "processos": [
                        {
                            "id": id,
                            "processo": processo,
                            "objeto": objeto,
                            "portaria": portaria,
                            "anexo": anexo
                        }for id, processo, objeto, portaria, anexo in zip(ids_agente_contratacao_processos, processo_agente_contratacao, objeto_agente_contratacao, portaria_agente_contratacao, anexo_agente_contratacao)
                    ]}
                )

            gestor_fiscal = []
            faixas_gestor_fiscal = request.form.getlist("faixa_gestor_fiscal[]")
            ids_gestor_fiscal = request.form.getlist("ids_gestor_fiscal[]")
            for i in range(0, len(faixas_gestor_fiscal)):

                designados_gestor_fiscal = request.form.get(f"designado_gestor_fiscal_{i}", default=False)
                nivel_qtd_gestor_fiscal = request.form.get(f"nivel_qtd_gestor_fiscal_{i}")
                periodo_gestor_fiscal = request.form.get(f"periodo_gestor_fiscal_{i}")
                ids_gestor_fiscal_processos = request.form.getlist(f"ids_gestor_fiscal_{i}")
                processo_gestor_fiscal = request.form.getlist(f"processo_gestor_fiscal_{i}")
                objeto_gestor_fiscal = request.form.getlist(f"objeto_gestor_fiscal_{i}")
                portaria_gestor_fiscal = request.form.getlist(f"portaria_gestor_fiscal_{i}")
                nivel_complexidade_gestor_fiscal = request.form.getlist(f"nivel_complexidade_gestor_fiscal_{i}")
                anexo_gestor_fiscal = request.files.getlist(f"anexo_gestor_fiscal_{i}")

                gestor_fiscal.append({
                    "id": ids_gestor_fiscal[i],
                    "nivel_qtd": nivel_qtd_gestor_fiscal,
                    "designado": "" if not designados_gestor_fiscal else "checked",
                    "periodo": periodo_gestor_fiscal,
                    "processos": [
                        {
                            "id": id,
                            "processo": processo,
                            "objeto": objeto,
                            "portaria": portaria,
                            "nivel_complexidade": nivel_complexidade,
                            "anexo": anexo
                        }for id, processo, objeto, portaria, nivel_complexidade, anexo in zip(ids_gestor_fiscal_processos, processo_gestor_fiscal, objeto_gestor_fiscal, portaria_gestor_fiscal, nivel_complexidade_gestor_fiscal, anexo_gestor_fiscal)
                    ]}
                )

            # Faz a requisição para API
            response = editar_atuacoes_mensais_contratos_convenios_service(id_progressao, nome, agente_contratacao, gestor_fiscal)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))
        
        id_progressao = request.args.get("id_solicitacao")
        acelerador = request.args.get("acelerador")

        response = buscar_dados_aceleradores_service(id_progressao, acelerador)

        return response
    except Exception as e:
        
        flash(f"Erro ao editar titulações - {str(e)}", "error")

        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))


@sistema_de_progressao_promove_blueprint.route("/buscar_dados_pessoais", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def buscar_dados_pessoais():
    """
    Rota que faz a busca dos dados pessoais cadastrados pelo servidor
    """

    solicitacao_id = request.args.get("id_solicitacao")
    status = request.args.get("status")
    page = request.args.get("page")
    query = request.args.get("query")

    data = buscar_dados_pessoais_service(solicitacao_id)

    if data['status'] == "error":
        # Não funciona assim 
        flash(data["message"], "error")
        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))
    
    return data
    

@sistema_de_progressao_promove_blueprint.route("/editar_atuacoes_unicas", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def editar_atuacoes_unicas():
   
    try:
        if request.method == "POST":
           
            # Busca os dados vindos do front
            id_progressao = request.form.get("progressao_id_atuacoes_unicas")
            nome = request.form.get("editNomeAtuacoesUnicas")
            status = request.form.get("status_atuacoes_unicas")
            query = request.form.get("query_atuacoes_unicas")
            page = request.form.get("page_atuacoes_unicas")
 
            # Publicação de artigos, livros ou pesquisas científicos em periódicos - issn
            ids_ISSN = request.form.getlist("id_issn[]")
            tipo_ISSN = request.form.getlist("tipo_ISSN[]")
            titulo_ISSN = request.form.getlist("titulo_ISSN[]")
            periodico_ISSN = request.form.getlist("periodico_ISSN[]")
            numero_ISSN = request.form.getlist("numero_ISSN[]")
            relacao_ISSN = request.form.getlist("relacao_ISSN[]")
            data_da_publicacao_ISSN = request.form.getlist("data_da_publicacao_ISSN[]")
            anexo_ISSN = request.files.getlist("anexo_ISSN[]")
            dados_issn = [
                {
                    "id": id_issn,
                    "faixa": tipo,
                    "titulo": titulo,
                    "periodico": periodico,
                    "numero": numero,
                    "relacao": relacao,
                    "data_da_publicacao": data_da_publicacao,
                    "anexo": anexo,
                }
                for id_issn, tipo, titulo, periodico, numero, relacao, data_da_publicacao, anexo in zip(
                    ids_ISSN,
                    tipo_ISSN,
                    titulo_ISSN,
                    periodico_ISSN,
                    numero_ISSN,
                    relacao_ISSN,
                    data_da_publicacao_ISSN,
                    anexo_ISSN
                )
            ]
           
            # Publicação de livros com corpo editorial e Número Padrão Internacional de Livro - isbn
            ids_ISBN = request.form.getlist("id_isbn[]")
            tipo_ISBN = request.form.getlist("tipo_ISBN[]")
            titulo_ISBN = request.form.getlist("titulo_ISBN[]")
            editora_ISBN = request.form.getlist("editora_ISBN[]")
            numero_ISBN = request.form.getlist("numero_ISBN[]")
            relacao_ISBN = request.form.getlist("relacao_ISBN[]")
            data_da_publicacao_ISBN = request.form.getlist("data_da_publicacao_ISBN[]")
            anexo_ISBN = request.files.getlist("anexo_ISBN[]")
            dados_isbn = [
                {
                    "id": ids_isbn,
                    "faixa": tipo,
                    "titulo": titulo,
                    "editora": editora,
                    "numero": numero,
                    "relacao": relacao,
                    "data_da_publicacao": data_da_publicacao,
                    "anexo": anexo,
                }
                for ids_isbn, tipo, titulo, editora, numero, relacao, data_da_publicacao, anexo in zip(
                    ids_ISBN,
                    tipo_ISBN,
                    titulo_ISBN,
                    editora_ISBN,
                    numero_ISBN,
                    relacao_ISBN,
                    data_da_publicacao_ISBN,
                    anexo_ISBN
                )
            ]
           
            # Dados de Artigos ou pesquisas científicos em eventos - evento
            ids_evento = request.form.getlist("id_eventos[]")
            abrangencia_evento = request.form.getlist("abrangencia_evento[]")
            titulo_evento = request.form.getlist("titulo_evento[]")
            nome_evento = request.form.getlist("nome_evento[]")
            relacao_evento = request.form.getlist("relacao_evento[]")
            data_da_aprovacao_evento = request.form.getlist("data_da_aprovacao_evento[]")
            anexo_evento = request.files.getlist("anexo_evento[]")
            dados_evento = [
                {
                    "id": id_evento,
                    "abrangencia": abrangencia,
                    "titulo": titulo,
                    "nome": nome_do_evento,
                    "relacao": relacao,
                    "dt_aprovacao": data_da_aprovacao,
                    "anexo": anexo,
                }
                for id_evento, abrangencia, titulo, nome_do_evento, relacao, data_da_aprovacao, anexo in zip(
                    ids_evento,
                    abrangencia_evento,
                    titulo_evento,
                    nome_evento,
                    relacao_evento,
                    data_da_aprovacao_evento,
                    anexo_evento
                )
            ]
           
            # Registro de patente ou de cultivares - pc (patente/cultivar)
            ids_cultivar = request.form.getlist("id_cultivar[]")
            tipo_pc = request.form.getlist("tipo_pc[]")
            descricao_pc = request.form.getlist("descricao_pc[]")
            orgao_registrador_pc = request.form.getlist("orgao_registrador_pc[]")
            numero_registro_pc = request.form.getlist("numero_registro_pc[]")
            relacao_pc = request.form.getlist("relacao_pc[]")
            data_registro_pc = request.form.getlist("data_registro_pc[]")
            anexo_pc = request.files.getlist("anexo_pc[]")
            dados_pc = [
                {
                    "id": id_cultivar,
                    "faixa": tipo,
                    "descricao": descricao,
                    "orgao_registrador": orgao_registrador,
                    "registro": registro,
                    "relacao": relacao,
                    "dt_registro": data_registro,
                    "anexo": anexo,
                }
                for id_cultivar, tipo, descricao, orgao_registrador, registro, relacao, data_registro, anexo in zip(
                    ids_cultivar,
                    tipo_pc,
                    descricao_pc,
                    orgao_registrador_pc,
                    numero_registro_pc,
                    relacao_pc,
                    data_registro_pc,
                    anexo_pc
                )
            ]
           
            # Desenvolvimento de estágio pós-doutoral no órgão - estagio
            ids_doutoral = request.form.getlist("id_doutoral[]")
            titulo_estagio = request.form.getlist("titulo_estagio[]")
            descricao_estagio = request.form.getlist("descricao_estagio[]")
            edital_estagio = request.form.getlist("edital_estagio[]")
            carga_horaria_estagio = request.form.getlist("carga_horaria_estagio[]")
            data_de_inicio = request.form.getlist("data_de_inicio[]")
            data_de_termino = request.form.getlist("data_de_termino[]")
            duracao_meses_estagio = request.form.getlist("duracao_meses_estagio[]")
            anexo_estagio = request.files.getlist("anexo_estagio[]")
            dados_estagio = [
                {
                    "id": id_doutoral,
                    "titulo": titulo,
                    "descricao": descricao,
                    "edital": edital,
                    "carga_horaria": carga_horaria,
                    "dt_inicio": data_de_inicio,
                    "dt_termino": data_de_termino,
                    "duracao_meses": duracao_meses,
                    "anexo": anexo
                }
                for id_doutoral, titulo, descricao, edital, carga_horaria, data_de_inicio, data_de_termino, duracao_meses, anexo in zip(
                    ids_doutoral,
                    titulo_estagio,
                    descricao_estagio,
                    edital_estagio,
                    carga_horaria_estagio,
                    data_de_inicio,
                    data_de_termino,
                    duracao_meses_estagio,
                    anexo_estagio
                )
            ]
           
            response = editar_atuacoes_unicas_service(id_progressao, nome, dados_issn, dados_isbn, dados_evento, dados_pc, dados_estagio)
           
            flash(response["message"], response['status'])
 
            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", status=status if status else None, query=query if query else None, page=page))
   
           
        id_progressao = request.args.get("id_solicitacao")
        acelerador = request.args.get("acelerador")
 
        response = buscar_dados_aceleradores_service(id_progressao, acelerador)
 
        return response
    except Exception as e:
       
        flash(f"Erro ao editar atuações - {str(e)}", "error")
       
        return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))


@sistema_de_progressao_promove_blueprint.route("/analise_comissao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def analise_comissao_page():
    """
    Usado para carrgar a página de análise da comissão das progressões
    """

    try:
        # Busca os dados vindo da requisição
        query = request.args.get("query", default="")
        status = request.args.get("status", default="AGUARDANDO ANÁLISE - COMISSÃO")
        page = request.args.get("page", default=1)

        status_list = ["TODOS", "AGUARDANDO ANÁLISE - COMISSÃO", "AGUARDANDO ASSINATURAS - COMISSÃO", "AGUARDANDO PORTARIA", "CONCLUIDO"]

        # Chama o serviço que busca as solicitações
        data = buscar_progressoes_solicitadas(query, status, page)

        if data['status'] == "error":
            flash(data['message'], data['status'])
            return redirect(url_for("sistema_de_progressao_promove.home_page"))

        # Busca os blocos de assinatura da comissão para o modal de gerar a documentação
        blocos = buscar_blocos_assinatura_comissao_service()

        if blocos['status'] == "error":
            flash(blocos['message'], blocos['status'])

        return render_template("sistema_de_progressao_promove/analise_comissao_page/analise_comissao.html",
            hide_btn_voltar=True,
            progressoes_solicitadas=data["solicitacoes"],
            total_solicitacoes=0,
            pages=data["paginas_total"],
            page=int(page),
            status_list=status_list,
            status=status,
            query=query,
            blocos_assinatura=blocos.get("blocos_assinatura", []) if blocos['status'] == "success" else []
        )
    
    except Exception as e:
        
        logging.error(f"Erro: {e}")
        flash(f"Não foi possível carregar as solicitações - Error: {str(e)}", "error")
        return redirect(url_for("sistema_de_progressao_promove.home_page"))


@sistema_de_progressao_promove_blueprint.route("/validar_comissao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def validar_comissao():
    """
    Endpoint que fica por conta de salvar o veredito da validação
    """
    try:
        # Busca os dados vindo da requisição
        data = request.get_json()
        avaliacoes = data["avaliacoes"]
        progressao_id = data["progressao_id"]
        acelerador = data["acelerador"]

        # Envia para o banco
        response = validar_comissao_service(progressao_id, avaliacoes, acelerador)

        return response.json()
    except Exception as e:
        logging.error(f"Erro ao salvar a validação da comissão: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível salvar a validação da comissão - Erro na rota (portal): {str(e)}"}, 500


@sistema_de_progressao_promove_blueprint.route("/buscar_membros_comissao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def buscar_membros_comissao():
    """
    Endpoint que retorna a composição vigente da comissão e se a comissão já validou todos os itens da solicitação
    """
    id_progressao = request.args.get("id_progressao")

    return buscar_membros_comissao_service(id_progressao)


@sistema_de_progressao_promove_blueprint.route("/salvar_membros_comissao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def salvar_membros_comissao():
    """
    Endpoint que salva a composição vigente da comissão
    """
    id_progressao = request.get_json().get("id_progressao")
    membros = request.get_json().get("membros", [])

    return salvar_membros_comissao_service(id_progressao, membros)


@sistema_de_progressao_promove_blueprint.route("/confirmar_assinaturas_comissao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def confirmar_assinaturas_comissao():
    """
    Endpoint que confirma as assinaturas dos documentos da comissão e encaminha a solicitação para AGUARDANDO PORTARIA
    """
    id_progressao = request.form.get("idSolicitacaoConfirmar")

    response = confirmar_assinaturas_comissao_service(id_progressao)

    flash(response["message"], response["status"])
    return redirect(url_for("sistema_de_progressao_promove.analise_comissao_page", **request.args))


@sistema_de_progressao_promove_blueprint.route("/get_link_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def get_link_documento():
    """
    Retorna a URL de um documento para o cliente para que uma janela no SEI possa ser aberta
    
    """
    # Busca os dados da requisição
    dados = request.json 
    documento = dados['numero']
    
    try:
        # Pega o link do documento via API 
        response_documento = requisicao_consultar_documento(23850, documento)
        response_documento_data = response_documento.json()
        link_documento = response_documento_data['data']['LinkAcesso']
        
        if link_documento:
            return {"status": "success", "link": link_documento}
        else:
            return {"status": "error", "message": "Link do documento não encontrado."}
      
    except Exception as e:
    
        logging.error('Erro ao recuperar o link do documento: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao recuperar o link do documento."}

@sistema_de_progressao_promove_blueprint.route("/buscar_dados_chefia", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def buscar_dados_chefia():
    """
    Endpoint que retorna os dados da chefia baseado no CPF informado
    """
    cpf = request.args.get("cpf")

    dados = buscar_dados_chefia_service(cpf)

    return dados

@sistema_de_progressao_promove_blueprint.route("/excluir_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def excluir_progressao():
    """
    Endpoint que faz a exclusão de uma progressão
    """
    id_progressao = request.form.get("idSolicitacaoExclusao")

    exclusao = excluir_progressao_service(id_progressao)

    flash(exclusao["message"], exclusao["status"])
    return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page", **request.args))


@sistema_de_progressao_promove_blueprint.route("/buscar_dados_recalculo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def buscar_dados_recalculo():
    """
    Busca os dados do servidor e os afastamentos da solicitação para o modal de recálculo da pontuação
    """
    nro_processo = request.args.get("nro_processo", default="")
    status = request.args.get("status", default="")

    if not nro_processo or not status:
        return {"status": "error", "message": "Dados necessários para a requisição não enviados ou enviados incorretos.", "data": "error"}, 400

    response = buscar_dados_recalculo_service(nro_processo=nro_processo, status=status)
    if response.get("status") == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/calcular_pontuacao_validados", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def calcular_pontuacao_validados():
    if request.method == "POST":
        json = request.get_json()
        nro_processo = json.get("nro_processo")
        status = json.get("status")
        # Opcional: quando enviados, substituem os afastamentos registrados na solicitação
        afastamentos = json.get("afastamentos")

        if not nro_processo or not status:
            return {"status": "error", "response": "Dados necessários para a requisição não enviados ou enviados incorretos.", "data": "error"}, 400

        if afastamentos is not None:
            campos_obrigatorios = ("dt_inicio", "dt_fim", "tipo_afastamento")
            if not isinstance(afastamentos, list) or not all(isinstance(afastamento, dict) and all(afastamento.get(campo) for campo in campos_obrigatorios) for afastamento in afastamentos):
                return {"status": "error", "message": "Os afastamentos enviados estão incompletos ou em formato inválido.", "data": "error"}, 400

        response = calcular_pontuacao_validados_service(nro_processo=nro_processo, status=status, afastamentos=afastamentos)

        if response.get("status") == "success":
            return response, 200
        return response, 500


@sistema_de_progressao_promove_blueprint.route("/indeferir_solicitacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def indeferir_solicitacao():
    nro_processo = request.json.get("nro_processo")
    status = request.json.get("status")

    if not nro_processo or not status:
        return {"status": "error", "response": "Dados necessários para a requisição não enviados ou enviados incorretos.", "data": "error"}, 400

    response = indeferir_solicitacao_service(nro_processo=nro_processo, status=status)
    if response.get("status") == "success":
        return response, 200
    return response, 500


# @sistema_de_progressao_promove_blueprint.route("/gerar_relatorio_calculo_pdf", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
# def gerar_relatorio_calculo_pdf():
    # dados_form = request.json.get("dados_form")

    # response = gerar_relatorio_calculo_pdf_service(dados_form=dados_form)

    # return render_template("sistema_de_progressao_promove/pdf/relatorio_calculo.html")


@sistema_de_progressao_promove_blueprint.route("/gerar_relatorio_progressao", methods=["POST", "GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def gerar_relatorio_calculo_pdf():

    response = gerar_relatorio_progressao_pdf_service()

    return send_file(
        response,          # Transforma os bytes da variável em um arquivo virtual
        mimetype='application/pdf',
        as_attachment=True,             # Força o navegador/webview a abrir o pop-up de download
        download_name='relatorio_promove.pdf' # Nome padrão que aparecerá na janela de salvar
    )


@sistema_de_progressao_promove_blueprint.route("/gerar_portaria_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def gerar_portaria_progressao():
    portaria_progressao = Portaria_progressao()

    if portaria_progressao.validate_on_submit():
        form_data = portaria_progressao.data

        nro_processo = form_data.get("nro_processo")
        id_unidade = form_data.get("id_unidade")
        numero_portaria = form_data.get("numero_portaria")
        dt_implementacao = form_data.get("dt_implementacao")

        response = gerar_portaria_progressao_service(nro_processo=nro_processo, id_unidade=id_unidade, numero_portaria=numero_portaria, dt_implementacao=dt_implementacao)
        flash(response.get("message"), response.get("status"))
    else:
        flash("Não foi possível validar os dados do formulário.", "error")

    return redirect(url_for("sistema_de_progressao_promove.controlar_portarias_page"))


@sistema_de_progressao_promove_blueprint.route("/concluir_progressoes_solicitadas", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def concluir_progressoes_solicitadas():
    anexar_portaria = Anexar_portaria()

    if anexar_portaria.validate_on_submit():
        form_data = anexar_portaria.data

        portaria = form_data.get("portaria")
        id_unidade = form_data.get("id_unidade")
        nro_diario_oficial = form_data.get("nro_diario_oficial")
        dt_diario_oficial = form_data.get("dt_portaria") # Expera entrada no formato de "YYYY-mm-dd" em str
        pdf_anexar_bytes = anexar_portaria.pdf_anexar.data.read() # Expera um arquivo PDF em bytes

        response = concluir_progressoes_solicitadas_service(id_unidade=id_unidade, portaria=portaria, nro_diario_oficial=nro_diario_oficial, dt_diario_oficial=dt_diario_oficial, pdf_anexar_bytes=pdf_anexar_bytes)
        flash(response.get("message"), response.get("status"))
    else:
        flash("Não foi possível validar os dados do formulário.", "error")

    return redirect(url_for("sistema_de_progressao_promove.controlar_portarias_page"))


@sistema_de_progressao_promove_blueprint.route("/inserir_manual", methods=["POST", "GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def inserir_manual():
    form_chefia = Chefia(prefix="chefia")
    form_servidor = Servidor()
    form_quantia_acelerador = Quantia_acelerador()
    form_inserir_manual_titulacoes = Lista_titulacoes()
    form_inserir_manual_mensais_geral = Mensais_geral()
    form_inserir_manual_atuacoes_unicas = Atuacoes_unicas()
    form_inserir_manual_contratos_convenios = Contratos_convenios()
    form_inserir_manual_aperfeicoamentos = Lista_aperfeicoamentos()
    form_efetivo_exercicio = Efetivo_exercicio()

    if request.method == "GET":
        coletar_quantias = True

    elif request.method == "POST":
        mapping_quantias = {"cargo_em_comissao": form_inserir_manual_mensais_geral, "fcs_grats": form_inserir_manual_mensais_geral, "funcao_designada": form_inserir_manual_mensais_geral, "conselhos_comites": form_inserir_manual_mensais_geral, "prioritarias": form_inserir_manual_mensais_geral, "aperfeicoamentos": form_inserir_manual_aperfeicoamentos, "titulacoes": form_inserir_manual_titulacoes, "publicacoes_issn": form_inserir_manual_atuacoes_unicas, "publicacoes_isbn": form_inserir_manual_atuacoes_unicas, "publicacoes_eventos": form_inserir_manual_atuacoes_unicas, "publicacoes_patente_cultivar": form_inserir_manual_atuacoes_unicas, "estagio_pos_doutoral": form_inserir_manual_atuacoes_unicas, "qtd_agente_contratacao": form_inserir_manual_contratos_convenios, "qtd_gestor_fiscal": form_inserir_manual_contratos_convenios}

        for k, v in form_quantia_acelerador.data.items():
            if not v:
                continue

            if k not in ("qtd_agente_contratacao", "qtd_gestor_fiscal"):
                for ui in range(v):
                    form_subtipo = getattr(mapping_quantias[k], k)
                    form_subtipo.append_entry({"dt_fim": ""})
            else:
                v.pop(0)
                if not v:
                    continue

                for qtd_processos in v:
                    form_subtipo = getattr(mapping_quantias[k], k.replace("qtd_", ""))
                    form_subtipo.append_entry({"qt_processos": qtd_processos})
                for entry in form_subtipo.entries:
                    qt_processos = entry.data.get("qt_processos")
                    if not qt_processos:
                        continue

                    for ui in range(qt_processos):
                        getattr(entry, "processos_atuados").append_entry()

        coletar_quantias = False

    return render_template("sistema_de_progressao_promove/inserir_manual/inserir_manual.html",
                        coletar_quantias=coletar_quantias,
                        quantia_acelerador=form_quantia_acelerador,
                        aperfeicoamentos=form_inserir_manual_aperfeicoamentos,
                        titulacoes=form_inserir_manual_titulacoes,
                        mensais_geral=form_inserir_manual_mensais_geral,
                        atuacoes_unicas=form_inserir_manual_atuacoes_unicas,
                        contratos_convenios=form_inserir_manual_contratos_convenios,
                        servidor=form_servidor,
                        chefia=form_chefia,
                        efetivo_exercicio=form_efetivo_exercicio
                    )


@sistema_de_progressao_promove_blueprint.route("/salvar_progressao_manual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def salvar_progressao_manual():
    if request.method == "POST":
        form_chefia = Chefia(prefix="chefia")
        form_servidor = Servidor()
        form_inserir_manual_titulacoes = Lista_titulacoes()
        form_inserir_manual_mensais_geral = Mensais_geral()
        form_inserir_manual_atuacoes_unicas = Atuacoes_unicas()
        form_inserir_manual_aperfeicoamentos = Lista_aperfeicoamentos()
        form_inserir_manual_contratos_convenios = Contratos_convenios()
        form_efetivo_exercicio = Efetivo_exercicio()

        response = salvar_progressao_realizada_manual(form_chefia=form_chefia.data, form_servidor=form_servidor.data, form_inserir_manual_titulacoes=form_inserir_manual_titulacoes.data, form_inserir_manual_mensais_geral=form_inserir_manual_mensais_geral.data, form_inserir_manual_atuacoes_unicas=form_inserir_manual_atuacoes_unicas.data, form_inserir_manual_aperfeicoamentos=form_inserir_manual_aperfeicoamentos.data, form_efetivo_exercicio=form_efetivo_exercicio.data, form_inserir_manual_contratos_convenios=form_inserir_manual_contratos_convenios.data)

        if response.get("status") == "success":
            flash(response.get("message"), "success")
            return redirect(url_for("sistema_de_progressao_promove.inserir_manual"), **request.args)
        return redirect(url_for("sistema_de_progressao_promove.inserir_manual"), **request.args)


################################################################################################################
################################## IMPORTAÇÃO DE PROGRESSÕES DO SEI ############################################
################################################################################################################

# Formulários da tela de inserção manual, na ordem das variáveis do template
FORMULARIOS_INSERCAO_MANUAL = {
    "servidor": Servidor,
    "chefia": Chefia,
    "aperfeicoamentos": Lista_aperfeicoamentos,
    "titulacoes": Lista_titulacoes,
    "mensais_geral": Mensais_geral,
    "atuacoes_unicas": Atuacoes_unicas,
    "efetivo_exercicio": Efetivo_exercicio,
}


def instanciar_formularios_importacao(dados: dict = None) -> dict:
    """
    Instancia os formulários da tela de inserção manual para a revisão da importação.
    Com "dados", preenche os formulários com eles; sem "dados", usa o formulário enviado na requisição.
    """
    formularios = {}
    for nome, classe in FORMULARIOS_INSERCAO_MANUAL.items():
        prefixo = "chefia" if nome == "chefia" else ""
        if dados is None:
            formularios[nome] = classe(prefix=prefixo)
        else:
            formularios[nome] = classe(formdata=None, data=dados.get(nome, {}), prefix=prefixo)
    return formularios


def renderizar_revisao_importacao(token: str, importacao: dict, formularios: dict, status: str):
    """
    Renderiza a tela de inserção manual no modo de revisão da importação.
    """
    return render_template("sistema_de_progressao_promove/inserir_manual/inserir_manual.html",
                        coletar_quantias=False,
                        quantia_acelerador=Quantia_acelerador(formdata=None),
                        acao_formulario=url_for("sistema_de_progressao_promove.revisar_importacao"),
                        importacao={
                            "token": token,
                            "processo": importacao["processo"],
                            "avisos": importacao["avisos"],
                            "status": status,
                            "status_opcoes": STATUS_IMPORTACAO,
                            "listas": ROTULOS_LISTAS,
                        },
                        **formularios
                    )


@sistema_de_progressao_promove_blueprint.route("/importar_progressao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def importar_progressao():
    """
    Tela de importação de progressão do SEI: o usuário informa o processo e, depois da leitura dos documentos no SEI
    (token na URL), escolhe os documentos de cada acelerador que serão importados.
    """
    token = request.args.get("token", "")
    importacao = buscar_importacao_service(token) if token else None
    if token and importacao is None:
        flash("Importação não encontrada ou expirada. Leia os documentos do processo novamente.", "error")
        return redirect(url_for("sistema_de_progressao_promove.importar_progressao"))

    return render_template("sistema_de_progressao_promove/importar_progressao/importar_progressao.html",
                        token=token,
                        processo=importacao["processo"] if importacao else "",
                        documentos=agrupar_documentos_service(importacao) if importacao else None
                    )


@sistema_de_progressao_promove_blueprint.route("/importar_progressao/ler_documentos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def ler_documentos_importacao():
    """
    Lê no SEI os documentos PROMOVE do processo informado e retorna o token da importação.
    """
    data = request.get_json(silent=True) or {}
    response = ler_documentos_sei_service(processo=str(data.get("processo", "")))
    return jsonify(response)


@sistema_de_progressao_promove_blueprint.route("/importar_progressao/extrair", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def extrair_importacao():
    """
    Extrai os dados dos documentos escolhidos e abre a revisão (tela de inserção manual preenchida).
    """
    token = request.form.get("token", "")
    eventos = [valor for chave, valor in request.form.items() if chave.startswith("escolha-") and valor]

    response = extrair_importacao_service(token=token, eventos=eventos)
    if response.get("status") != "success":
        flash(response.get("message"), "error")
        if buscar_importacao_service(token) is None:
            return redirect(url_for("sistema_de_progressao_promove.importar_progressao"))
        return redirect(url_for("sistema_de_progressao_promove.importar_progressao", token=token))

    formularios = instanciar_formularios_importacao(dados=response["data"])
    return renderizar_revisao_importacao(token, buscar_importacao_service(token), formularios, STATUS_PADRAO)


@sistema_de_progressao_promove_blueprint.route("/importar_progressao/revisao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def revisar_importacao():
    """
    Recebe o formulário da revisão da importação. Conforme o botão usado ("acao"):
    - "adicionar:<lista>": adiciona um item vazio à lista;
    - "remover:<lista>:<índice>": remove o item da lista;
    - "salvar" (padrão): grava a progressão.
    Nos dois primeiros casos e em caso de erro ao salvar, a revisão é renderizada novamente com os dados enviados.
    """
    token = request.form.get("token_importacao", "")
    importacao = buscar_importacao_service(token)
    if importacao is None:
        flash("Importação não encontrada ou expirada. Leia os documentos do processo novamente.", "error")
        return redirect(url_for("sistema_de_progressao_promove.importar_progressao"))

    acao = request.form.get("acao", "salvar")
    status = request.form.get("status_importacao", STATUS_PADRAO)
    formularios = instanciar_formularios_importacao()

    if acao.startswith("adicionar:"):
        lista = acao.split(":")[1]
        if lista in LISTAS_FORMULARIOS:
            getattr(formularios[LISTAS_FORMULARIOS[lista]], lista).append_entry()

    elif acao.startswith("remover:"):
        _, lista, indice = (acao.split(":") + ["", ""])[:3]
        if lista in LISTAS_FORMULARIOS and indice.isdigit():
            nome_formulario = LISTAS_FORMULARIOS[lista]
            dados = formularios[nome_formulario].data
            if int(indice) < len(dados[lista]):
                dados[lista].pop(int(indice))
            formularios[nome_formulario] = FORMULARIOS_INSERCAO_MANUAL[nome_formulario](formdata=None, data=dados)

    else:
        response = salvar_importacao_service(
            token=token,
            status=status,
            form_chefia=formularios["chefia"].data,
            form_servidor=formularios["servidor"].data,
            form_inserir_manual_titulacoes=formularios["titulacoes"].data,
            form_inserir_manual_mensais_geral=formularios["mensais_geral"].data,
            form_inserir_manual_atuacoes_unicas=formularios["atuacoes_unicas"].data,
            form_inserir_manual_aperfeicoamentos=formularios["aperfeicoamentos"].data,
            form_efetivo_exercicio=formularios["efetivo_exercicio"].data,
        )
        if response.get("status") == "success":
            flash(response.get("message"), "success")
            return redirect(url_for("sistema_de_progressao_promove.importar_progressao"))
        flash(response.get("message"), "error")

        # O serviço de gravação altera os dicionários recebidos; recarrega os formulários com os dados enviados
        formularios = instanciar_formularios_importacao()

    return renderizar_revisao_importacao(token, importacao, formularios, status)


@sistema_de_progressao_promove_blueprint.route("/controlar_portarias_page", methods=["POST", "GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário 3")
def controlar_portarias_page():
    portaria_progressao = Portaria_progressao()
    anexar_portaria = Anexar_portaria()

    if request.method == "GET":
        query = request.args.get("query", default="")
        query_02 = request.args.get("query_02", default="")
        # status = request.args.get("status", default=None)
        page = int(request.args.get("page", default=1))
        page_02 = int(request.args.get("page_02", default=1))
        active_tab = request.args.get("active_tab", default="")

        # Chama o serviço que busca as solicitações
        data = buscar_progressoes_solicitadas(query=query, status="AGUARDANDO PORTARIA", page=page, per_page=7)
        data_02 = buscar_progressoes_solicitadas(query=query_02, status="INCLUSO PORTARIA", page=page_02, per_page=5)

        return render_template("sistema_de_progressao_promove/portarias_page/portarias_page.html",
                                portaria_progressao=portaria_progressao,
                                anexar_portaria=anexar_portaria,
                                progressoes_solicitadas=data["solicitacoes"],
                                progressoes_solicitadas_02=data_02["solicitacoes"],
                                query=query,
                                query_02=query_02,
                                page=page,
                                page_02=page_02,
                                pages=data["paginas_total"],
                                pages_02=data_02["paginas_total"],
                                active_tab=active_tab,
                                hide_btn_voltar=True
                            )


@sistema_de_progressao_promove_blueprint.route("/update_status_solicitacao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def update_status_solicitacao():
    """
    Endpoint que fica por conta de atualizar os status das solicitações
    """
    # Busca os dados vindo da requisição
    data = request.get_json()
    id_solicitacao = data["id_solicitacao"]
    status = data["status"]

    # Envia para o banco
    response = update_progressao_status_service(id_solicitacao=id_solicitacao, status=status)
    if response.get("status") == "success":
        return response, 200
    return response, 500


@sistema_de_progressao_promove_blueprint.route("/buscar_afastamentos_servidor", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Analista")
def buscar_afastamentos_servidor():
    """
    Endpoint que fica por conta de buscar os afastamentos do servidor
    """
    # Busca os dados vindo da requisição
    dt_inicio_pontos = request.args.get("dt_inicio_pontos")
    vinculo_servidor = request.args.get("vinculo_servidor")
    id_vinculo_servidor = request.args.get("id_vinculo_servidor")

    if not dt_inicio_pontos or (not vinculo_servidor and not id_vinculo_servidor):
        return {"status": "error", "message": "Dados para a consulta não enviados ou inválidos. Consulta não realizada."}, 400

    response = buscar_afastamentos_servidor_service(dt_inicio_pontos=dt_inicio_pontos, vinculo_servidor=vinculo_servidor, vinculo_id=id_vinculo_servidor)

    if response.get("status") == "success":
        return response, 200
    return response, 500
