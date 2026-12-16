# ==================================================================================================
# Imports
# ==================================================================================================

# ==================================================================================================
# Imports padrão (stdlib)
# ==================================================================================================

import base64
import logging
import os
import re
import traceback
import unicodedata

from collections import defaultdict
from datetime import datetime
from flask_login import current_user

from functools import wraps
from app.utils.acessos_utils import (acesso_requerido, get_nivel_acesso_usuario, login_requerido,)
from app.utils.log_utils import registrar_log
# ==================================================================================================
# Imports de terceiros
# ==================================================================================================

from flask import (Blueprint, Response, current_app, flash, jsonify, make_response, redirect, render_template, request, session,url_for,)
from requests.exceptions import HTTPError

# from playwright.sync_api import sync_playwright
# from weasyprint import HTML

# ==================================================================================================
# Imports locais
# ==================================================================================================

from app.config.requests import requests_session

from .forms import Query_filters
from ...services.sistema_de_ressarcimentos.sistema_de_ressarcimentos_consultar_cessao import (
    atualizar_cessao_service,
    buscar_dados_cessao_service,
    buscar_filtros_cessoes_service,
    buscar_dados_ressarcimento_service,
    buscar_dados_servidor_service,
    buscar_servidor_por_vinculo_service,
    cadastrar_cessao_service,
    renovar_cessao_service,
    calcular_ressarcimento_servidor,
    excluir_calculo_mes_service,
    consultar_cessao_ById_service,
    consultar_cessao_service,
    finalizar_cessao_service,
    editar_dados_retorno_front_service,
    gerar_pdf_service,
    nomes_disponiveis_service,
    relatorio_cessoes_service,
    atualizar_dados_ressarcimento_service,
    relatorio_ressarcimentos_service,
    gerar_pdf_relatorio_ressarcimentos_service,
    relatorio_requisitados_service,
    gerar_pdf_relatorio_requisitados_service,
    servidores_disposicao_prazo_service,
    nomes_disponiveis_cpf_service,
    buscar_servidores_ressarcidos_service,
    planilha_ressarcimentos_service,
    gerar_pdf_planilha_ressarcimentos_service,
    consultar_cessao_modal_service,
    salvar_alteracao_cessao_service,
    salvar_vinculo_service,
    autocomplete_service,
    sugestoes_cargo_lotacao_service,
    exportar_servidores_excel_service,
    exportar_servidores_ressarcidos_excel_service,
    buscar_planilha_anual_service,
    exportar_planilha_anual_excel_service
)

# ==================================================================================================
# Blueprint
# ==================================================================================================
sistema_de_ressarcimentos_blueprint = Blueprint('sistema_de_ressarcimentos', __name__)


def nivel_acesso_requerido(niveis_permitidos):
    """
    Restringe o acesso às rotas conforme o nível do usuário.
    Sem o nível, avisa pelo modal de mensagens e volta para a página inicial do sistema.
    """

    def decorator(funcao):

        @wraps(funcao)
        def funcao_decorada(*args, **kwargs):

            nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

            if nivel_acesso not in niveis_permitidos:

                flash("Você não tem permissão para acessar esta parte do Sistema de Ressarcimentos.", "error")
                return redirect(url_for("sistema_de_ressarcimentos.menu"))

            return funcao(*args, **kwargs)

        return funcao_decorada

    return decorator


# ==================================================================================================
# Rotas
# ==================================================================================================


@sistema_de_ressarcimentos_blueprint.route("/")
@login_requerido()
@acesso_requerido(
    sistema="Sistema de Ressarcimentos",
    descricao_nivel_minimo="Usuário"
)
def menu():
    """
    Exibe o dashboard inicial do sistema.
    """

    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    return render_template("sistema_de_ressarcimentos/servidores_disposicao/servidores_disposicao.html", nivel_acesso=nivel_acesso)
    
# @sistema_de_ressarcimentos_blueprint.route("/")
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# def menu():
    
#     """
#     Exibe a página inicial do Sistema de Ressarcimentos.

#     Busca o nível de acesso do usuário autenticado no sistema
#     e renderiza a tela principal do módulo.

#     Returns:
#         HTML: Template do menu principal.
#     """

#     # Busca o nivel de acesso do usuário
#     nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

#     return render_template("sistema_de_ressarcimentos/menu/menu.html", nivel_acesso=nivel_acesso)


