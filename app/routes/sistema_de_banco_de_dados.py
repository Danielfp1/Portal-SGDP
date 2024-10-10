from flask import Blueprint, render_template
from flask_login import login_required

from app.config.acessos import acesso_requerido

sistema_de_banco_de_dados = Blueprint('sistema_de_banco_de_dados', __name__)

@sistema_de_banco_de_dados.route("/")
@login_required
@acesso_requerido(sistema="Banco de dados", nivel_minimo="Administrador")
def home():
    return render_template("sistema_de_banco_de_dados/home.html")