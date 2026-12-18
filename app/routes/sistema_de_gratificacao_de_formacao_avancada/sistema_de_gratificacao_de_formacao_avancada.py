# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from datetime import datetime
import logging
import os
import traceback
from flask import Blueprint, flash, redirect, render_template, jsonify, request, session, url_for

# Imports locais
from app.config.requests import requests_session
from app.services.sistema_de_gratificacao_de_formacao_avancada.sistema_de_gratificacao_de_formacao_avancada import assinar_processo_service, enviar_processo_analise_service, enviar_processo_assinaturas_service, get_unidades_destino_service
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.services.sistema_de_gratificacao_de_formacao_avancada.sei_parecer_via_API import gerar_parecer
from app.services.sistema_de_gratificacao_de_formacao_avancada.sei_concessao_via_API import gerar_concessao
from app.services.sistema_de_gratificacao_de_formacao_avancada.rhnet_inserir_gratificacao import incluir_rhnet
from app.services.sistema_de_gratificacao_de_formacao_avancada.sei_despacho_final_via_API import gerar_despacho_sei
from app.utils.sei_API_utils import requisicao_concluir_processo, requisicao_consultar_processo, requisicao_consultar_documento, requisicao_enviar_processo

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_gratificacao_de_formacao_avancada_blueprint = Blueprint('sistema_de_gratificacao_de_formacao_avancada', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Gratificação de Formação Avançada")

    return render_template("sistema_de_gratificacao_de_formacao_avancada/menu/menu.html", nivel_acesso=nivel_acesso)

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/consultar_processos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def consultar_processos_page():
    """
    Página de consultar processos, onde permite realizar diversas outrar operações.
    
    """
    try:
        status = request.args.get('status', default="Todos", type=str)
        mes_referencia = request.args.get('mes_referencia', default="Todos os meses", type=str)
        query = request.args.get('query', default=None, type=str)
        page = request.args.get('page', default=1, type=int)

        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos', json={"status": status, "mes_referencia": mes_referencia, "query": query, "page": page, "page_size": 10}, headers={"Content-Type": "application/json"})
        data = response.json()
        
        if data['status'] == "error":
            flash(data['message'], data['status'])
            logging.error(f"{data['message']} - traceback: {data['traceback']}")
            return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.menu', **request.args))

        return render_template("sistema_de_gratificacao_de_formacao_avancada/consultar_processos/consultar_processos.html", 
                               processos=data['processos'],
                               status=status,
                               mes_referencia=mes_referencia,
                               query=query,
                               page=page,
                               pages=data['paginas_total'],
                               meses_referencia=data['meses_referencia'],
                               total_processos=data['total_processos']
                            )
    
    except Exception as e:
        
        flash(str(e), "error")
        
        return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.menu', **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/buscar_dados_servidor/<string:cpf>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def buscar_dados_servidor(cpf):
    """
    Busca os dados do servidor pelo CPF.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_servidor/{cpf}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/buscar_dados_processo/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def buscar_dados_processo(id):
    """
    Busca os dados do processo de acordo com o ID
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_processo/{id}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/cadastrar_processo")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def cadastrar_processo_page():
    """
    Página de cadastrar processos.
    
    """
    return render_template("sistema_de_gratificacao_de_formacao_avancada/consultar_processos/cadastrar_processo/cadastrar_processo.html")

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/cadastrar_processo/new", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def cadastrar_processo():
    """
    Cadastra um processo.

    """
    processo = request.form.get("inputProcesso")
    eventoRequerimento = request.form.get("inputEventoRequerimento")
    porcentagem = request.form.get("radioPorcentagem")
    tipoDiploma = request.form.get("selectTipoDiploma")
    vinculos = request.form.getlist("vinculosSelecionados")
    curso = request.form.get("inputCurso")
    instituicao = request.form.get("inputInstituicao")
    areaConhecimento = request.form.get("inputAreaConhecimento")
    dataConclusao = request.form.get("inputDataConclusao")
    programaPosGraduacao = request.form.get("inputProgramaPos")
    dataReconhecimento = request.form.get("inputDataReconhecimento")
    respostaComissao = request.form.get("selectRespostaComissao")
    anotacoes = request.form.get("inputAnotacoes")
    try:
        # Faz a requisição POST para a API 
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/cadastrar_processo', headers={"Content-Type": "application/json"}, json={
            "processo": processo,
            "eventoRequerimento": eventoRequerimento,
            "porcentagem": porcentagem,
            "tipoDiploma": tipoDiploma,
            "vinculosId": vinculos,
            "curso": curso,
            "instituicao": instituicao,
            "areaConhecimento": areaConhecimento,
            "dataConclusao": dataConclusao,
            "programaPosGraduacao": programaPosGraduacao,
            "dataReconhecimento": dataReconhecimento,
            "respostaComissao": respostaComissao,
            "anotacoes": anotacoes
        })
        
        # Traz o resultado da requisição
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

        # Registra log
        registrar_log("info", f'Fez o cadastro do processo {processo}.')

        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))
    
    except Exception as e: 
        flash("Erro ao cadastrar processo.", "error")
        logging.error('Erro ao cadastrar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/iniciar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def iniciar_processo():
    """
    Inicia o processo e define Status para "Aguardando criação dos documentos iniciais"
    """
    try:
        # Pega os dados enviados pelo front
        id = request.form.get("inputIdProcessoIniciar")
        
        # Chama a API
        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/iniciar_processo',
            headers={"Content-Type": "application/json"},
            json={"id": id}
        )
        data = response.json()

        # Caso dê erro, trata e retorna
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data.get('traceback', '')}")
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

        registrar_log("info", f'Processo de ID {id} iniciado.')

        flash(data["message"], "success")
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

    except Exception as e:
        logging.error('Erro ao iniciar processo: ' + str(e) + '\n' + traceback.format_exc())
        flash("Erro ao iniciar o processo.", "error")
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/editar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def editar_processo():
    """
    Edita os dados de um processo e registra o log.
    """
    eventoConcessao = request.form.get("editEventoConcessao")
    tipoDiploma = request.form.get("editTipoDiploma")
    historicoRhnet = request.form.get("editHistorico")
    anotacoes = request.form.get("editAnotacoes")
    eventoRequerimento = request.form.get("editEventoRequerimento")
    curso = request.form.get("editCurso")
    instituicao = request.form.get("editInstituicao")
    programaPos = request.form.get("editProgramaPos")
    areaConhecimento = request.form.get("editAreaConhecimento")
    dataConclusao = request.form.get("editDataConclusao")
    dataReconhecimento = request.form.get("editDataReconhecimento")
    id = request.form.get("editIdProcesso")

    try:

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/editar_processo', headers={"Content-Type": "application/json"}, json={
            "tipoDiploma": tipoDiploma,
             "eventoConcessao": eventoConcessao,
             "eventoRequerimento": eventoRequerimento,
             "observacao": historicoRhnet,
             "anotacoes": anotacoes,
             "id": id,
             "curso": curso,
             "instituicao": instituicao,
             "programaPos": programaPos,
             "areaConhecimento": areaConhecimento,
             "dataConclusao": dataConclusao,
             "dataReconhecimento": dataReconhecimento
        })

        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

        # Registra log
        registrar_log("info", f'Fez a alteração no processo de Id: {id}.')

        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao editar processo.", "error")
        logging.error('Erro ao editar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/excluir_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def excluir_processo():
    """
    Exclui um processo e registra o log
    
    """
    id = request.form.get("inputIdProcessoExcluir")
    processo = request.form.get("inputProcessoExcluir")

    try:
        # Faz a requisição pra API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/excluir_processo', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "processo": processo
        })
        
        # Armazena a resposta da API
        data = response.json()

        # Verifica a resposta
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data['traceback']}')    
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page', **request.args))
        
        # Registra a ação do usuário
        registrar_log("info", f'Fez a exclusão do processo {processo} que possui o ID {id}.')

        # Retorna o feedback ao usuário
        flash(data['message'], data['status'])
        
        # Renderiza a página
        return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page', **request.args))

    except Exception as e:
        flash("Erro ao excluir processo.", "error")
        logging.error('Erro ao excluir processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/analisar_processos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista 2")
def analisar_processos_page():
    """
    Renderiza a página onde faz a análise dos processos cadastrados pela GEVAN

    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos_analise', headers={"Content-Type": "application/json"})
    data = response.json()

    if data['status'] == "error":
        flash(data['message'], 'error')
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.menu", **request.args))

    return render_template("sistema_de_gratificacao_de_formacao_avancada/analisar_processos/analisar_processos.html", processos=data['processos'])

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/automatizar_gevan")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def automatizar_gevan_page():
    """
    Renderiza a página de automação dos usuários da GEVAN
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos_automatizar_gevan', headers={"Content-Type": "application/json"})
    data = response.json()
    
    if data['status'] == "error":
        flash(data['message'], 'error')
        logging.error(f"{data['message']} - Traceback: {data['traceback']}")
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.menu", **request.args))

    return render_template("sistema_de_gratificacao_de_formacao_avancada/automatizar_gevan/automatizar_gevan.html", processos=data['processos'])

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/enviar_processo_analise", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def enviar_processo_analise():
    """
    Altera o status do processo para "enviado para análise" de forma automatizada

    """
    id = request.form.get("inputIdProcessoEnviar")
    processo = request.form.get("inputProcessoEnviar")

    try:
        # chama o service pra fazer a requisição para a API
        data = enviar_processo_analise_service(id, processo)

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

        # Registra o log sobre a ação realizada
        registrar_log("info", f'O processo {processo} de ID {id} foi encaminhado para análise.')

         # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))
    
    except Exception as e: 

        # Exibe mensagem de erro
        flash("Erro ao enviar processo para análise.", "error")
        logging.error('Erro ao enviar processo para análise: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))


@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/enviar_processo_analise_manual", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def enviar_processo_analise_manual():
    """
    Altera o status do processo para "enviado para análise" manualmente

    """
    id = request.form.get("inputIdProcessoEnviar")
    processo = request.form.get("inputProcessoEnviar")

    try:
        # chama o service pra fazer a requisição para a API
        data = enviar_processo_analise_service(id, processo)

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

        # Registra o log sobre a ação realizada
        registrar_log("info", f'O processo {processo} de ID {id} foi encaminhado para análise.')

         # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))
    
    except Exception as e: 

        # Exibe mensagem de erro
        flash("Erro ao enviar processo para análise.", "error")
        logging.error('Erro ao enviar processo para análise: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/analisar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista 2")
def analisar_processo():
    """
    Encaminha a resposta da análise para a API, devolvendo o processos para o analista

    """
    id = request.form.get("inputIdProcessoAnalisar")
    processo = request.form.get("inputProcessoAnalisar")
    resposta = request.form.get("txtResposta", "")
    acao = request.form.get("inputAcao")

    try:
        # chama o service pra fazer a requisição para a API
        data = enviar_processo_assinaturas_service(id, processo, resposta, acao)

        # Verifica a resposta
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            flash(data['message'], data['status'])
            return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.analisar_processos_page", **request.args))

        # Registra a ação feita pelo usuário
        registrar_log("info", f'O processo {processo} de ID {id} foi análisado pela SGDP.')

        # Retorna o feedback ao usuário
        flash(data['message'], data['status'])

        # Renderiza a página de analise
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.analisar_processos_page", **request.args))

    except Exception as e:
        flash("Erro ao analisar processo.", "error")
        logging.error('Erro ao analisar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.analisar_processos_page", **request.args))
        
@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/assinar_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def assinar_processo():
    """
    Informa que o processo já foi assinado e encaminha devolta para SGDP

    """
    id = request.form.get("inputIdProcessoAssinar")
    processo = request.form.get("inputProcessoAssinar")
    decisao = request.form.get("inputProcessoDecisao")

    try:
        # Envia o processo para as unidades necessárias            
        unidades_destino = []
        if decisao == "favoravel":
            unidades_destino = ['11159']  #GEFOP
        else:
            unidades_destino = get_unidades_destino_service(id)
            if unidades_destino is None:
                raise Exception(f"Não foi possível buscar as unidades destino do processo.")
            else:
                unidades_destino.append('6627') #  envia pra SUCA também (A REQUISIÇÃO DE ENVIO DE PROCESSO NA API NÃO PODE TER '0' INICIAL)

        # Faz a requisição de enviar o processo no SEI
        response_enviar = requisicao_enviar_processo('12482', processo, unidades_destino, SinManterAbertoUnidade='N')
        response_enviar_data = response_enviar.json()
        if response_enviar_data['status'] == 'error':
            raise Exception(f"Não foi possível enviar processo para as unidades necessárias.")
        
        # chama o service pra fazer a requisição para a API
        data = assinar_processo_service(id, decisao)   
        
        # Verifica a resposta
        if(data['status'] == "error"):
            logging.error(f'{data['message']} - {data['traceback']}')
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page', **request.args))

        response_concluir_processo = requisicao_concluir_processo('23073', processo)
        response_enviar_data = response_concluir_processo.json()
        if response_enviar_data['status'] == 'error':
            raise Exception(f"Processo encaminhado para folha de pagamento, porém não foi possível concluir o processo na unidade CEAT.")

        # Registra um log da ação que o usuário fez
        registrar_log("info", f'O processo {processo} de ID {id} foi assinado.')

        # Retorna um feedback ao usuário
        flash(data['message'], data['status'])

        return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page', **request.args))
           
    except Exception as e:
        flash("Erro ao assinar processo.", "error")
        logging.error('Erro ao assinar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page", **request.args))
    
@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/automatizar_gevan", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def automatizar_gevan():
    """
    Realiza as automações referentes a GEVAN

    """

    # Busca os ids seleionados pelo usuário
    dados = request.json
    ids = dados['ids']

    # Verifica se algum foi selecionado
    if not ids:
        flash('Deve ser selecionado ao menos um processo a ser automatizado', 'error')
        return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.automatizar_gevan_page', **request.args))

    try:
        # A requisição para a API    
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/dados_automatizar', headers={"Content-Type": "application/json"}, json={
            "ids": ids
        })
        
        # Busca a resposta da API
        data = response.json()
        
        # Verifica a resposta
        if(data['status'] == "error"):
            logging.error(f'{data['message']} - {data['traceback']}')
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.automatizar_gevan_page', **request.args))

        # Verifica qual a ação desejada
        if dados['documento'] == "parecer":
           # Inicia a automacão
           resposta = gerar_parecer(data)

        elif dados['documento'] == "concessao":
           # Inicia a automação
           resposta = gerar_concessao(data)

        return resposta
      
    except Exception as e:
        # flash(str(e), "error")
        logging.error('Erro ao automatizar o(s) processo(s): ' + str(e) + '\n' + traceback.format_exc())
        # return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.automatizar_gevan_page", **request.args))
        return {"status": "error", "message": "Erro ao automatizar processos."}
    
@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/automatizar_sgdp")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista 2")
def automatizar_sgdp_page():
    """
    Renderiza a página de automação dos usuários da SGDP

    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_processos_automatizar_sgdp', headers={"Content-Type": "application/json"})
    data = response.json()
    
    if data['status'] == "error":
        flash(data['messege'], 'error')
        return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.menu", **request.args))

    return render_template("sistema_de_gratificacao_de_formacao_avancada/automatizar_sgdp/automatizar_sgdp.html", processos=data['processos'])

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/automatizar_sgdp", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista 2")
def automatizar_sgdp():
    """
    Realiza as automações referentes a SGDP
    
    """
    dados = request.json # Busca os dados da requisição

    try:
        # A requisição para a API
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/dados_automatizar', headers={"Content-Type": "application/json"}, json={
            "ids": dados['ids']
        })
        
        # Busca a resposta da API
        data = response.json()
        
        # Verifica a resposta
        if(data['status'] == "error"):
            logging.error(f'{data['message']} - {data['traceback']}')
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_gratificacao_de_formacao_avancada.automatizar_sgdp_page', **request.args))

        # Verifica qual a ação desejada
        if dados['documento'] == "rhnet":
           # Inicia a automacão
           resposta = incluir_rhnet(data)

        elif dados['documento'] == "sei":
           # Inicia a automação
           resposta = gerar_despacho_sei(data)

        return resposta
      
    except Exception as e:
        # flash(str(e), "error")
        logging.error('Erro ao automatizar o(s) processo(s): ' + str(e) + '\n' + traceback.format_exc())
        # return redirect(url_for("sistema_de_gratificacao_de_formacao_avancada.automatizar_gevan_page", **request.args))
        return {"status": "error", "message": "Erro ao automatizar processos."}
    

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/get_link_processo", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def get_link_processo():
    """
    Retorna a URL do processo para o cliente para que uma janela no SEI possa ser aberta
    
    """
    dados = request.json # Busca os dados da requisição
    processo = dados['processo']
    
    try:
        # Pega o link do processo vi API 
        response_processo = requisicao_consultar_processo(23073, processo)
        response_processo_data = response_processo.json()
        link_processo = response_processo_data['data']['LinkAcesso']
        
        if link_processo:
            return {"status": "success", "link": link_processo}
        else:
            return {"status": "error", "message": "Link do processo não encontrado."}
      
    except Exception as e:
        # flash(str(e), "error")
        logging.error('Erro ao recuperar o link do processo: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao recuperar o link do processo."}
    
@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/get_link_documento", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Analista")
def get_link_documento():
    """
    Retorna a URL de um documento para o cliente para que uma janela no SEI possa ser aberta
    
    """
    dados = request.json # Busca os dados da requisição
    documento = dados['numero']
    
    try:
        # Pega o link do documento via API 
        response_documento = requisicao_consultar_documento(12482, documento)
        response_documento_data = response_documento.json()
        link_documento = response_documento_data['data']['LinkAcesso']
        
        if link_documento:
            return {"status": "success", "link": link_documento}
        else:
            return {"status": "error", "message": "Link do documento não encontrado."}
      
    except Exception as e:
        # flash(str(e), "error")
        logging.error('Erro ao recuperar o link do documento: ' + str(e) + '\n' + traceback.format_exc())
        return {"status": "error", "message": "Erro ao recuperar o link do documento."}