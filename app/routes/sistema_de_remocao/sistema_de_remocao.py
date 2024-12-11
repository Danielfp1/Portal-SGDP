from flask import Blueprint, render_template
from flask_login import login_required
from app.config.acessos import acesso_requerido


sistema_de_remocao_blueprint = Blueprint('sistema_remocao',__name__) # Criação da rota usando Blueprint para facilitar o caminho até aqui

@sistema_de_remocao_blueprint.route("/") # Fazendo a primeira rota -> rota padrão
@login_required
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Desenvolvedor")
def home():
    return render_template('sistema_de_remocao/home/home.html')