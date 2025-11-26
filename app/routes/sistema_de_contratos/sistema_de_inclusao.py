# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from sqlalchemy import or_
from app.config.db import db
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao
from app.models.base.Municipio import Municipio
from app.services.sistema_de_contratos.sistema_de_inclusao.sistema_de_inclusao import buscar_unidades_por_municipio_service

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
    status = request.args.get("status", default="", type=str)
    query = request.args.get("query", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    pages = 0

    try:

        return render_template("sistema_de_contratos/sistema_de_inclusao/consultar_contratos/consultar_contratos.html", 
                                status = status,
                                query = query,
                                page = page,
                                mes = mes,
                                ano = ano,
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
            # Busca a coordenação regional id
            coordenacao_regional_id = session["modulacao"]['unidade']['coordenacao_regional_id']
            coordenacao_regional_id = 4

            # Busca os cargos, municipios e funções da página
            municipios = db.session.query(Municipio.id, Municipio.nome).filter(Municipio.coordenacao_regional_id == coordenacao_regional_id).all()
            
            cargos = db.session.query(Cargo.id, Cargo.descricao)\
                .join(QuantitativoCargoContrato, QuantitativoCargoContrato.cargo_id == Cargo.id)\
                .join(VagaContrato, VagaContrato.quantitativo_id == QuantitativoCargoContrato.id)\
                .outerjoin(ControleVagaContrato, (ControleVagaContrato.vaga_id == VagaContrato.id) & (ControleVagaContrato.data_fim.is_(None)))\
                .filter(
                    ControleVagaContrato.id.is_(None),
                    or_(QuantitativoCargoContrato.observacao.contains('%CRE%'), QuantitativoCargoContrato.observacao.contains(r'%ESCOLA%')),
                ).group_by(Cargo.id, Cargo.descricao).all()
                # ~Cargo.descricao.contains('Professor')
            
            funcoes = db.session.query(Funcao.id, Funcao.descricao).filter(Funcao.classificacao == 'Administrativo').all()
                
            # Renderiza a página de cadastro
            return render_template("sistema_de_contratos/sistema_de_inclusao/cadastro_contrato_emergencial/cadastro_contrato_emergencial.html", hide_btn_voltar=True, municipios=municipios, cargos=cargos, funcoes=funcoes)
        
        except Exception as e:
            flash(str(e), 'error')
            redirect(url_for('sistema_de_contratos_inclusao.home_page'))
    try:
        # Busca os valores que foram inseridos nos inputs
        unidade_id = request.form.get("inputMdl")
        funcao_id = request.form.get("inputCodFuncao")
        cargo_id = request.form.get("inputCodCargo")
        observacao = request.form.get("textareaObs")

        # Faz a requisição para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_contratos_inclusao/incluir_contrato_emergencial', headers={"Content-Type": "application/json"}, json={
            "unidade_id": unidade_id,
            "funcao_id": funcao_id,
            "cargo_id": cargo_id,
            "observacao": observacao
        })

        # Armazena o json dentro de uma variável
        data = response.json()

        # Verifica se deu erro
        if data['status'] == 'error':
            flash(data['message'], data['status']) # Manda um mensagem de feedback

            return redirect(url_for("sistema_de_contratos_inclusao.contrato_emergencial_page"))
        
        flash(data['message'], data['status']) # Manda um mensagem de feedback

        return redirect(url_for("sistema_de_contratos_inclusao.contrato_emergencial_page"))
    
    except Exception as e:
        # Indica o erro através de um flash
        flash(str(e), "error")

        return redirect(url_for("sistema_de_contratos_inclusao.home_page"))
    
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