# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import date,datetime

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from ...forms.sistema_de_progressao_promove.calcular_progressao_page import Calcular_progressao_form
from ...forms.sistema_de_progressao_promove.controle_progressao_page import (
    Buscar_servidor,
    Docs_aperfeicoamento_servidor,
    Docs_titulacao_geral,
    Docs_assuncoes_unicas,
    Docs_assuncoes_mensais_agente_gestor,
    Docs_assuncoes_mensais_fcs_grats_conselho_prioritaria,
    Docs_dados_servidor_chefia
)
from ...services.sistema_de_progressao_promove.calcular_progressao.calcular_progressao_page import (
    calcular_progressao_service,
    detalhar_servidor_service,
    gerar_requisicao_progressao_service
)
from ...services.sistema_de_progressao_promove.controle_progressao.controle_progressao_service import (
    buscar_lista_solicitados_service,
    buscar_progressoes_solicitadas,
    editar_aperfeicoamentos_service,
    editar_titulos_service,
    incluir_documentos_service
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
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Promove")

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
        status = request.args.get("status", default="AGUARDANDO DOCUMENTAÇÃO")
        page = request.args.get("page", default=1)

        status_list = ["TODOS", "AGUARDANDO DOCUMENTAÇÃO", "AGUARDANDO ANÁLISE CHEFE", "AGUARDANDO ANÁLISE COMISSÃO", "CONCLUIDO"]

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
            
            response = editar_aperfeicoamentos_service(id_progressao, tipos, modalidades, carga_horarias, instituicoes, acoes_educacionais, datas_conclusao, anexos, nome, ids_aceleradores)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))

        
        id_progressao = request.args.get("id_solicitacao")

        # Busca os aperfeiçoamentos
        aperfeicoamento = Acelerador.query.filter(Acelerador.progressao_id == id_progressao, Acelerador.tipo == "Aperfeiçoamento").first()

        aperfeicoamentos = aperfeicoamento.dados_documento["aperfeicoamentos"]["aperfeicoamentos"]

        json = {
            "status": "success",
            "message": "Cursos buscados com sucesso.",
            "dados":{
                "progressao_id": aperfeicoamento.progressao_id,
                "nome":  aperfeicoamento.progressao.processo.vinculo.servidor.nome,
                "cpf":  aperfeicoamento.progressao.processo.vinculo.servidor.cpf,
                "vinculo": aperfeicoamento.progressao.processo.vinculo.vinculo,
                "cargo": aperfeicoamento.progressao.processo.vinculo.cargo.descricao,
                "lotacao": aperfeicoamento.progressao.processo.vinculo.unidade.nome_analitico,
                "aperfeicoamentos": aperfeicoamentos
            }
        }

        return json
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
            
            response = editar_titulos_service(id_progressao, tipos, nomes_titulos, carga_horarias, instituicoes, areas_conhecimento, relacao_atribuicoes, usados, datas_conclusao, anexos, nome, ids_aceleradores)

            flash(response["message"], response['status'])

            return redirect(url_for("sistema_de_progressao_promove.controle_progressao_page"))

        
        id_progressao = request.args.get("id_solicitacao")

        # Busca os aperfeiçoamentos
        titulo = Acelerador.query.filter(Acelerador.progressao_id == id_progressao, Acelerador.tipo == "Titulação Acadêmica").first()

        titulos = titulo.dados_documento["titulacoes_academicas"]["titulacoes"]

        json = {
            "status": "success",
            "message": "Cursos buscados com sucesso.",
            "dados":{
                "progressao_id": titulo.progressao_id,
                "nome":  titulo.progressao.processo.vinculo.servidor.nome,
                "cpf":  titulo.progressao.processo.vinculo.servidor.cpf,
                "vinculo": titulo.progressao.processo.vinculo.vinculo,
                "cargo": titulo.progressao.processo.vinculo.cargo.descricao,
                "lotacao": titulo.progressao.processo.vinculo.unidade.nome_analitico,
                "titulos": titulos
            }
        }

        return json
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

    nome_servidor = request.args.get("nome_servidor")
    nome_arquivo = request.args.get("nome_arquivo")
    acelerador = request.args.get("acelerador")

    caminho_arquivo = os.path.join (r"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE", nome_servidor, acelerador, nome_arquivo)

    return send_file(caminho_arquivo)


@sistema_de_progressao_promove_blueprint.route("/incluir_documentos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Usuário")
def incluir_documentos():
    """
    Rota para incluir a documentação dos "Aperfeiçoamentos", incluindo os comprovantes, no processo do SEI.
    """
    json = request.get_json()
    dados_requisicao = json.get("dados_requisicao", None)
    if not dados_requisicao:
        return {"status": "error", "message": "Dados da requisição não enviados.", "data": "error"}, 400
    response = incluir_documentos_service(dados_requisicao=dados_requisicao)
    return response