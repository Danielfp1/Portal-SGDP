# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime
import unicodedata
from holidays import Brazil
import json
import locale
import ast
from pathlib import Path
import io

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_relatorio_de_faltas.sistema_de_relatorio_de_faltas import (
    atualiza_tabela_service,
    obter_dados_dashboard_faltas
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_relatorio_de_faltas_blueprint = Blueprint("sistema_de_relatorio_de_faltas", __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_relatorio_de_faltas_blueprint.route("/", methods=["GET"])
@login_requerido()
def dashboard_faltas():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Relatório de Faltas")

    if nivel_acesso < 3:
        dados_bi = obter_dados_dashboard_faltas(coordencao_id=session['modulacao']['unidade']['coordenacao_regional']['id'])
    else:
        dados_bi = obter_dados_dashboard_faltas()
    
    return render_template("sistema_de_relatorio_de_faltas/dashboard/dashboard_faltas.html", dados=dados_bi)