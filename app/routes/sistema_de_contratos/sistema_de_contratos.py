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
from app.services.sistema_de_inclusao.sei_gerar_processo_via_API import criar_processo_com_oficio
from app.config.db import db
from app.services.sistema_de_inclusao.sistema_de_inclusao import buscar_dados_pessoais
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato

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

@sistema_de_contratos_blueprint.route('/controle_vagas', methods=['GET'])
@login_requerido()
@acesso_requerido('Sistema de Contratos', descricao_nivel_minimo="Usuário")
def controle_vagas_page():
    page = request.args.get("page", 1, int)
    cargo_id = request.args.get("cargo_id", type=int)

    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato

    cargo_ids_subquery = (
        QuantitativoCargoContrato.query
        .filter_by(extinto=False)
        .with_entities(QuantitativoCargoContrato.cargo_id)
        .distinct()
        .subquery()
    )

    cargos = (
        Cargo.query
        .filter(Cargo.id.in_(cargo_ids_subquery))
        .order_by(Cargo.descricao)
        .all()
    )

    vagas = []
    pages = 0

    # if cargo_id:

    #     quantitativos_ids = (
    #         QuantitativoCargoContrato.query
    #         .filter_by(extinto=False)
    #         .filter_by(cargo_id=cargo_id)
    #         .with_entities(QuantitativoCargoContrato.id)
    #         .subquery()
    #     )

    #     # 3) Buscar vagas ligadas a esses quantitativos
    #     query_vagas = (
    #         VagaContrato.query
    #         .filter(VagaContrato.quantitativo_id.in_(quantitativos_ids))
    #         .order_by(VagaContrato.unidade_id)
    #     )

    #     paginated = query_vagas.paginate(page=page, per_page=20)
    #     pages = paginated.pages

    #     # 4) Montar uma lista serializável com status (disponível / ocupada / extinta)
    #     for vaga in paginated.items:
    #         ocupacoes = sorted(
    #             vaga.controle_vaga,
    #             key=lambda oc: oc.data_inicio or oc.criado_em,
    #             reverse=True
    #         )
    #         ocupacao_atual = next((oc for oc in ocupacoes if oc.data_fim is None), None)

    #         if vaga.extinta:
    #             status = "Extinta"
    #         elif ocupacao_atual:
    #             status = "Ocupada"
    #         else:
    #             status = "Disponível"

    #         vagas.append({
    #             "id": vaga.id,
    #             "unidade": vaga.unidade.to_dict() if vaga.unidade else None,
    #             "coordenacao": vaga.coordenacao_regional.to_dict() if vaga.coordenacao_regional else None,
    #             "status": status,
    #             "ocupacao_atual": {
    #                 "contrato_id": ocupacao_atual.contrato_id,
    #                 "data_inicio": ocupacao_atual.data_inicio,
    #                 "data_fim": ocupacao_atual.data_fim,
    #             } if ocupacao_atual else None,
    #         })

    return render_template(
        "sistema_de_contratos/controle_vagas/controle_vagas.html",
        cargos=cargos,
        cargo_id=cargo_id,
        vagas=vagas,
        page=page,
        pages=pages,
    )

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