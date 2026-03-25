# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os
from flask import Blueprint, flash, redirect, request, send_from_directory, session, url_for, render_template, jsonify
from sqlalchemy import or_

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.config.db import db
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.base.Cargo import Cargo

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_contratos_blueprint = Blueprint('sistema_de_contratos', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_contratos_blueprint.route('/')
@login_requerido()
@acesso_requerido('Sistema de Contratos', descricao_nivel_minimo="Usuário")
def home_page():
    """
    Página inicial do sistema de contratos.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Contratos")

    return render_template("sistema_de_contratos/home/home.html", nivel_acesso=nivel_acesso, hide_btn_voltar=True)

@sistema_de_contratos_blueprint.route('/controle_vagas')
@login_requerido()
@acesso_requerido('Sistema de Contratos', descricao_nivel_minimo="Usuário")
def controle_vagas_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """
    
    # Busca os dados da página
    page = request.args.get("page", 1, int)
    query = request.args.get("query", None, str)

    # Dados de desenvolvimento
    quantitativos = QuantitativoCargoContrato.query\
        .join(Cargo, Cargo.id == QuantitativoCargoContrato.cargo_id)\
        .join(VagaContrato, VagaContrato.quantitativo_id == QuantitativoCargoContrato.id)\
        .join(ControleVagaContrato, ControleVagaContrato.vaga_id == VagaContrato.id)\
        .order_by(QuantitativoCargoContrato.cargo_id)
    
    # Filtra de acordo com a query do usuário
    if query:
        quantitativos = quantitativos.filter(or_(Cargo.id.ilike(f"%{query}%"),Cargo.descricao.ilike(f"%{query}%")))

    # Busca e serializa os dados
    quantitativos = quantitativos.paginate(page=page, per_page=15)
    quantitativos_serializable = [{
            **quantitativo.to_dict(), 
            "cargo": {
                **quantitativo.cargo.to_dict(),
                "cargo_grupo": {**quantitativo.cargo.cargo_grupo.to_dict()}
            }
        } for quantitativo in quantitativos]


    return render_template("sistema_de_contratos/controle_vagas/controle_vagas.html", voltar_href=url_for('sistema_de_inclusao.home_page'), 
                           quantitativos=quantitativos_serializable,
                           page=page,
                           pages=quantitativos.pages,
                           query=query)

@sistema_de_contratos_blueprint.route('/inclusao_contratos')
@login_requerido()
@acesso_requerido('Sistema de Contratos', descricao_nivel_minimo="Usuário")
def inclusao_page():
    """
    Rota para a página inicial do sistema de inclusão.

    - / (GET) - Rota para a página inicial do sistema de inclusão.

    Returns:
        render_template: Template HTML da página inicial do sistema de inclusão.
    """
    


    return render_template("sistema_de_contratos/controle_vagas/controle_vagas.html", voltar_href=url_for('sistema_de_contratos.home_page'))