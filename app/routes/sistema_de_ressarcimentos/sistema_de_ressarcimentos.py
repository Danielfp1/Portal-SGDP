# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import logging
import os
import traceback
from flask import Blueprint, flash, redirect, render_template, jsonify, request, session, url_for
import datetime

# Imports locais
from app.config.requests import requests_session
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ressarcimentos_blueprint = Blueprint('sistema_de_ressarcimentos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ressarcimentos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de ressarcimentos.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    return render_template("sistema_de_ressarcimentos/menu/menu.html", nivel_acesso=nivel_acesso)

@sistema_de_ressarcimentos_blueprint.route("/consultar_ressarcimentos", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_page():
    """
    Página de consulta geral dos ressarcimentos.
    """

    query = request.args.get('query', '')

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',
                                    params={'query': query},
                                    headers={"Content-Type": "application/json"})

    if response.status_code == 200:
        processos = response.json()
    else:
        processos = []

    return render_template("sistema_de_ressarcimentos/consultar_cessao/consultar_cessao.html", processos=processos, query=query)

@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao_page():
    """
    Página de cadastro dos ressarcimentos.
    """

    return render_template("sistema_de_ressarcimentos/consultar_cessao/cadastro_cessao/cadastrar_cessao.html")

@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_servidor/<string:cpf>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_servidor(cpf):
    """
    Busca os dados do servidor pelo CPF.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_servidor/{cpf}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_ressarcimentos_blueprint.route("/get_servidor_data", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Acessos", descricao_nivel_minimo="Usuário")
def get_servidor_data():
    """
    Busca dados dos servidores cedidos e requisitados no banco de dados
    """
    cpf = request.json.get("inputcpf")
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/get_servidor_data', headers={"Content-Type": "application/json"}, json={
        "cpf":cpf
    })
    data = response.json()

    return data

@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao/new", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao():
    """
    Cadastra um processo.

    """
    tipoProcesso = request.form.get("selectTipoCadastro")
    vinculos = request.form.getlist("selectVinculo") # Vínculo Interno
    origem = request.form.get("inputOrigem")
    cessionario = request.form.get("inputCessionario")
    onus = request.form.get("selectModalidadePagamento")
    atoNumero = request.form.get("inputNumero")
    atoData = request.form.get("inputDataAto")
    ato = request.form.get("selectDiplomaLegal")
    processoCessao = request.form.get("inputNumProcesso") # Processo da Cessão
    numeroDiarioOficial = request.form.get("inputNumeroDO")
    dataDiarioOficial = request.form.get("inputDataDO")
    observacao = request.form.get("inputObservacao")
    dataInicio = request.form.get("inputDataInicio")
    dataFim = request.form.get("inputDataFim")
    numOficio = request.form.get("inputNumOficio")
    dataOficio= request.form.get("inputDataOficio")
    cargoCessao= request.form.get("inputCargoExternoOrigem")
    cargoDados= request.form.get("inputCargoInternoCadastro")
    vinculoExterno = request.form.get('inputVinculo') # Vínculo Externo	
    lotacao = request.form.get("inputLotacao")
    cpf = request.form.get("inputCpf")
    nome = request.form.get("inputNome")
    cadastroNovo = request.form.get("inputCadastroNovo") # Hidden Input

    try:
        # Faz a requisição POST para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/cadastrar_cessao', headers={"Content-Type": "application/json"}, json={
            "tipoProcesso": tipoProcesso,
            "vinculos": vinculos,
            "origem": origem,
            "cessionario": cessionario,
            "onus": onus,
            "atoNumero": atoNumero,
            "atoData": atoData,
            "ato": ato,
            "processoCessao": processoCessao,  # Processo da Cessão
            "numeroDiarioOficial": numeroDiarioOficial,
            "dataDiarioOficial": dataDiarioOficial,
            "observacao": observacao,
            "dataInicio": dataInicio,
            "dataFim": dataFim,
            "inputNumOficio": numOficio,
            "inputDataOficio": dataOficio,
            "inputCargoExternoOrigem": cargoCessao,
            "inputCargoInternoCadastro": cargoDados,
            "inputVinculo": vinculoExterno,
            "inputLotacao": lotacao,
            "inputCpf": cpf,
            "inputNome": nome,
            "flagCadastroNovo": cadastroNovo # Hidden Input
        })

        # Traz o resultado da requisição
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ressarcimentos.cadastrar_cessao_page", **request.args))

        # Registra log
        registrar_log("info", f'Fez o cadastro cessao: {processoCessao}.')

        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

    except Exception as e:
        flash("Erro ao cadastrar cessao.", "error")
        logging.error('Erro ao cadastrar cessao: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))
    
@sistema_de_ressarcimentos_blueprint.route("/consultar_cessao_visualizar", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_visualizar_page():
    """
    Modal de Visualização da Cessão.
    """

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes_visualizar', headers={"Content-Type": "application/json"})

    return render_template("sistema_de_ressarcimentos/consultar_ressarcimentos/consultar_cessao.html", processos = response.json())

@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_cessao/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_cessao(id):
    """
    Busca os dados da cessão de acordo com o ID
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_cessao/{id}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_ressarcimentos_blueprint.route("/editar_cessao", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def editar_cessao():
    """
    Modal de Edit dos dados de uma cessão e registra o log.
    """

    processo_id = request.form.get("hiddenEditIdProcesso")
    tipoProcesso = request.form.get("editTipoCadastro")
    origem = request.form.get("editOrigem")
    cessionario = request.form.get("editCessionario")
    onus = request.form.get("editModalidadePagamento")
    ato = request.form.get("editDiplomaLegal")
    atoNumero = request.form.get("editNumero")
    atoData = request.form.get("editDataAto")
    processoCessao = request.form.get("editNumProcesso")
    numeroDiarioOficial = request.form.get("editNumeroDO")
    dataDiarioOficial = request.form.get("editDataDO")
    observacao = request.form.get("editObservacao")
    dataInicio = request.form.get("editDataInicio")
    dataFim = request.form.get("editDataFim")
    numeroRessarcimento = request.form.get("editNumeroRessarcimento")
    numOficio = request.form.get("editNumOficio")
    dataOficio= request.form.get("editDataOficio")
    numRetorno = request.form.get("editNumRetorno")
    atoRetorno = request.form.get("editAtoRetorno")
    processoRetorno = request.form.get("editProcessoRetorno")
    dataRetorno = request.form.get("editDataRetorno")

    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/editar_cessao', headers={"Content-Type": "application/json"}, json={
            "id": processo_id,
            "tipoProcesso": tipoProcesso,
            "origem": origem,
            "cessionario": cessionario,
            "onus": onus,
            "tipoAto": ato,
            "atoNumero": atoNumero,
            "atoData": atoData,
            "processoCessao": processoCessao,
            "numeroDiarioOficial": numeroDiarioOficial,
            "dataDiarioOficial": dataDiarioOficial,
            "observacao": observacao,
            "dataInicioCessao": dataInicio,
            "dataFimCessao": dataFim,
            "processoRessarcimento": numeroRessarcimento,
            "numeroCasaCivil": numOficio,
            "dataCasaCivil": dataOficio,
            "numeroAtoRetorno": numRetorno,
            "atoRetorno": atoRetorno,
            "processoRetorno": processoRetorno,
            "dataRetorno": dataRetorno,
        })

        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

        # Registra log
        registrar_log("info", f'Fez a alteração no processo de Id: {id}.')

        # Exibe modal com resultado e prossegue para a página de solicitações
        flash(data["message"], data["status"])

        # Redireciona para a página de solicitações
        return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

    except Exception as e:

        # Exibe mensagem de erro
        flash("Erro ao editar processo.", "error")
        logging.error('Erro ao editar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

# Página de pesquisa & cálculo de ressarcimentos filtrado em apenas saída
@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_ressarcimentos_page():
    """
    Página de consulta geral dos ressarcimentos.
    """

    query = request.args.get('query', '')
    apenas_saida = request.args.get('apenas_saida', True)

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_ressarcimentos',
                                    params={'query': query, 'apenas_saida': apenas_saida},
                                    headers={"Content-Type": "application/json"})

    if response.status_code == 200:
        processos = response.json()
    else:
        processos = []

    return render_template("sistema_de_ressarcimentos/analise_valores/analisar_valores.html", processos=processos, query=query)

@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_ressarcimento/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_ressarcimento(id):
    """
    Busca os dados da cessão de acordo com o ID
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_ressarcimento/{id}', headers={"Content-Type": "application/json"})
    data = response.json()

    return data

@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def calcular_ressarcimentos_page():
    """
    Página de consulta geral dos ressarcimentos.
    """

    query = request.args.get('query', '')

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',
                                    params={'query': query},
                                    headers={"Content-Type": "application/json"})

    if response.status_code == 200:
        processos = response.json()
    else:
        processos = []

    return render_template("sistema_de_ressarcimentos/consultar_ressarcimentos/consultar_ressarcimentos.html", processos=processos, query=query)
