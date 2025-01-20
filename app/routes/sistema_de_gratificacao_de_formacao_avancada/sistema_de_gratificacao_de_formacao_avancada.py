# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask import Blueprint, render_template, jsonify

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_gratificacao_de_formacao_avancada_blueprint = Blueprint('sistema_de_gratificacao_de_formacao_avancada', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def menu():
    """
    Página inicial do sistema de gratificação formação avançada.
    """

    # Busca o nivel de acesso do usuário
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Gratificação de Formação Avançada")

    return render_template("sistema_de_gratificacao_de_formacao_avancada/menu/menu.html", nivel_acesso=nivel_acesso)

@sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/consultar_processos")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
def consultar_processos_page():
    """
    Página de cadastrar processos.
    """

    return render_template("sistema_de_gratificacao_de_formacao_avancada/consultar_processos/consultar_processos.html")

# @sistema_de_gratificacao_de_formacao_avancada_blueprint.route("/buscar_dados_servidor/<string:cpf>")
# @login_requerido
# @acesso_requerido(sistema="Sistema de Gratificação de Formação Avançada", descricao_nivel_minimo="Usuário")
# def buscar_dados_servidor(cpf):
#     """
#     Busca os dados do servidor pelo CPF.
#     """

#     return jsonify({"nome": "Samuel Alexandre Costa Marques", "vinculos": "123456", "cargo": "Desenvolvedor de software", "lotacao": "Superintendência de Gestão e Desenvolvimento de Pessoas", "funcao": "Apoio Administrativo"})