# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import date,datetime
# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.scripts.monitoramento_fcs.bots.processar_ocorrencias import processar_lote
from app.scripts.sistema_de_fcs.extrair_dados_base import extrair_dados_excel, dividir_em_lotes
from ...services.sistema_de_fcs.atualizar_tabelas_service import atualizar_tipadas
# from .forms.calculos_gratificacoes_page_forms import Arquivo_base_TI
from ...services.sistema_de_fcs.calculos_gratificacoes_service import gerar_layout_pagamento
from ...forms.sistema_de_progressao_promove.calcular_progressao_page import Calcular_progressao_form

from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_promove_blueprint= Blueprint('sistema_de_progressao_promove', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_progressao_promove_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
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

@sistema_de_progressao_promove_blueprint.route("/calcular_progressao_page")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Promove", descricao_nivel_minimo="Desenvolvedor")
def calcular_progressao():
    """
    #
    """
    form_calcular_progressao = Calcular_progressao_form()

    dt_inicio_afastamento = "04/05/2026"
    dt_fim_afastamento = "04/05/2026"
    total_dias_afastamento = "18"
    tipo_afastamento = "Faltas"
    status_afastamento = True

    dt_aperfeicoamento = "05/05/2026"
    ch_aperfeicoamento = "120"
    tipo_aperfeicoamento = "Computação e Tecnologias da Informação e Comunicação (TIC)"
    status_aperfeicoamento = False

    dt_titulacao = "05/05/2026"
    tipo_titulacao = "Especialização"
    status_titulacao = True

    simbolo_cargo_comissao = "AEE"
    dt_inicio_cargo_comissao = "05/05/2026"
    dt_fim_cargo_comissao = "05/05/2026"
    status_cargo_comissao = True


    # Renderiza a página
    return render_template("sistema_de_progressao_promove/calcular_progressao_page.html",
                           hide_btn_voltar=True,
                           form_calcular_progressao=form_calcular_progressao,
                           dt_inicio=dt_inicio_afastamento,
                           dt_fim=dt_fim_afastamento,
                           total_dias=total_dias_afastamento,
                           tipo_afastamento=tipo_afastamento,
                           status_afastamento=status_afastamento,
                           dt_aperfeicoamento=dt_aperfeicoamento,
                           ch_aperfeicoamento=ch_aperfeicoamento,
                           tipo_aperfeicoamento=tipo_aperfeicoamento,
                           status_aperfeicoamento=status_aperfeicoamento,
                           dt_titulacao=dt_titulacao,
                           tipo_titulacao=tipo_titulacao,
                           status_titulacao=status_titulacao,
                           simbolo_cargo_comissao=simbolo_cargo_comissao,
                           dt_inicio_cargo_comissao=dt_inicio_cargo_comissao,
                           dt_fim_cargo_comissao=dt_fim_cargo_comissao,
                           status_cargo_comissao=status_cargo_comissao
                        )