@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao",methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
@nivel_acesso_requerido(list(range(2, 11)))
def cadastrar_cessao_page():

    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    return render_template("sistema_de_ressarcimentos/cadastro_cessao/cadastrar_cessao.html", nivel_acesso=nivel_acesso)



@sistema_de_ressarcimentos_blueprint.route(
    "/renovar_cessao",
    methods=["POST"]
)
@login_requerido()
@acesso_requerido(
    sistema="Sistema de Ressarcimentos",
    descricao_nivel_minimo="Usuário"
)
def renovar_cessao():
    """
    Recebe os dados do modal de renovação
    e encaminha para o service do frontend.
    """

    try:
        # O JavaScript envia FormData.
        data = request.form.to_dict()

        # Chama o service do frontend.
        resultado = renovar_cessao_service(data)

        if not resultado.get("sucesso"):
            logging.error(
                "Erro ao renovar cessão: %s",
                resultado.get("message")
            )

            return jsonify({
                "status": "error",
                "message": resultado.get(
                    "message",
                    "Não foi possível renovar a cessão."
                )
            }), resultado.get("status_code", 400)

        # Registra a operação no log.
        registrar_log(
            "info",
            (
                "Renovou a cessão original "
                f"ID: {data.get('id_cessao_original')}. "
                f"Nova cessão ID: "
                f"{resultado['dados'].get('cessao_id')}."
            )
        )

        return jsonify(resultado["dados"]), 201

    except Exception:
        logging.exception(
            "Erro na rota Flask de renovação de cessão."
        )

        return jsonify({
            "status": "error",
            "message": "Erro interno ao processar a renovação."
        }), 500



