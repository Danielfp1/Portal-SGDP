# Imports padrões
import os
from datetime import datetime

# Imports de terceiros
from flask import Blueprint, request
from flask import jsonify
from flask import render_template
from flask_login import login_required

# Imports locais
from app.config.acessos import acesso_requerido
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_do_processo_seletivo__grad = Blueprint('sistema_do_processo_seletivo__grad', __name__)


@sistema_do_processo_seletivo__grad.route("/")
@login_required
@acesso_requerido(sistema="Sistema do Processo Seletivo - GRAD", nivel_minimo="Desenvolvedor")
def home():
    pass