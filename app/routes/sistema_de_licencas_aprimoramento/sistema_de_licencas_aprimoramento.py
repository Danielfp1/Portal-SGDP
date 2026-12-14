from flask import Blueprint
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template

sistema_de_licencas_aprimoramento_blueprint = Blueprint('sistema_de_licencas_aprimoramento', __name__)



@sistema_de_licencas_aprimoramento_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Aprimoramento", descricao_nivel_minimo="Usuário")
def home_page():
    pass


@sistema_de_licencas_aprimoramento_blueprint.route("/licencas_aprimoramento", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licenças Aprimoramento", descricao_nivel_minimo="Usuário")
def licencas_aprimoramento():
    return render_template("sistema_de_licencas_aprimoramento/sistema_de_licencas_aprimoramento/licencas_aprimoramento.html")