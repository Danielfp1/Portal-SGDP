# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os
from datetime import datetime
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.services.sistema_de_contratos.sistema_de_inclusao.sistema_de_inclusao import (
    buscar_unidades_por_municipio_service, 
    carregar_dados_contrato_emergencial_page,
    criar_solicitacao_contrato_emergencial,
    buscar_solicitacoes_contratos
) 

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_contratos_inclusao_blueprint = Blueprint('sistema_de_contratos_inclusao', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_contratos_inclusao_blueprint.route('/')
@login_requerido()
@acesso_requerido('Sistema de Inclusão', 'Usuário')
def home_page():
    """
    Renderiza a página inicial do sistema de inclusão
    """

    # Busca o nível de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Inclusão")

    return render_template("sistema_de_contratos/sistema_de_inclusao/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)

@sistema_de_contratos_inclusao_blueprint.route('/consultar_contratos', methods=['GET'])
@login_requerido()
@acesso_requerido('Sistema de Inclusão', 'Usuário')
def consultar_contratos_page():
    """
    Renderiza a página de consultas de contratos
    """

    # Busca os argumentos e guarda em variáveis
    mes = request.args.get("mes", default=11, type=int)
    ano = request.args.get("ano", default=2025, type=int)
    regional = request.args.get("regional", default=None, type=str)
    query = request.args.get("query", default=None, type=str)
    metodo_contrato = request.args.get("metodo_contratacao", default="", type=str)
    page = request.args.get("page", default=1, type=int)
    pages = 0

    try:

        return render_template("sistema_de_contratos/sistema_de_inclusao/consultar_contratos/consultar_contratos.html", 
                                regional = regional,
                                query = query,
                                page = page,
                                pages = pages
                            )
    except Exception as e:
        # Indica o erro através de um flash
        flash(str(e), "error")

        return redirect(url_for("sistema_de_contratos.home_page"))
    
    
@sistema_de_contratos_inclusao_blueprint.route('/cadastro_contrato_emergencial', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido('Sistema de Inclusão', 'Usuário')
def cadastrar_contrato_emergencial_page():
    """
    Renderiza a página de cadastro de contratos emergenciais
    """
    if request.method == "GET":
        try:
            # Carrega os dados exibidos na página
            dados = carregar_dados_contrato_emergencial_page()

            # Verifica se a requisição foi bem sucedida
            if dados['status'] == "error":
                flash(dados['message'], 'error')
                logging.error(f"Não foi possível carregar os dados da página de contrato emergencial - traceback: {str(e)}")
                return redirect(url_for('sistema_de_contratos_inclusao.home_page'))

            # Renderiza a página de cadastro
            return render_template("sistema_de_contratos/sistema_de_inclusao/cadastro_contrato_emergencial/cadastro_contrato_emergencial.html", hide_btn_voltar=True, dados=dados)
        
        except Exception as e:
            flash(f'Erro na rota de contrato emergencial page - traceback: {str(e)}', 'error')
            return redirect(url_for('sistema_de_contratos_inclusao.home_page'))
    try:
        # Busca os valores que foram inseridos nos inputs
        unidade_id = request.form.get("inputMdl")
        funcao_id = request.form.get("inputCodFuncao")
        cargo_id = request.form.get("inputCodCargo")
        ch_vencimento = request.form.get("selectChMensal")
        observacao = request.form.get("textareaObs")

        # Executa o serviço de criar um registro de contrato
        resposta = criar_solicitacao_contrato_emergencial(unidade_id, funcao_id, cargo_id, ch_vencimento, observacao)
        
        flash(resposta['message'], resposta['status']) # Manda um mensagem de feedback

        return redirect(url_for("sistema_de_contratos_inclusao.cadastrar_contrato_emergencial_page"))
    
    except Exception as e:
        # Indica o erro através de um flash
        flash(str(e), "error")
        logging.error(f"Não foi possível criar uma solicitação de contrato - traceback: {str(e)}")
        return redirect(url_for("sistema_de_contratos_inclusao.cadastrar_contrato_emergencial_page"))
    
@sistema_de_contratos_inclusao_blueprint.route("/unidades_por_municipio", methods=['POST'])
@login_requerido()
@acesso_requerido("Sistema de Inclusão", "Usuário")
def buscar_unidades_por_municipio():
    """
    Função utilizada para buscar as unidades dentro daquele município

    Returns: 
        - JSON.
    """
    # Busca o id na requisição
    municipio_id = request.json.get('municipio_id')

    # Executa o serviço
    data = buscar_unidades_por_municipio_service(municipio_id)

    return data

@sistema_de_contratos_inclusao_blueprint.route('/analisar_solicitacoes', methods=['GET'])
@login_requerido()
@acesso_requerido('Sistema de Inclusão', 'Usuário 2')
def analisar_solicitacoes_page():
    """
    Função usada para renderizar a página de análise da GEMORF
    """

    try:
        # Busca os argumentos e guarda em variáveis
        tipo_contrato = request.args.get("tipo_contrato", default="", type=str)
        regional = request.args.get("regional", default=0, type=int)
        query = request.args.get("query", default=None, type=str)
        page = request.args.get("page", default=1, type=int)
        pages = 0

        # Busca os contratos a serem analisado
        response = buscar_solicitacoes_contratos(tipo_contrato, regional, query, page)

        # Verifica se deu erro
        if (response['status'] == "error"):
            flash(response['message'], response['status'])
            logging.error(f"Não foi possível buscar as solicitações á serem analisadas.")
            return redirect(url_for('sistema_de_contratos_inclusao.home_page'))
        
        # Pega somente os dados
        solicitacoes = response['solicitacoes']

        return render_template("sistema_de_contratos/sistema_de_inclusao/analisar_solicitacoes/analisar_solicitacoes.html", 
                                solicitacoes=solicitacoes,
                                regional=regional,
                                tipo_contrato=tipo_contrato,
                                query = query,
                                page = page,
                                pages = pages)
    except Exception as e:
        flash(str(e), "error")

        return redirect(url_for("sistema_de_contratos_inclusao.home_page"))