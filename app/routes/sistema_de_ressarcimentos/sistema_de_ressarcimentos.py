# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import logging
import os
import re
import traceback
import unicodedata
from flask import Blueprint, flash, redirect, render_template, jsonify, request, session, url_for
from flask import request, jsonify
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


# Página, exibir tudo que está dentro da pagina
@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao_page():
    """
    Página de cadastro dos ressarcimentos.
    """
    return render_template("sistema_de_ressarcimentos/cadastro_cessao/cadastrar_cessao.html")


# Busca dados pelo cpf para preencher os campos
@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_servidor/<string:cpf>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_servidor(cpf):
    """
    Busca os dados do servidor pelo CPF.
    """
    tipo_cessao = request.args.get("tipoCessao")
    
        
    # Chamada para a API externa
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_servidor',
                                    headers={"Content-Type": "application/json"}, 
                                    json={"cpf": cpf, 
                                          "tipo_cessao": tipo_cessao
                                    }
                                )
   
    
    data = response.json()
    print(data)
    return jsonify(data)
    
    
    
# Ação da pagina, salvar dados. Guarda as informações digitadas no banco
@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao():
    """
    Cadastra um processo.

    """
    data = request.get_json()

    selectTipoCessao = data.get("tipoCessao")
    processoCessao = data.get("numeroProcesso")

    cpf = data.get("cpf")
    nome = data.get("nome")
    vinculo = data.get("vinculo")

    cargoOrigem = data.get("cargoOrigem")
    lotacaoOrigem = data.get("lotacaoOrigem")
    vinculoOrigem = data.get("vinculoOrigem")

    modalidadePagamento = data.get("modalidadePagamento")
    numeroProcesso = data.get("numeroProcesso")

    cessionario = data.get("cessionario")
    cedente = data.get("cedente")

    cargoCessao = data.get("cargoCessao")
    lotacaoCessao = data.get("lotacaoCessao")

    dataInicio = data.get("dataInicio")
    dataFim = data.get("dataFim")

    ato = data.get("ato")
    atoNumero = data.get("atoNumero")
    atoData = data.get("atoData")

    numeroDiarioOficial = data.get("numeroDiarioOficial")
    dataDiarioOficial = data.get("dataDiarioOficial")

    observacao = data.get("observacao")

    numCasaCivil = data.get("numCasaCivil")
    dataCasaCivil = data.get("dataCasaCivil")

    try:
        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/cadastrar_cessao',
            headers={"Content-Type": "application/json"},
            json={
                "selecione_tipo_cessao": selectTipoCessao,
                "cpf": cpf,
                "nome": nome,
                "vinculo": vinculo,
                "vinculo_origem": vinculoOrigem,
                "cargo_origem": cargoOrigem,
                "lotacao_origem": lotacaoOrigem,
                "modalidade_pagamento": modalidadePagamento,
                "numero_processo": numeroProcesso,
                "cessionario": cessionario,
                "cedente": cedente,
                "cargo_cessao": cargoCessao,
                "lotacao_cessao": lotacaoCessao,
                "data_inicio": dataInicio,
                "data_fim": dataFim,
                "ato": ato,
                "ato_numero": atoNumero,
                "ato_data": atoData,
                "numero_diario_oficial": numeroDiarioOficial,
                "data_diario_oficial": dataDiarioOficial,
                "num_casa_civil": numCasaCivil,
                "data_casa_civil": dataCasaCivil,
                "observacao": observacao
            }
        )

        dados_api = response.json()

        if dados_api.get("status") == "error":
            logging.error(f"{dados_api.get('message')} - {dados_api.get('traceback')}")
            return jsonify(dados_api), 400

        registrar_log("info", f"Fez o cadastro cessao: {processoCessao}.")

        return jsonify(dados_api), 200

    except Exception as e:
        logging.error('Erro ao cadastrar cessao: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({
            "status": "error",
            "message": "Erro interno no servidor"
        }), 500

        # Verifica se a requisição foi bem sucedida
    #     if data["status"] == "error":
    #         logging.error(f"{data['message']} - {data['traceback']}")
    #         flash(data["message"], data["status"])
    #         return redirect(url_for("sistema_de_ressarcimentos.cadastrar_cessao_page", **request.args))
        
    #     # Registra log
    #     registrar_log("info", f'Fez o cadastro cessao: {processoCessao}.')

    #     # Exibe modal com resultado e prossegue para a página de solicitações
    #     flash(data["message"], data["status"])

    #     # Redireciona para a página de solicitações
    #     return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

    # except Exception as e:
    #     flash("Erro ao cadastrar cessao.", "error")
    #     logging.error('Erro ao cadastrar cessao: ' + str(e) + '\n' + traceback.format_exc())
    #     return redirect(url_for("sistema_de_ressarcimentos.consultar_cessoes_page", **request.args))

    

############################################################################ ATÉ AQUI É DE CADASTRAR CESSAO##########################################################

