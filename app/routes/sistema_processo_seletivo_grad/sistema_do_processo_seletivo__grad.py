# Imports padrões
import os
from datetime import datetime

# Imports de terceiros
from flask import Blueprint, request
from flask import jsonify
from flask import render_template

# Imports locais
from app.utils.acessos_utils import acesso_requerido
from app.utils.acessos_utils import login_requerido
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao
from app.services.sistema_processo_seletivo_grad.filtragrem import get_servidores

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_do_processo_seletivo__grad = Blueprint('sistema_do_processo_seletivo__grad', __name__)


@sistema_do_processo_seletivo__grad.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema do Processo Seletivo - GRAD", descricao_nivel_minimo="Desenvolvedor")
def home_default():
    return home(1)

@sistema_do_processo_seletivo__grad.route('/home/<int:filtro>', methods=['GET', 'POST'])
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
        strfiltro = 'Falha ao buscar documento'
    elif filtro == 7:
        strfiltro = 'Falha ao anexar documento'
    elif filtro == 8:
        strfiltro = 'Falha ao inserir vínculos'

    page = request.args.get('page', 1, type=int)  # Número da página
    pesquisa = request.args.get('pesquisa', None)
    per_page = 15  # Itens por página

    # Obtenção dos dados filtrados
    data = get_servidores(strfiltro, pesquisa)
    total = len(data)
    # Paginação
    start = (page - 1) * per_page
    end = start + per_page
    paginated_data = data[start:end]

    # Total de páginas
    total_pages = (len(data) + per_page - 1) // per_page

    # Renderiza a página HTML com os dados
    return render_template('home.html', data=paginated_data, total=total, page=page, total_pages=total_pages, filtro=filtro)