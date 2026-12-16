from flask import Blueprint
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template

from ...services.sistema_de_licencas_aprimoramento.monitoramento_licencas_services import read_servidores_aprimoramento_service

sistema_de_licencas_aprimoramento_blueprint = Blueprint('sistema_de_licencas_aprimoramento', __name__)



# @sistema_de_licencas_aprimoramento_blueprint.route("/")
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Licença Aprimoramento", descricao_nivel_minimo="Usuário")
# def home_page():
    # pass


@sistema_de_licencas_aprimoramento_blueprint.route("/monitoramento_licencas", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licenças de Aprimoramento", descricao_nivel_minimo="Usuário")
def monitoramento_licencas():
    if request.method == "GET":
        request_data = request.args
        page = request_data.get("page", 1)
        query_filtros = request_data.get("filtro_query")

        lista_servidores_aprimoramento = read_servidores_aprimoramento_service(page=page, query_filtros=query_filtros)
        if lista_servidores_aprimoramento.get("status") != "success":
            flash(message=lista_servidores_aprimoramento.get("message"), category="error")
        lista_servidores_aprimoramento = {} if lista_servidores_aprimoramento.get("status") != "success" else lista_servidores_aprimoramento.get("data")

        return render_template("sistema_de_licencas_aprimoramento/monitoramento_licencas/monitoramento_licencas.html",
                            lista_servidores_aprimoramento=lista_servidores_aprimoramento,
                            page_title="Monitoramento de Licenças de Aprimoramento")
