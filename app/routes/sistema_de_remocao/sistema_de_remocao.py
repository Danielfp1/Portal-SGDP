from flask import Blueprint, render_template
from app.utils.acessos_utils import acesso_requerido
from app.utils.acessos_utils import login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario


sistema_de_remocao_blueprint = Blueprint('sistema_de_remocao',__name__) # Criação da rota usando Blueprint para facilitar o caminho até aqui

@sistema_de_remocao_blueprint.route("/") # Fazendo a primeira rota -> rota padrão
@login_requerido()
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Analista")
def home_page():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Remoção")
    return render_template('sistema_de_remocao/home/home.html', nivel_acesso = nivel_acesso)

@sistema_de_remocao_blueprint.route("/cadastro") # Rota cadastro remocoes
@login_requerido()
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Analista")
def cadastro_page():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Remoção")
    return render_template('sistema_de_remocao/cadastro/cadastro.html', nivel_acesso = nivel_acesso)

@sistema_de_remocao_blueprint.route("/gemos") # Rota analise GEMOS
@login_requerido()
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Analista 2")
def analise_gemos_page():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Remoção")
    return render_template('sistema_de_remocao/home/home.html', nivel_acesso = nivel_acesso)

@sistema_de_remocao_blueprint.route("/sgdp") # Rota analise SGDP
@login_requerido()
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Analista 3")
def analise_sgdp_page():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Remoção")
    return render_template('sistema_de_remocao/home/home.html', nivel_acesso = nivel_acesso)

@sistema_de_remocao_blueprint.route("/consulta") # Rota consultar cadastros
@login_requerido()
@acesso_requerido(sistema="Sistema de Remoção", descricao_nivel_minimo="Analista")
def consulta_cadastro_page():
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Remoção")
    return render_template('sistema_de_remocao/home/home.html', nivel_acesso = nivel_acesso)

