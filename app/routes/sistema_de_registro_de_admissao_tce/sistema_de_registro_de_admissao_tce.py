# Imports padrões
import os
from datetime import datetime

# Imports de terceiros
from flask import Blueprint, request
from flask import jsonify
from flask import render_template
from flask import redirect, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido
from app.utils.acessos_utils import login_requerido
from app.config.requests import requests_session
###############################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_registro_de_admissao_tce_blueprint = Blueprint('sistema_de_registro_de_admissao_tce', __name__)


@sistema_de_registro_de_admissao_tce_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Registro de Admissão TCE", descricao_nivel_minimo="Desenvolvedor")
def home_default():
    return redirect(url_for('sistema_de_registro_de_admissao_tce.home', filtro=1))

@sistema_de_registro_de_admissao_tce_blueprint.route('/<int:filtro>', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Registro de Admissão TCE", descricao_nivel_minimo="Desenvolvedor")
def home(filtro):
    if filtro == 1:
        strfiltro = 'Todos'
    elif filtro == 2:
        strfiltro = 'Fichas enviadas'
    elif filtro == 3:  
        strfiltro = 'Vínculos inseridos'
    elif filtro == 4:
        strfiltro = 'Documetos anexados'
    elif filtro == 5:
        strfiltro = 'Documentos buscados'
    elif filtro == 6:
        strfiltro = 'Iniciar Processo'
    elif filtro == 7:
        strfiltro = 'Falha ao buscar documento'
    elif filtro == 8:
        strfiltro = 'Falha ao anexar documento'
    elif filtro == 9:
        strfiltro = 'Falha ao inserir vínculos'

    page = request.args.get('page', 1, type=int)  # Número da página
    pesquisa = request.args.get('pesquisa', None)
    per_page = 15  # Itens por página

    try:
        response = requests_session.get(f"{os.getenv("API_BASE_URL")}/api/crud/RegistroAdmissaoTCE")
        response.raise_for_status()
        data = response.json()
    except:
        return render_template('ERRO: Falha no processamento de dados.')
    total = len(data['records'])
    # Paginação
    start = (page - 1) * per_page
    end = start + per_page
    paginated_data = data['records'][start:end]

    # Total de páginas
    total_pages = (len(data['records']) + per_page - 1) // per_page

    # Renderiza a página HTML com os dados
    return render_template('sistema_de_registro_de_admissao_tce/home.html', data=paginated_data, total=total, page=page, total_pages=total_pages, filtro=filtro)