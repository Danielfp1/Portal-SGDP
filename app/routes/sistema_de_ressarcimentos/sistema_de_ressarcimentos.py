# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões (stdlib)
import logging
import os
import re
import traceback
import unicodedata
import base64
from datetime import datetime
from playwright.sync_api import sync_playwright
from collections import defaultdict

# Imports de terceiros
from flask import Blueprint, flash, redirect, render_template, jsonify, request, session, url_for, make_response, current_app
# from weasyprint import HTML
# from playwright.sync_api import sync_playwright

# Imports locais
from app.config.requests import requests_session
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log

from .forms import Query_filters

from ...services.sistema_de_ressarcimentos.sistema_de_ressarcimentos_consultar_cessao import (
    consultar_cessao_service,
    consultar_cessao_ById_service
)


################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ressarcimentos_blueprint = Blueprint('sistema_de_ressarcimentos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

# Rota principal do sistema de ressarcimentos, responsável por exibir o menu inicial.
# Também obtém o nível de acesso do usuário para controle de permissões na interface.
@sistema_de_ressarcimentos_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def menu():
    """
    Exibe o menu inicial do sistema de ressarcimentos.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    return render_template("sistema_de_ressarcimentos/menu/menu.html", nivel_acesso=nivel_acesso)


# Rota que exibe a página de cadastro de cessão no sistema de ressarcimentos.
# Controla acesso via autenticação e nível de permissão do usuário.
@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao_page():
    """
    Exibe a página de cadastro de cessões.
    """
    return render_template("sistema_de_ressarcimentos/cadastro_cessao/cadastrar_cessao.html")


# Rota responsável por buscar dados de um servidor a partir do CPF.
# Consulta uma API externa do sistema de ressarcimentos e retorna os dados em JSON.
@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_servidor/<string:cpf>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_servidor(cpf):
    """
    Consulta dados do servidor via CPF utilizando API externa.
    """
    tipo_cessao = request.args.get("tipoCessao")
    
        
    # Chamada para a API externa
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_servidor',
                                    headers={"Content-Type": "application/json"}, 
                                    json={"cpf": cpf, 
                                          "tipo_cessao": tipo_cessao})
   
    data = response.json()
    print(data)
    return jsonify(data)

# Rota responsável por cadastrar uma nova cessão de servidor.
# Recebe os dados do formulário, envia para a API do sistema de ressarcimentos
# e retorna o resultado do cadastro.
@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao():
    """
    Envia os dados de uma nova cessão para cadastro via API.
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
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/cadastrar_cessao',
            headers={"Content-Type": "application/json"},
            json={
                "selecione_tipo_cessao": selectTipoCessao,
                "cpf": cpf,
                "nome": nome,
                "vinculo": vinculo,
                "vinculo_origem": vinculoOrigem,
                
                "cargo_origem": cargoOrigem,
                "lotacao_origem": lotacaoOrigem,
                "cessionario": cessionario,
                "cedente": cedente,
                "cargo_cessao": cargoCessao,
                "lotacao_cessao": lotacaoCessao,
                
                
                "modalidade_pagamento": modalidadePagamento,
                "numero_processo": numeroProcesso,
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
            })

        if response.status_code != 200 and response.status_code != 201:
            return jsonify({
                "status": "error",
                "message": f"Erro na API: {response.text}"
            }), response.status_code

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
            "message": "Erro interno no servidor"}), 500
        