@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_servidor/<string:cpf>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_servidor(cpf):
    """
    Busca dados do servidor pelo CPF.

    Recebe o CPF pela URL e opcionalmente o tipo de cessão
    via query string para consultar dados complementares.

    Args:
        cpf (str): CPF do servidor.

    Query Params:
        tipoCessao (str): Tipo da cessão.

    Returns:
        JSON:
            Sucesso:
                dados do servidor
            Erro:
                mensagem de erro e status
    """
    try:
        
        tipo_cessao = request.args.get("tipoCessao")
        
        # resultado = buscar_dados_cessao(cpf=cpf, tipo_cessao=tipo_cessao)
        resultado = buscar_dados_servidor_service(cpf, tipo_cessao)
        
        if not resultado["sucesso"]:
            return jsonify({
                "erro": resultado["erro"],
                "status": resultado.get("status"),
                "resposta": resultado.get("resposta")
            }),500

        return jsonify(resultado["dados"]), 200
    
    except Exception as e:
        return jsonify({
            "erro": str(e)
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/buscar_servidor_por_vinculo/<string:vinculo>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_servidor_por_vinculo(vinculo):
    """
    Busca nome e CPF do servidor pelo número do vínculo.

    Query Params:
        tipoCessao (str): "Entrada" ou "Saída".
    """
    try:
        tipo_cessao = request.args.get("tipoCessao")

        resultado = buscar_servidor_por_vinculo_service(vinculo, tipo_cessao)

        if not resultado["sucesso"]:
            return jsonify({
                "status": "error",
                "message": "Erro ao buscar o servidor pelo vínculo.",
                "erro": resultado["erro"]
            }), 500

        return jsonify(resultado["dados"]), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/cadastrar_cessao", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def cadastrar_cessao_route():
    
    """
    Realiza o cadastro de uma nova cessão.

    Recebe os dados enviados via JSON, encaminha para a camada
    de serviço e registra log em caso de sucesso.

    Request Body:
        JSON contendo informações da cessão.

    Returns:
        JSON:
            Sucesso:
                dados cadastrados
            Erro:
                mensagem detalhada
    """

    try:

        data = request.get_json()

        resultado = cadastrar_cessao_service(data)

        if not resultado["sucesso"]:

            logging.error(
                f"{resultado.get('message')} - "
                f"{resultado.get('traceback')}"
            )

            return jsonify({
                "status": "error",
                "codigo": resultado.get("codigo"),
                "message": resultado.get("message")}), 400

        registrar_log(
            "info",
            f"Fez o cadastro cessao: {data.get('numeroProcesso')}."
        )

        return jsonify(resultado["dados"]), 200

    except Exception as e:

        logging.error('Erro ao cadastrar cessao: ' + str(e) + '\n' + traceback.format_exc())

        return jsonify({
            "status": "error",
            "message": "Erro interno no servidor"
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_ressarcimento/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_ressarcimento(id):
    
    """
    Busca informações de ressarcimento.

    Args:
        id (str): Identificador do registro.

    Returns:
        JSON:
            Dados do ressarcimento.
    """
    
    try:

        resultado = buscar_dados_ressarcimento_service(id)

        if not resultado["sucesso"]:
            return jsonify({
                "status": "error",
                "message": resultado.get("message")
            }), 500

        return jsonify(resultado["dados"]), 200

    except Exception as e:

        logging.error(
            'Erro ao buscar dados do ressarcimento: '
            + str(e)
        )

        return jsonify({
            "status": "error",
            "message": "Erro interno no servidor"
        }), 500

@sistema_de_ressarcimentos_blueprint.route("/autocomplete", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")        
def autocomplete():

    termo = request.args.get(
        "q",
        ""
    ).strip()

    tipo = request.args.get("tipo", "").strip()
    tipo_cessao = request.args.get("tipo_cessao", "").strip()
    resultado = autocomplete_service(
        termo=termo,
        tipo=tipo,
        tipo_cessao=tipo_cessao
    )

    return jsonify(resultado)


@sistema_de_ressarcimentos_blueprint.route("/sugestoes_cargo_lotacao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def sugestoes_cargo_lotacao():
    """Sugere cargos ou lotações já gravados no banco."""

    try:
        return jsonify(sugestoes_cargo_lotacao_service(
            campo=request.args.get("campo") or request.args.get("tipo", ""),
            termo=request.args.get("q", "")
        ))

    except Exception:
        logging.exception("Erro ao buscar sugestões de cargo ou lotação")

        return jsonify([]), 500


@sistema_de_ressarcimentos_blueprint.route("/consultar_cessao_visualizar/<id_cessao>", methods=['GET', "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_visualizar_page(id_cessao):
    
    """
    Exibe a tela de visualização detalhada da cessão.

    Args:
        id_cessao (str): Identificador da cessão.

    Returns:
        HTML: Página de visualização.
    """
    
    cessao = (consultar_cessao_ById_service(id_cessao)
        if id_cessao
        else None
    )

    return render_template("sistema_de_ressarcimentos/cadastro_cessao/cadastrar_cessao.html", cessao=cessao, visualizar=True)


@sistema_de_ressarcimentos_blueprint.route("/buscar_dados_cessao/<string:id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_dados_cessao(id):
    
    """
    Consulta dados detalhados da cessão.

    Args:
        id (str): Identificador da cessão.

    Returns:
        JSON:
            Dados da cessão.
    """

    try:

        resultado = buscar_dados_cessao_service(id)

        if not resultado["sucesso"]:
            return jsonify({
                "status": "error",
                "message": resultado.get("message")
            }), 500

        return jsonify(resultado["dados"]), 200

    except Exception as e:

        logging.error(
            'Erro ao buscar dados da cessão: '
            + str(e)
        )

        return jsonify({
            "status": "error",
            "message": "Erro interno no servidor"
        }), 500

@sistema_de_ressarcimentos_blueprint.route("/consultar_cessao_modal/<int:id_cessao>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessao_modal(id_cessao):

    try:

        resultado = consultar_cessao_modal_service(id_cessao)

        if not resultado["sucesso"]:
            return jsonify({
                "status": "error",
                "message": resultado.get("erro")
            }), resultado.get("status_code", 500)

        return jsonify(resultado["dados"]), 200

    except Exception as e:

        logging.exception("Erro ao buscar dados da cessão para o modal")

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
        
@sistema_de_ressarcimentos_blueprint.route("/salvar_alteracao", methods=["PATCH"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def salvar_alteracao_cessao_route():
    try:
        
        data = request.get_json()
        id_cessao = data.get("id_cessao")
        
        if not id_cessao:
            
            return jsonify({
                "status": "error",
                "message": "ID da cessão não informado"
            }), 400
            
        resultado = salvar_alteracao_cessao_service(data)
        
        if not resultado["sucesso"]:
            return jsonify({
                "status": "error",
                "message": resultado.get("erro", "Não foi possível salvar as alterações.")
            }), resultado.get("status_code", 500)
            
        return jsonify({
            "status": "success",
            "message": "Cessão alterada com sucesso."
        }), 200
        
    except Exception as e:
        
        logging.exception("Erro ao salvar dados!")
        return jsonify({
            "status": "error",
            "message": "Erro ao salvar dados."
        }), 500
        
        
        

@sistema_de_ressarcimentos_blueprint.route("/consultar_cessoes", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_cessoes_page():
    """
    Exibe a listagem de cessões.

    Permite filtragem por:
        - ano
        - mês
        - texto livre

    Também realiza paginação dos resultados.

    Returns:
        HTML: Página de consulta.
    """

    # ==========================================
    # FILTROS RECEBIDOS DO HTML
    # ==========================================

    page = request.args.get("page", 1,type=int)
    filtro_ano = request.args.get("opcao_anos", "0")
    filtro_mes = request.args.get("opcao_meses", "0")
    query = request.args.get("query","").strip()

    # ==========================================
    # BUSCAR ANOS E MESES DISPONÍVEIS
    # ==========================================

    filtros = buscar_filtros_cessoes_service()
    anos = filtros.get("anos", [])
    meses = filtros.get("meses", [])

    # ==========================================
    # BUSCAR CESSÕES
    # ==========================================
    resultado = consultar_cessao_service(
        ano=filtro_ano,
        mes=filtro_mes,
        query=query,
        page=page
    )

    cessoes = resultado["items"]
    total_pages = resultado["total_pages"]

    # ==========================================
    # NÍVEL DE ACESSO DO USUÁRIO
    # ==========================================
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    # ==========================================
    # RENDERIZAR PÁGINA
    # ==========================================
    return render_template("sistema_de_ressarcimentos/consultar_cessao/consultar_cessao.html",
        processos=cessoes,
        total_pages=total_pages,
        page=page,
        anos=anos,
        meses=meses,
        nivel_acesso=nivel_acesso,
        pagina_atual="consultar"
    )
    

@sistema_de_ressarcimentos_blueprint.route("/finalizar/<int:id_cessao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def finalizar_cessao(id_cessao):
    """Finaliza uma cessão existente."""

    try:
        resultado = finalizar_cessao_service(
            id_cessao=id_cessao,
            data_retorno=request.form.get("data_retorno"),
            processo_ato_retorno=request.form.get("processo_ato_retorno"),
            numero_ato_retorno=request.form.get("numero_ato_retorno"),
            ato_retorno=request.form.get("ato_retorno"),
            data_publicacao_retorno=request.form.get("data_publicacao_retorno"),
            tipo_publicacao_retorno=request.form.get("tipo_publicacao_retorno"),
            numero_diario_oficial_retorno=request.form.get("numero_diario_oficial_retorno")
        )

        if resultado.get("status") == "success":
            status_http = 200
        else:
            status_http = 400

        return jsonify(resultado), status_http

    except Exception:
        logging.exception("Erro ao finalizar a cessão %s",id_cessao)

        return jsonify({
            "status": "error",
            "message": "Erro interno ao finalizar a cessão."
        }), 500
    

@sistema_de_ressarcimentos_blueprint.route("/editar_dados_retorno/<int:id_cessao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def editar_modal_finalizar(id_cessao):
    """Atualiza os dados do retorno por meio do modal."""

    try:
        resultado = editar_dados_retorno_front_service(
            id_cessao=id_cessao,
            data_retorno=request.form.get("data_retorno"),
            processo_ato_retorno=request.form.get("processo_ato_retorno"),
            numero_ato_retorno=request.form.get("numero_ato_retorno"),
            ato_retorno=request.form.get("ato_retorno"),
            data_publicacao_retorno=request.form.get("data_publicacao"),
            tipo_publicacao_retorno=request.form.get("tipo_publicacao_retorno"),
            numero_diario_oficial_retorno=request.form.get("numero_diario_oficial_retorno")
        )

        status_http = (200
            if resultado.get("status") == "success"
            else 400
        )

        return jsonify(resultado), status_http

    except Exception:
        logging.exception("Erro na rota de edição do retorno da cessão %s", id_cessao)

        return jsonify({
            "status": "error",
            "message": ("Erro interno ao editar os dados do retorno.")
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
@nivel_acesso_requerido([1, *range(3, 11)])
def calcular_ressarcimentos_page():
    """
    Exibe a página de cálculo de ressarcimentos.

    Inicialmente a tela é carregada sem resultados.

    Returns:
        HTML
    """

    query = request.args.get("query", "")

    # Inicialmente nenhum resultado
    resultado = None

    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    return render_template("sistema_de_ressarcimentos/calcular_ressarcimentos/calcular_ressarcimentos.html",
        query=query,
        resultado=resultado,
        nivel_acesso=nivel_acesso
    )

@sistema_de_ressarcimentos_blueprint.route("/consultar_calculo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def consultar_calculo_ressarcimento_page():
    
    """
    Exibe a página de consulta de cálculos já realizados.

    Returns:
        HTML
    """
    
    return render_template("sistema_de_ressarcimentos/consultar_calculo_ressarcimento/consultar_calculo_ressarcimento.html")


@sistema_de_ressarcimentos_blueprint.route("/nomes_disponiveis", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def nomes_disponiveis():

    ano = request.args.get("ano")
    resultado = nomes_disponiveis_service(ano)

    if not resultado.get("sucesso"):

        return jsonify({
            "erro": resultado.get(
                "erro",
                "Não foi possível carregar os nomes"
            ),
            "dados": []
        }), 500

    return jsonify(resultado["dados"])


@sistema_de_ressarcimentos_blueprint.route("/buscar_nome_cpf", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_nome_cpf_calculo_route():
    
    try:
        
        cpf = request.args.get("cpf")
        ano = request.args.get("ano")
        
        if not cpf:
            return jsonify({"erro": "CPF não informado"}), 400
        
        resultado = nomes_disponiveis_cpf_service(cpf, ano)
        
        if not resultado.get("sucesso"):
            return jsonify({"erro": resultado.get("erro")}), 400
        
        return jsonify(resultado["dados"]), 200
    except Exception as e:
        logging.error(f"Erro ao buscar nome e CPF: {str(e)}")
        return jsonify({"erro": "Erro interno no servidor"}), 500
    

@sistema_de_ressarcimentos_blueprint.route("/atualizar_cessao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def atualizar_dados_front():
    
    """
    Atualiza informações de uma cessão.

    Recebe dados em JSON e encaminha para a API.

    Request Body:
        JSON contendo alterações.

    Returns:
        JSON:
            Dados atualizados.
    """

    data = request.get_json()

    resultado = atualizar_cessao_service(data)

    if resultado["status"] == "error":
        return jsonify({
            "erro": resultado.get("message"),
            "resposta": resultado.get("response") or resultado.get("raw")
        }), resultado.get("status_code", 500)

    return jsonify(resultado["data"]), 200
    

@sistema_de_ressarcimentos_blueprint.route("/calcular_ressarcimentos_rubricas", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def calcular_ressarcimentos_rubricas():
    
    """
    Encaminha solicitação de cálculo de ressarcimento.

    Realiza chamada HTTP para API externa responsável
    pelo processamento dos cálculos.

    Request Body:
        JSON contendo:
            vínculo
            período
            parâmetros

    Returns:
        JSON:
            Dados calculados
    """
    
    try:
        data = request.get_json()
        resultado, status_code = calcular_ressarcimento_servidor(data)
        
        return jsonify(resultado), status_code

    except HTTPError as e:
        return jsonify(e.response.json()), e.response.status_code

    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@sistema_de_ressarcimentos_blueprint.route("/excluir_calculo_mes", methods=["DELETE"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def excluir_calculo_mes():
    """
    Exclui o cálculo de um mês na tela de Calcular, para que seja
    recalculado (folha que chegou depois, cálculo errado, rubrica
    que faltou).
    """
    try:
        data = request.get_json(silent=True) or {}

        resultado, status_http = excluir_calculo_mes_service(
            id_ressarcimento=data.get("id_ressarcimento"),
            cpf=data.get("cpf"),
            vinculo=data.get("vinculo")
        )

        if resultado.get("status") == "success":
            registrar_log(
                "info",
                (
                    "Excluiu o cálculo do mês "
                    f"{resultado.get('mes_ano')} "
                    f"(ressarcimento ID {data.get('id_ressarcimento')}, "
                    f"vínculo {data.get('vinculo')})."
                )
            )

        return jsonify(resultado), status_http

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_ressarcimentos_blueprint.route("/atualizar_dados_ressarcimento", methods=["PATCH"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def atualizar_dados_ressarcimento():
    
    try:
        
        data = request.get_json()
        cpf = data.get("cpf")
        vinculo = data.get("vinculo")
        dados = data.get("dados")
        
        if not cpf:
            return jsonify({"erro": "CPF é obrigatório"}), 400

        if not dados:
            return jsonify({"erro": "Nenhum dado enviado"}), 400
        
        if not dados:
            return jsonify({"erro": "Nenhum dados enviado"}), 400
        
        resultado = atualizar_dados_ressarcimento_service(
            cpf=cpf,
            vinculo=vinculo,
            dados=dados
        )
  
        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"erro": str(e)}), 500

    
    
@sistema_de_ressarcimentos_blueprint.route("/gerar_pdf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def gerar_pdf():
    
    """
    Gera PDF do relatório de ressarcimento.

    Recebe dados do formulário, envia para a camada
    de serviço, gera PDF e devolve para exibição
    em iframe/modal.

    Request Body:
        JSON:
            nome
            cpf
            vínculo
            período
            tipo

    Returns:
        Response:
            application/pdf
    """

    try:
        data = request.get_json()
        resultado = gerar_pdf_service(data)

        if not resultado["sucesso"]:
            return jsonify({
                "erro": resultado.get("erro", "Erro desconhecido"),
                "detalhe": resultado.get("detalhe")
            }), 400

        return Response(
            resultado["pdf"],
            mimetype="application/pdf",
            headers={"Content-Disposition": "inline; filename=relatorio.pdf"}
        )

    except Exception:
        traceback.print_exc()

        return jsonify({"erro": "Erro interno ao gerar PDF"}), 500
    
    
    
@sistema_de_ressarcimentos_blueprint.route("/relatorio_cessoes", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def relatorio_cessoes_excel_page():
    
    """
    Gera pré-visualização de relatório.

    Utilizado para montar uma visualização rápida
    sem persistência no banco.

    Request Body:
        JSON contendo dados do servidor.

    Returns:
        HTML
    """

    resultado = relatorio_cessoes_service()

    if not resultado["sucesso"]:
        return jsonify({"erro": resultado["erro"]}), 500

    return render_template("sistema_de_ressarcimentos/relatorios/relatorio_cessoes/relatorio_cessoes.html",
        grupos=resultado["grupos"],
        retornos=resultado["retornos"]
    )
    
    
@sistema_de_ressarcimentos_blueprint.route("/preview_relatorio", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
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

    return render_template("sistema_de_ressarcimentos/relatorio_cessoes/relatorio_cessoes.html",
        grupos=grupos,
        retornos=retornos
    )


@sistema_de_ressarcimentos_blueprint.route("/menu_relatorio", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def menu_relatorio():
    
    return render_template("/sistema_de_ressarcimentos/relatorios/menu_relatorio.html")

@sistema_de_ressarcimentos_blueprint.route("/relatorio_ressarcimentos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def relatorio_ressarcimentos_page():
    """
    Gera e disponibiliza o relatório de ressarcimentos em PDF.
    """
    try:
        # Busca os dados da API
        servidores = relatorio_ressarcimentos_service()

        if not servidores:
            return ("Nenhum dado encontrado para gerar o relatório.", 404)

        # Gera o PDF
        resultado = gerar_pdf_relatorio_ressarcimentos_service(servidores)

        if not resultado.get("sucesso"):
            logging.error("Erro ao gerar relatório de ressarcimentos: %s", resultado.get("erro"))

            return ("Não foi possível gerar o relatório.",500)

        response = make_response(resultado["pdf"])

        response.headers["Content-Type"] = "application/pdf"

        if request.args.get("download") == "1":
            response.headers["Content-Disposition"] = ("attachment; filename=Relatorio_de_Ressarcimentos.pdf")
            
        else:
            response.headers["Content-Disposition"] = ("inline; filename=Relatorio_de_Ressarcimentos.pdf")

        return response

    except Exception:
        logging.exception("Erro na rota relatorio_ressarcimentos")

        return ("Não foi possível gerar o relatório.", 500)



@sistema_de_ressarcimentos_blueprint.route("/relatorio_requisitados",methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def relatorio_requisitados_page():
    """
    Gera e disponibiliza o relatório de requisitantes em PDF.
    Permite visualizar o documento ou realizar o download.
    """
    try:
        # Busca os servidores requisitados.
        servidores = relatorio_requisitados_service()

        # Gera o PDF utilizando o service existente.
        resultado = gerar_pdf_relatorio_requisitados_service(servidores)

        # Verifica se a geração do PDF foi concluída.
        if not resultado.get("sucesso"):
            logging.error("Erro ao gerar relatório de requisitantes: %s", resultado.get("erro"))
            
            return "Não foi possível gerar o relatório de requisitantes.", 500

        # Prepara a resposta com o PDF.
        response = make_response(resultado["pdf"])
        response.headers["Content-Type"] = "application/pdf"

        # Download quando solicitado pelo modal.
        if request.args.get("download") == "1":
            response.headers["Content-Disposition"] = ("attachment; filename=Relatorio_de_Requisitantes.pdf")
        else:
            # Visualização dentro do modal.
            response.headers["Content-Disposition"] = ("inline; filename=Relatorio_de_Requisitantes.pdf")

        return response

    except Exception:
        logging.exception("Erro na rota relatorio_requisitados")
        return "Não foi possível gerar o relatório de requisitantes.", 500
    


@sistema_de_ressarcimentos_blueprint.route("/disposicao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
# @nivel_acesso_requerido([1, 2])
def servidores_disposicao_page():
    """
    Exibe o dashboard inicial de servidores em disposição
    do Sistema de Ressarcimentos.

    Returns:
        Response: Página HTML do dashboard de disposição.
    """
    try:
        nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

        return render_template("sistema_de_ressarcimentos/servidores_disposicao/servidores_disposicao.html", nivel_acesso=nivel_acesso)

    except Exception:
        current_app.logger.exception(
            "Erro ao carregar o dashboard de servidores em disposição."
        )

        return "Erro interno do servidor.", 500

@sistema_de_ressarcimentos_blueprint.route("/disposicao_prazo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def servidores_disposicao_prazo():

    try:
        
        status = request.args.get("status")
        pesquisa = request.args.get("pesquisa")
        cessionario = request.args.get("cessionario")
        onus = request.args.get("onus")
        ano = request.args.get("ano")
        inicio = request.args.get("inicio")
        comparar = request.args.get("comparar")


        resultado = servidores_disposicao_prazo_service(
            status = status,
            pesquisa = pesquisa,
            cessionario = cessionario,
            onus = onus,
            ano = ano,
            inicio = inicio,
            comparar = comparar,
        )

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500
    
    
@sistema_de_ressarcimentos_blueprint.route("/exportar_excel", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def exportar_excel_servidores():
    try:
        
        status = request.args.get("status")
        pesquisa = request.args.get("pesquisa")
        cessionario = request.args.get("cessionario")
        onus = request.args.get("onus")
        ano = request.args.get("ano")
        inicio = request.args.get("inicio")

        resultado = exportar_servidores_excel_service(
            status=status,
            pesquisa=pesquisa,
            cessionario=cessionario,
            onus=onus,
            ano=ano,
            inicio=inicio
        )
        
        return resultado
    
    except Exception as e:
        return jsonify({
            "sucesso": False, 
            "erro": str(e)}), 500
        
        
@sistema_de_ressarcimentos_blueprint.route("/relatorio_anual", methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def relatorio_anual_page():
    
    """
    Exibe a página de cálculo de ressarcimentos.

    Inicialmente a tela é carregada sem resultados.

    Returns:
        HTML
    """
    
    query = request.args.get('query', '')

    # Inicialmente nenhum resultado
    resultado = None

    return render_template("sistema_de_ressarcimentos/relatorios/relatorio_anual/relatorio_anual.html", query=query, resultado=resultado)


@sistema_de_ressarcimentos_blueprint.route("/servidores_ressarcidos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def servidores_ressarcidos_page():
    """
    Exibe a página de acompanhamento dos ressarcimentos.

    Inicialmente, a tela é carregada sem resultados.
    """

    query = request.args.get("query", "")

    # Recupera o nível de acesso do usuário atual.
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Ressarcimentos")

    # Inicialmente, nenhum resultado é exibido.
    resultado = None

    return render_template("sistema_de_ressarcimentos/servidores_ressarcidos/servidores_ressarcidos.html",
        query=query,
        resultado=resultado,
        nivel_acesso=nivel_acesso
    )

@sistema_de_ressarcimentos_blueprint.route("/buscar_servidores_ressarcidos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuario")
def buscar_servidores_ressarcidos_route():
    try:
        ano = request.args.get("ano", "").strip()
        situacao = request.args.get("situacao", "").strip()
        pesquisa = request.args.get("pesquisa", "").strip()
        tipo_cessao = request.args.get("tipo_cessao", "").strip()

        resultado = buscar_servidores_ressarcidos_service(
            ano=ano,
            pesquisa=pesquisa,
            situacao=situacao,
            tipo_cessao=tipo_cessao
        )

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({
            "erro": str(e)
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/exportar_servidores_ressarcidos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def exportar_servidores_ressarcidos_route():
    """
    Botão "Exportar" do Acompanhamento de Ressarcimentos:
    baixa o Excel com os mesmos filtros da tela.
    """
    ano = request.args.get("ano", "").strip()
    situacao = request.args.get("situacao", "").strip()
    pesquisa = request.args.get("pesquisa", "").strip()
    tipo_cessao = request.args.get("tipo_cessao", "").strip()

    return exportar_servidores_ressarcidos_excel_service(
        ano=ano,
        situacao=situacao,
        pesquisa=pesquisa,
        tipo_cessao=tipo_cessao
    )


@sistema_de_ressarcimentos_blueprint.route("/planilha_anual", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def planilha_anual_page():
    """
    Exibe a Planilha Anual de Ressarcimentos.

    A tela abre vazia: os valores são buscados pelo JavaScript.
    """

    return render_template("sistema_de_ressarcimentos/relatorios/planilha_anual/planilha_anual.html")


@sistema_de_ressarcimentos_blueprint.route("/buscar_planilha_anual", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def buscar_planilha_anual_route():
    """
    Valor mensal de cada servidor com ressarcimento no ano (ou no mês)
    escolhido, com os totais.
    """
    try:
        ano = request.args.get("ano", "").strip()
        mes = request.args.get("mes", "").strip()
        tipo_cessao = request.args.get("tipo_cessao", "").strip()

        resultado = buscar_planilha_anual_service(
            ano=ano,
            mes=mes,
            tipo_cessao=tipo_cessao
        )

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({
            "sucesso": False,
            "erro": str(e)
        }), 500


@sistema_de_ressarcimentos_blueprint.route("/exportar_planilha_anual", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Ressarcimentos", descricao_nivel_minimo="Usuário")
def exportar_planilha_anual_route():
    """
    Botão "Exportar Excel" da Planilha Anual: baixa o Excel com o ano,
    o mês, o tipo de cessão e os servidores escolhidos na tela.
    """
    ano = request.args.get("ano", "").strip()
    mes = request.args.get("mes", "").strip()
    tipo_cessao = request.args.get("tipo_cessao", "").strip()
    servidores = request.args.get("servidores", "").strip()

    return exportar_planilha_anual_excel_service(
        ano=ano,
        mes=mes,
        tipo_cessao=tipo_cessao,
        servidores=servidores
    )


# PRECISO VER ESSE AQUI PRA SABER SE EXCLUIO ELE OU NÃO
@sistema_de_ressarcimentos_blueprint.route("/planilha_ressarcimentos_page", methods=['GET'])
@login_requerido()
def planilha_ressarcimentos_page():
    
    try:
    
        resultado = planilha_ressarcimentos_service(request.args)

        if not resultado["sucesso"]:
            return resultado["erro"], 500

        response = make_response(resultado["pdf"])

        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = ("inline; filename=Planilha_Ressarcimentos.pdf")

        return response
    
    except Exception as e:
        logging.exception("Erro ao gerar planilha de ressarcimentos")
        return str(e), 500



@sistema_de_ressarcimentos_blueprint.route("/salvar_vinculo", methods=["POST"])
@login_requerido()
def salvar_vinculo_route():
    """
    Recebe os vínculos informados no front-end
    e encaminha os dados para o service.
    """
    try:
        data = request.get_json(silent=True) or {}
        vinculos = data.get("vinculos", [])

        if not isinstance(vinculos, list) or not vinculos:
            return {
                "success": False,
                "message": "Informe pelo menos um vínculo para salvar."
            }, 400

        resultado = salvar_vinculo_service(vinculos)

        return resultado

    except Exception as e:
        print(f"Erro ao salvar vínculo na rota do front: {e}")

        return {
            "success": False,
            "message": "Não foi possível processar a solicitação."
        }, 500

# @sistema_de_ressarcimentos_blueprint.route("/salvar_vinculo", methods=['POST'])
# @login_requerido()
# def salvar_vinculo_route():
    
#     try:
    
#         data = request.get_json()
        
#         vinculos = data.get("vinculos", [])
#         print(vinculos)
        
#         resultado = salvar_vinculo_service(vinculos)
        
#         return resultado
#     except Exception as e:
#         return{
#             "success": False,
#             "messagem":Exception
#         }
