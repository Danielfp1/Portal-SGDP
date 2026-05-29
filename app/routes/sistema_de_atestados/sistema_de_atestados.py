# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date
import datetime
import calendar

# Imports de terceiros
from flask import Blueprint, flash, jsonify, make_response, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.sistema_de_atestados import (
    buscar_encaminhamento_excecao,
    buscar_unidades,
    cadastrar_encaminhamento_excecao,
    editar_encaminhamento_excecao,
    deletar_encaminhamento_excecao
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atestados_blueprint = Blueprint('sistema_de_atestados', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def home_page():
    """
    Rota para a página inicial do sistema de atestados.

    - /home (GET) - Rota para a página inicial do sistema de atestados.

    Return:
        render_template: Template HTML da página inicial do sistema de atestados.
    """

    # Busca o nível de acesso do usuário nesse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Atestados")

    # Registra o log de acesso ao sistema
    registrar_log(tipo='info', mensagem=f'Usuário {session['servidor']['nome']} acessou o sistema de atestados')

    # Renderiza a página
    return render_template(
        'sistema_de_atestados/home/home.html',
        nivel_acesso=nivel_acesso,
        hide_btn_voltar=True
    )

@sistema_de_atestados_blueprint.route('/encaminhamento_excecao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def encaminhamento_excecao_page():
    """
    Rota para acessar a página de consulta de unidades com encaminhamento especial.

    Returns:
        render_template: Template HTML da página de encaminhamentos exceções.
    """

    try:
        query = request.args.get('query', default=None, type=str)

        # Busca todos os encaminhamento exceção registrados
        dados = buscar_encaminhamento_excecao(query)

        if dados['status'] == 'error':
            logging.error(f'{dados['message']} - {dados['traceback']}')
            flash(dados['message'], dados['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))

        dados_encaminhamento_excecao = dados.get('data', [])
        linhas_encaminhamentos = []

        id = dados_encaminhamento_excecao.get('id', [])
        unidades_id = dados_encaminhamento_excecao.get('unidade_id', [])
        unidades_nome = dados_encaminhamento_excecao.get('unidade_nome', [])
        unidades_responsaveis_id = dados_encaminhamento_excecao.get('unidade_responsavel_id', [])
        unidades_responsaveis_nome = dados_encaminhamento_excecao.get('unidade_responsavel_nome', [])

        for id, unidade_id, unidade_nome, unidade_responsavel_id, unidade_responsavel_nome in zip(id, unidades_id, unidades_nome,  unidades_responsaveis_id, unidades_responsaveis_nome):
            linhas_encaminhamentos.append({
                'id': id,
                'unidade_id': unidade_id,
                'unidade_nome': unidade_nome,
                'unidade_responsavel_id': unidade_responsavel_id,
                'unidade_responsavel_nome': unidade_responsavel_nome
            })

        # Renderiza a página
        return render_template(
            'sistema_de_atestados/encaminhamento_excecao/consulta_encaminhamento_excecao.html',
            linhas_encaminhamentos = linhas_encaminhamentos,
            voltar_href=url_for('sistema_de_atestados.home_page')
        )
    
    except Exception as e:
        flash('Erro ao buscar os encaminhamentos exceções.', 'error')
        logging.error(f'Erro ao buscar os dados de encaminhamento exceção: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))    

@sistema_de_atestados_blueprint.route('/criar_encaminhamento_excecao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def criar_encaminhamento_excecao_page():
    """
    Rota para a página de cadatro de um novo encaminhamento exceção.
    
    Returns:
        render_template: Template HTML da página de criação de encaminhamento exceção.
    """

    try:
        if request.method == 'GET':
            # Busca Unidades para popular o select
            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_excecao_page', **request.args))

            unidades = data.get('unidades')

            return render_template(
                'sistema_de_atestados/encaminhamento_excecao/criar_encaminhamento_excecao.html',
                unidades = unidades,
                unidades_responsavel = unidades,
                voltar_href=url_for('sistema_de_atestados.encaminhamento_excecao_page')
            )
        
        if request.method == 'POST':
            unidade_id = request.form.get('unidade_id')
            unidade_responsavel_id = request.form.get('unidade_responsavel_id')

            cadastrar_encaminhamento_excecao(unidade_id, unidade_responsavel_id)

            return redirect(url_for(f'sistema_de_atestados.encaminhamento_excecao_page', **request.args))
        
    except Exception as e:
        flash('Erro na rota principal.', 'error')
        logging.error(f'Erro ao buscar dados de unidades: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_excecao_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/editar_encaminhamento_excecao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def editar_encaminhamento_excecao_page():
    """
    Rota para a página de edição de encaminhamento exceção.
    
    Returns:
        render_template: Template HTML da página de edição de encaminhamento exceção.
    """

    try:
        if request.method == 'GET':

            encaminhamento_id = request.args.get('encaminhamento_id', default=1, type=int)
            unidade_id = request.args.get('unidade_editada', default=1, type=int)
            unidade_responsavel_id = request.args.get('unidade_responsavel_editada', default=1, type=int)

            # Busca Unidades para popular o select
            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_excecao_page', **request.args))
            
            unidades = data.get('unidades')

            mapped_index = {u['unidade_id']: i for i, u in enumerate(unidades)}

            index_unidade = mapped_index.get(unidade_id)

            index_unidade_responsavel = mapped_index.get(unidade_responsavel_id)

            return render_template(
                'sistema_de_atestados/encaminhamento_excecao/editar_encaminhamento_excecao.html',
                encaminhamento_id = encaminhamento_id,
                unidades = unidades,
                index_unidade = index_unidade,
                index_unidade_responsavel = index_unidade_responsavel,
                unidade_editada = unidade_id,
                unidade_responsavel_editada = unidade_responsavel_id,
                voltar_href=url_for('sistema_de_atestados.encaminhamento_excecao_page')
            )
        
        if request.method == 'POST':
            encaminhamento_id = request.form.get('encaminhamento_id')
            unidade_id = request.form.get('unidade_id')
            unidade_responsavel_id = request.form.get('unidade_responsavel_id')

            editar_encaminhamento_excecao(encaminhamento_id, unidade_id, unidade_responsavel_id)

            return redirect(url_for(f'sistema_de_atestados.encaminhamento_excecao_page', **request.args))
        
    except Exception as e:
        flash('Erro na rota principal.', 'error')
        logging.error(f'Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_excecao_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/deletar_encaminhamento_excecao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def deletar_encaminhamento_excecao_page():
    """
    Rota para deletar um encaminhamento exceção.
    
    Returns:
        Deleta o encaminhamento selecionado e retorna para o render_template da tela de consulta.
    """

    try:
        encaminhamento_id = request.form.get('encaminhamento_id')

        deletar_encaminhamento_excecao(encaminhamento_id)

        return redirect(url_for(f'sistema_de_atestados.encaminhamento_excecao_page', **request.args))
    
    except Exception as e:
        flash('Erro na rota principal.', 'error')
        logging.error(f'Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_excecao_page', **request.args))