# CONSULTAR CESSOES
@sistema_de_ressarcimentos_blueprint.route("/consultar_cessoes", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_page():
    print("ENTREI NA ROTA CONSULTAR CESSOES")

    # Ano atual e lista de anos para o select
    ano_atual = datetime.datetime.now().year
    anos = list(range(ano_atual, ano_atual - 6, -1))  # Últimos 6 anos

    mes_atual = datetime.datetime.now().month
    meses = list(range(1, 13))  # Todos os meses
    nome_meses = [
        "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
    ]
    meses_com_nome = [(i, nome_meses[i-1]) for i in meses]

    # Pegar filtros do request
    filtro_ano = request.args.get('filtro_ano', str(ano_atual))
    filtro_mes = request.args.get('filtro_mes', '')
    query = request.args.get('query', '')

    # Chamada à API
    params = {
        'query': query,
        'filtro_ano': filtro_ano,
        'filtro_mes': filtro_mes
    }

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',params=params)

    if response.status_code == 200:
        processos = response.json()
        response_json = response.json()
        processos = response_json.get('items', [])       # lista de processos
        total_pages = response_json.get('total_pages', 1)
        current_page = response_json.get('current_page', 1)
    else:
        processos = []

    return render_template("sistema_de_ressarcimentos/consultar_cessao/consultar_cessao.html",processos=processos,
                                                                                                total_pages=total_pages,
                                                                                                current_page=current_page,
                                                                                                query=query,
                                                                                                filtro_ano=filtro_ano,
                                                                                                filtro_mes=filtro_mes,
                                                                                                anos=anos,
                                                                                                meses_com_nome=meses_com_nome
                                                                                            )






# @sistema_de_ressarcimentos_blueprint.route("/consultar_cessoes", methods=['GET'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def consultar_cessoes_page():
#     print("ENTREI NA ROTA CONSULTAR CESSOES")
#     """
#     Página de consulta geral dos ressarcimentos.
#     Podemos ver todos os servidores cadastrados, podemos 
#     """
    
#     # Ano atual e lista de anos para o select
#     ano_atual = datetime.datetime.now().year
#     anos = list(range(ano_atual, ano_atual - 6, -1)) # Últimos 6 anos
    
#     mes_atual = datetime.datetime.now().month
#     meses = list(range(1, mes_atual))
    
#      # Nomes dos meses para o select
#     nome_meses = [
#         "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
#         "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
#     ]
#     meses_com_nome = [(i, nome_meses[i-1]) for i in meses]
    
#     # Pegar os filtros do request
#     filtro_ano = request.args.get('filtro_ano', str(ano_atual)) #Ano atual
#     filtro_mes = request.args.get('filtro_mes', str(mes_atual))
    
#     query = request.args.get('query', '')

#     response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',
#                                     params={'query': query, 'filtro_ano':filtro_ano, 'filtro_mes':filtro_mes})
    
#     print("STATUS:", response.status_code)
#     print("TEXT:", response.text)

#     if response.status_code == 200:
#         processos = response.json()
#     else:
#         processos = []
        
#     print(response.json())

#     return render_template("sistema_de_ressarcimentos/consultar_cessao/consultar_cessao.html", processos=processos, query=query, filtro_ano=filtro_ano, 
#                                                                                                 anos=anos, filtro_mes=filtro_mes,meses_com_nome=meses_com_nome)

    
    
    










################################################################# ATÉ AQUI É CADASTRAR SERVIDOR ####################################################################

# Rota para exibir o formulário (GET)
@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def calcular_ressarcimentos_page():
    """
    Renderiza a página de cálculo de ressarcimentos.
    """
    query = request.args.get('query', '')

    # Inicialmente nenhum resultado
    resultado = None

    return render_template(
        "sistema_de_ressarcimentos/calcular_ressarcimentos/calcular_ressarcimentos.html",
        query=query,
        resultado=resultado
    )




# @sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['POST'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def calcular_ressarcimentos():
#     """
#     Página de consulta geral dos ressarcimentos.
#     """

#     query = request.args.get('query', '')

#     response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',
#                                     params={'query': query},
#                                     headers={"Content-Type": "application/json"})

#     if response.status_code == 200:
#         processos = response.json()
#     else:
#         processos = []

#     return render_template("sistema_de_ressarcimentos/calcular_ressarcimentos/calcular_ressarcimentos.html", processos=processos, query=query)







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



    
# @sistema_de_ressarcimentos_blueprint.route("/consultar_cessao_visualizar", methods=['GET'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def consultar_cessoes_visualizar_page():
#     """
#     Modal de Visualização da Cessão.
#     """

#     response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes_visualizar', headers={"Content-Type": "application/json"})

#     return render_template("sistema_de_ressarcimentos/consultar_ressarcimentos/consultar_cessao.html", processos = response.json())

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

# @sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def calcular_ressarcimentos_page():
#     """
#     Página de consulta geral dos ressarcimentos.
#     """

#     query = request.args.get('query', '')

#     response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_cessoes',
#                                     params={'query': query},
#                                     headers={"Content-Type": "application/json"})

#     if response.status_code == 200:
#         processos = response.json()
#     else:
#         processos = []

#     return render_template("sistema_de_ressarcimentos/consultar_ressarcimentos/consultar_ressarcimentos.html", processos=processos, query=query)


# @sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def calculo_bruto():
    
#     print("API_BASE_URL =", os.getenv("API_BASE_URL"))
    
#     processoid_rubrica = request.args.get("processo_id", type=int)
    
#     response = requests_session.get(
#         f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/calcular_ressarcimento',
#         params={'processo_id': processoid_rubrica},
#         headers={
#         "Content-Type": "application/json",}
#         )
    
#     data = response.json()
   
#     # Retorna os dados como JSON
#     return jsonify({
#         "status": "success",
#         "dados": data['dados']
#     })