# Rota responsável por buscar os dados de um ressarcimento (cessão) a partir do ID.
# Consulta a API do sistema de ressarcimentos e retorna os dados em JSON.
@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_ressarcimento/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_ressarcimento(id):
    """
    Retorna os dados de uma cessão pelo ID.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_ressarcimento/{id}', 
                headers={"Content-Type": "application/json"})
    
    data = response.json()

    return data

# Rota responsável por exibir a página de visualização de uma cessão específica.
# Caso seja informado um ID, busca os dados da cessão para exibição.
@sistema_de_ressarcimentos_blueprint.route("/consultar_cessao_visualizar/<id_cessao>", methods=['GET', "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_visualizar_page(id_cessao):
    """
    Exibe a página de visualização de uma cessão específica.
    """
    cessao = consultar_cessao_ById_service(id_cessao) if id_cessao else None

    return render_template("sistema_de_ressarcimentos/consultar_cessao/visualizar_cessao/visualizar_cessao.html")


# Rota responsável por buscar os dados completos de uma cessão pelo ID.
# Consulta a API do sistema de ressarcimentos e retorna as informações em JSON.
@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_cessao/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_cessao(id):
    """
    Retorna os dados de uma cessão específica pelo ID.
    """
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_cessao/{id}', 
                headers={"Content-Type": "application/json"})
    data = response.json()

    return data


# CONSULTAR CESSOES
# Rota responsável por exibir e processar a consulta de cessões.
# Permite filtrar cessões por ano, mês e termo de busca, retornando os resultados na tela.
@sistema_de_ressarcimentos_blueprint.route("/consultar_cessoes", methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_page():

    query_filters = Query_filters(request.args)

    page = request.args.get('page', 1, type=int)

    filtro_ano = request.args.get('opcao_anos')
    filtro_mes = request.args.get('opcao_meses')
    query = request.args.get('query')

    resultado = consultar_cessao_service(
        ano=filtro_ano,
        mes=filtro_mes,
        query=query,
        page=page
    )

    cessoes = resultado["items"]
    total_pages = resultado["total_pages"]

    return render_template(
        "sistema_de_ressarcimentos/consultar_cessao/consultar_cessao.html",
        query_filters=query_filters,
        processos=cessoes,
        total_pages=total_pages,
        page=page
    )
    
    
# Rota responsável por exibir a página de cálculo de ressarcimentos.
# Inicializa a tela sem resultados e pode receber parâmetros de busca via query string.
@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def calcular_ressarcimentos_page():
    """
    Exibe a página de cálculo de ressarcimentos.
    """
    query = request.args.get('query', '')

    # Inicialmente nenhum resultado
    resultado = None

    return render_template("sistema_de_ressarcimentos/calcular_ressarcimentos/calcular_ressarcimentos.html", query=query, resultado=resultado)



# Calcular Ressarcimento
# Rota responsável por exibir a página de consulta de cálculos de ressarcimento.
# Permite ao usuário visualizar e pesquisar cálculos já realizados.
@sistema_de_ressarcimentos_blueprint.route("/consultar_calculo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_calculo_ressarcimento_page():
    """
    Exibe a página de consulta de cálculo de ressarcimentos.
    """
    return render_template("sistema_de_ressarcimentos/consultar_calculo_ressarcimento/consultar_calculo_ressarcimento.html")


# Essa é as Rota de preencher dados cessao de calcular Ressarcimento
# Rota responsável por buscar a lista de nomes disponíveis para ressarcimento.
# Consulta uma API externa e retorna os dados em formato JSON.
@sistema_de_ressarcimentos_blueprint.route("/nomes_disponiveis", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def nomes_disponiveis():
    """
    Retorna os nomes disponíveis para cálculo de ressarcimento via API externa.
    """
    try:
        api_url = f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/nomes_anos'
        response = requests_session.get(api_url, timeout=10)

        if response.status_code != 200:
            logging.error(f"Erro na API externa (nomes_disponiveis): {response.text}")
            return jsonify({"erro": "Falha ao consultar nomes"}), response.status_code

        return jsonify(response.json())
    except requests_session.exceptions.Timeout:
        logging.error("Tempo de espera da API excedido")
        return jsonify({"erro": "Tempo de espera da API excedido"}), 504
    except Exception as e:
        logging.error(f"Erro ao consultar nomes: {e}")
        return jsonify({"erro": str(e)}), 500
    

# Rota responsável por atualizar os dados de uma cessão.
# Recebe os dados do front-end e repassa para a API do sistema de ressarcimentos.
@sistema_de_ressarcimentos_blueprint.route("/atualizar_cessao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def atualizar_dados_front():
    """
    Encaminha atualização de cessão para a API externa.
    """
    data = request.get_json()
    
    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/atualizar_cessao',
                    headers={"Content-Type": "application/json"},
                    json=data)      
        
        # checagem importante
        if not response.ok:
            return jsonify({
                "erro": "API externa falhou",
                "status_code": response.status_code,
                "resposta": response.text
            }), 500

        try:
            return jsonify(response.json()), 200
        except Exception:
            return jsonify({
                "erro": "Resposta não é JSON",
                "resposta_bruta": response.text
            }), 500

    except Exception as e:
        # print("ERRO COMPLETO:")
        # print(traceback.format_exc())

        return jsonify({"erro": str(e)}), 500
    

# Colocar os dados das rubricas
# Rota responsável por calcular os ressarcimentos de rubricas de um servidor.
# Recebe os dados do front-end e encaminha o cálculo para a API do sistema.
@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos_rubricas", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def calcular_ressarcimentos_rubricas():
    """
    Encaminha solicitação de cálculo de ressarcimento de rubricas para a API externa.
    """
    
    data = request.get_json()
    
    try:
        # chamada http para API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/calcular_ressarcimento_servidor',
                    headers={"Content-Type": "application/json"},
                    json=data)
        
        # Validar o valida HTTP
        if not response.ok:
            return jsonify({
                "erro": "Erro na API externa",
                "status": response.status_code,
                "resposta": response.text
            }), 500
        
        # validar o JSON
        try:
            data_json = response.json()
        except Exception:
            return jsonify({
                "erro": "Resposta da API não é JSON válido"
            }), 500

        return jsonify(data_json), 200

    except Exception as e:
        return jsonify({"erro": str(e)}), 500





# Atualizar dados ressarcimento - olhar depois com mais cuidado depois de montar o relatorio
# @sistema_de_ressarcimentos_blueprint.route("/atualizar_dados_ressarcimento", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def atualizar_dados_ressarcimento():

#     data = request.get_json() 

#     try:
#         response = requests_session.post(
#             f'{os.getenv("API_BASE_URL").rstrip("/")}/api/sistema_de_ressarcimentos/atualizar_dados_ressarcimento',
#             headers={"Content-Type": "application/json"},
#             json=data
#         )

#         return response.json(), response.status_code

#     except Exception as e:
#         return {
#             "sucesso": False,
#             "erro": str(e)
#         }, 500
    
@sistema_de_ressarcimentos_blueprint.route("/gerar_pdf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def gerar_pdf():
    try:
        data = request.get_json()

        vinculo_id = data.get("vinculo_id")
        tipo = data.get("tipo")

        # dados do servidor vêm do FRONT
        servidor = {
            "nome": data.get("nome"),
            "cpf": data.get("cpf"),
            "vinculo": data.get("vinculo"),
            "cargo": data.get("cargo"),
            "lotacao": data.get("lotacao"),
            "origem": data.get("origem"),
            "cessionario": data.get("cessionario"),
            "data_inicio": data.get("data_inicio"),
            "data_fim": data.get("data_fim"),
            "diario_oficial": data.get("diario_oficial"),
        }

        # cálculo no SGDP
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/calcular_ressarcimento_servidor',
            headers={"Content-Type": "application/json"},
            json={
                "vinculo": data.get("vinculo"),
                "data_inicio": data.get("data_inicio"),
                "data_fim": data.get("data_fim"),
                "ano_buscado": data.get("ano_buscado")
            }
        )

        if not response.ok:
            return {
                "erro": "Erro ao calcular no SGDP",
                "status": response.status_code,
                "detalhe": response.text
            }, 500

        dados_raw = response.json()

        # pega a lista correta
        if isinstance(dados_raw, dict):
            dados_calculo = dados_raw.get("dados", [])
        else:
            dados_calculo = dados_raw
            
    
        data_hoje = datetime.now().strftime("%d/%m/%Y")
        dados_limpos = []

        for item in dados_calculo:

            descontos = item.get("descontos") or {}
            proventos = item.get("proventos") or {}

            ipasgo = descontos.get("ipasgo") or {}

            dados_limpos.append({
                "referencia": item.get("referencia") or {},

                "proventos": {
                    "valor": proventos.get("valor", 0),
                    "ferias": proventos.get("ferias", 0),
                    "decimo_bruto": proventos.get("decimo_bruto", 0),
                    "patronal": proventos.get("patronal", 0),
                    "patronal_13": proventos.get("patronal_13", 0),
                    "total_proventos": proventos.get("total", 0),
                },

                "descontos": {
                    "liquido": descontos.get("liquido", 0),
                    "ferias": descontos.get("ferias", 0),
                    "decimo_liquido": descontos.get("decimo_liquido", 0),

                    "civil_prev": descontos.get("civil_prev", 0),
                    "civil_prev_13": descontos.get("civil_prev_13", 0),
                    "patronal": proventos.get("patronal", 0),
                    "patronal_13": proventos.get("patronal_13", 0),
                    "total_previdencia":descontos.get("total_previdencia", 0),

                    "irrf": descontos.get("irrf", 0),
                    "irrf_13": descontos.get("irrf_13", 0),
                    "total_irrf":descontos.get("total_irrf", 0),

                    "ipasgo": {
                        "basico": ipasgo.get("basico", 0),
                        "basico_dependente": ipasgo.get("basico_dependente", 0),
                        "especial": ipasgo.get("especial", 0),
                        "especial_dependente": ipasgo.get("especial_dependente", 0),
                        "total": ipasgo.get("total", 0),
                    },

                    "sintego": descontos.get("sintego", 0),
                    "emprestimo": descontos.get("emprestimo", 0),
                    "seguro": descontos.get("seguro", 0),

                    "total_diversos": descontos.get("total_diversos", 0),
                },

                "total_mes": item.get("total_mes", 0),
                "id": item.get("id"),
            })
        
        
        # ================= LOGO =================
        logo_path = os.path.join(current_app.root_path, "app", "static", "logos", "images.png")

        with open(logo_path, "rb") as img:
            logo_base64 = base64.b64encode(img.read()).decode("utf-8")

        total_geral = sum(item.get("total_mes", 0) for item in dados_limpos)

        html_relatorio = render_template("sistema_de_ressarcimentos/calcular_ressarcimentos/pdf/relatorio_ressarcimento.html",

            # dados do servidor (CORRETO AGORA)
            nome=servidor.get("nome"),
            cpf=servidor.get("cpf"),
            vinculo=servidor.get("vinculo"),
            cargo=servidor.get("cargo"),
            lotacao=servidor.get("lotacao"),
            origem=servidor.get("origem"),
            cessionario=servidor.get("cessionario"),
            
            data_inicio=(datetime.strptime(servidor.get("data_inicio"), "%Y-%m-%d").strftime("%d/%m/%Y")
                if servidor.get("data_inicio") else ""),

            data_fim=(datetime.strptime(servidor.get("data_fim"), "%Y-%m-%d").strftime("%d/%m/%Y")
                if servidor.get("data_fim") else ""),
            
            diario_oficial=servidor.get("diario_oficial"),

            tipo=tipo,

            # cálculo
            valores=dados_limpos or [],
            total_geral=total_geral,

            data_hoje=data_hoje,
            
            logo=logo_base64
        )

        # PDF
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )

            page = browser.new_page()

            page.set_content(html_relatorio)

            page.wait_for_timeout(1000)  # deixa renderizar

            pdf = page.pdf(
                format="A4",
                landscape=True,
                print_background=True
            )

            browser.close()

        response = make_response(pdf)
        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = "inline; filename=relatorio.pdf"

        return response

    except Exception as e:
        import traceback

        print("ERRO COMPLETO GERAR PDF:")
        print(traceback.format_exc())

        return {"erro": "Erro ao gerar PDF"}, 500
    
    
    
@sistema_de_ressarcimentos_blueprint.route("/relatorio_cessoes", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def relatorio_cessoes_excel_page():

    # 🔹 EXEMPLO TEMPORÁRIO (mock só pra testar o HTML)
    dados = [
        {
            "nome": "João Silva",
            "cpf": "123",
            "cargo": "Professor",
            "orgao": "SEDUC",
            "tipo_ato": "Portaria",
            "numero": "123",
            "data_inicio": "2024-01-01",
            "data_fim": "2026-01-10"
        },
        {
            "nome": "Maria Souza",
            "cpf": "456",
            "cargo": "Coordenador",
            "orgao": "SEDUC",
            "tipo_ato": "Decreto",
            "numero": "456",
            "data_inicio": "2023-05-01",
            "data_fim": "2026-02-15"
        }
    ]

    # ================= AGRUPAR POR ÓRGÃO =================
    grupos_orgao = defaultdict(list)

    for d in dados:
        grupos_orgao[d["orgao"]].append(d)

    # ================= AGRUPAR RETORNO =================
    grupos_retorno = defaultdict(list)

    meses = {
        "01": "JANEIRO", "02": "FEVEREIRO", "03": "MARÇO",
        "04": "ABRIL", "05": "MAIO", "06": "JUNHO",
        "07": "JULHO", "08": "AGOSTO", "09": "SETEMBRO",
        "10": "OUTUBRO", "11": "NOVEMBRO", "12": "DEZEMBRO"
    }

    for d in dados:
        if d["data_fim"]:
            mes = d["data_fim"][5:7]
            ano = d["data_fim"][0:4]

            chave = f"{meses[mes]}/{ano}"
            grupos_retorno[chave].append(d)

    # 🔹 mandar pro HTML
    return render_template(
        "sistema_de_ressarcimentos/relatorio_cessoes/relatorio_cessoes.html",
        grupos=grupos_orgao,
        retornos=grupos_retorno
    )
    
    
@sistema_de_ressarcimentos_blueprint.route("/preview_relatorio", methods=["POST"])
def preview_relatorio():
    dados = request.json

    grupos = {
        dados.get("orgao", "Órgão"): [
            {
                "nome": dados.get("nome"),
                "cpf": dados.get("cpf"),
                "cargo": dados.get("cargo"),
                "tipo_ato": dados.get("tipo_ato"),
                "numero": dados.get("numero"),
                "data_inicio": dados.get("data_inicio"),
                "data_fim": dados.get("data_fim"),
            }
        ]
    }

    retornos = {}

    return render_template(
        "sistema_de_ressarcimentos/relatorio_cessoes/relatorio_cessoes.html",
        grupos=grupos,
        retornos=retornos
    )
# @sistema_de_ressarcimentos_blueprint.route("/relatorio_cessoes", methods=['GET'])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def relatorio_cessoes_excel_page():

#     # 🔹 Buscar dados
#     dados = buscar_relatorio()

#     # 🔹 Agrupar
#     grupos_orgao = agrupar_por_orgao(dados)
#     grupos_retorno = agrupar_retorno_por_mes(dados)

#     # 🔹 Enviar pro HTML
#     return render_template(
#         "sistema_de_ressarcimentos/relatorio_cessoes/relatorio_cessoes.html",
#         grupos=grupos_orgao,
#         retornos=grupos_retorno
#     )