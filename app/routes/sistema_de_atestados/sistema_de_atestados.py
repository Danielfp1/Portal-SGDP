# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime
import unicodedata
from holidays import Brazil
import locale

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.sistema_de_atestados import (
    buscar_encaminhamento,
    buscar_unidades,
    buscar_vinculos,
    cadastrar_encaminhamento,
    editar_encaminhamento,
    deletar_encaminhamento,
    buscar_solicitacao,
    buscar_chefia_unidade,
    buscar_vinculos_usuario,
    cadastrar_solicitacao,
    buscar_justificativas,
    verificar_limite_atestados,
    editar_solicitacao,
    deletar_solicitacao,
    buscar_solicitacao_analise
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atestados_blueprint = Blueprint('sistema_de_atestados', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

################################################################################################################################################################################################
# Rotas de Encaminhamentos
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

@sistema_de_atestados_blueprint.route('/encaminhamento', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def encaminhamento_page():
    """
    Rota para acessar a página de consulta de encaminhamentos.

    Returns:
        render_template: Template HTML da página de encaminhamentos.
    """

    try:

        # Busca todos os encaminhamentos registrados
        dados = buscar_encaminhamento()

        if dados['status'] == 'error':
            logging.error(f'{dados['message']} - {dados['traceback']}')
            flash(dados['message'], dados['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))
        
        linhas_encaminhamentos = dados.get('data')

        # Renderiza a página
        return render_template(
            'sistema_de_atestados/encaminhamento/consulta_encaminhamento.html',
            linhas_encaminhamentos = linhas_encaminhamentos,
            voltar_href=url_for('sistema_de_atestados.home_page')
        )
    
    except Exception as e:
        flash('Erro ao buscar os encaminhamentos.', 'error')
        logging.error(f'Erro ao buscar os dados de encaminhamentos: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))    

@sistema_de_atestados_blueprint.route('/ajax_encaminhamento', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def ajax_encaminhamento():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de encaminhamento.
    """

    query = request.args.get('query', default=None, type=str)
    
    vinculos = buscar_vinculos(query)
    return jsonify(vinculos)

@sistema_de_atestados_blueprint.route('/criar_encaminhamento', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def criar_encaminhamento_page():
    """
    Rota para a página de cadatro de um novo encaminhamento.
    
    Returns:
        render_template: Template HTML da página de criação de encaminhamento.
    """

    try:
        if request.method == 'GET':

            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))

            unidades = data.get('unidades')
            vinculos = None

            return render_template(
                'sistema_de_atestados/encaminhamento/criar_encaminhamento.html',
                unidades = unidades,
                vinculos = vinculos,
                voltar_href=url_for('sistema_de_atestados.encaminhamento_page')
            )
        
        if request.method == 'POST':
            nivel_analise = request.form.get('nivel_analise', default=None)
            unidade_lotacao_mdl = request.form.get('unidade_lotacao_mdl', default=None)
            unidade_superior_mdl = request.form.get('unidade_superior_mdl', default=None)
            vinculo_chefia_id = request.form.get('vinculo_chefia_id', default=None)

            status_cadastro = cadastrar_encaminhamento(nivel_analise, unidade_lotacao_mdl, unidade_superior_mdl, vinculo_chefia_id)

            if status_cadastro['status'] == 'error':
                logging.error(f'{status_cadastro['message']} - {status_cadastro['traceback']}')
                flash(status_cadastro['message'], status_cadastro['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))

            return redirect(url_for(f'sistema_de_atestados.encaminhamento_page', **request.args))
        
    except Exception as e:
        flash('Erro na rota de criação de encaminhamento.', 'error')
        logging.error(f'Erro ao criar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/editar_encaminhamento', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def editar_encaminhamento_page():
    """
    Rota para a página de edição de encaminhamento.
    
    Returns:
        render_template: Template HTML da página de edição de encaminhamento.
    """

    try:
        if request.method == 'GET':

            encaminhamento_id = request.args.get('encaminhamento_id', default=None, type=int)
            nivel_analise = request.args.get('nivel_analise', default=None, type=int)
            unidade_lotacao_mdl = request.args.get('unidade_lotacao_editada', default=None, type=int)
            vinculo_chefia_editado = request.args.get('vinculo_chefia_editado', default=None, type=int)
            vinculo_servidor_nome = request.args.get('vinculo_servidor_nome', default=None, type=str)
            unidade_superior_mdl = request.args.get('unidade_superior_editada', default=None, type=int)
            
            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))
            
            unidades = data.get('unidades')

            mapped_index = {u['unidade_mdl']: i for i, u in enumerate(unidades)}

            index_unidade_lotacao = mapped_index.get(unidade_lotacao_mdl)

            index_unidade_superior = mapped_index.get(unidade_superior_mdl)

            return render_template(
                'sistema_de_atestados/encaminhamento/editar_encaminhamento.html',
                encaminhamento_id = encaminhamento_id,
                nivel_analise = nivel_analise,
                unidades = unidades,
                index_unidade_lotacao = index_unidade_lotacao,
                unidade_lotacao_editada = unidade_lotacao_mdl,
                vinculo_chefia_editado = vinculo_chefia_editado,
                vinculo_servidor_nome = vinculo_servidor_nome,
                index_unidade_superior = index_unidade_superior,
                unidade_superior_editada = unidade_superior_mdl,
                voltar_href=url_for('sistema_de_atestados.encaminhamento_page')
            )
        
        if request.method == 'POST':
            encaminhamento_id = request.form.get('encaminhamento_id')
            nivel_analise = request.form.get('nivel_analise')
            unidade_lotacao_mdl = request.form.get('unidade_lotacao_mdl')
            vinculo_chefia_id = request.form.get('vinculo_chefia_id')
            vinculo_chefia_id_antigo = request.form.get('vinculo_chefia_id_antigo')
            unidade_superior_mdl = request.form.get('unidade_superior_mdl')

            status_editar = editar_encaminhamento(encaminhamento_id, nivel_analise, unidade_lotacao_mdl, vinculo_chefia_id, vinculo_chefia_id_antigo, unidade_superior_mdl)
            
            if status_editar['status'] == 'error':
                logging.error(f'{status_editar['message']} - {status_editar['traceback']}')
                flash(status_editar['message'], status_editar['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))

            return redirect(url_for(f'sistema_de_atestados.encaminhamento_page', **request.args))
        
    except Exception as e:
        flash('Erro na rota de edição de encaminhamento.', 'error')
        logging.error(f'Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))

@sistema_de_atestados_blueprint.route('/deletar_encaminhamento', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def deletar_encaminhamento_page():
    """
    Rota para deletar um encaminhamento.
    
    Returns:
        Deleta o encaminhamento selecionado e retorna para o render_template da tela de consulta.
    """

    try:
        encaminhamento_id = request.form.get('encaminhamento_id')

        deletar_encaminhamento(encaminhamento_id)

        return redirect(url_for(f'sistema_de_atestados.encaminhamento_page', **request.args))
    
    except Exception as e:
        flash('Erro na rota de exclução de encaminhamento.', 'error')
        logging.error(f'Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))

################################################################################################################################################################################################
# Rotas de Solicitações
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route('/solicitacao', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def solicitacao_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados do usuário.
    
    Returns:
        render_template: Template HTML da página de solicitações do usuário.
    """

    try:

        hoje = date.today()

        # Busca os vínculos do usuário para o select
        data = buscar_vinculos_usuario()
        
        if data['status'] == 'error':
            logging.error(f'{data['message']} - {data['traceback']}')
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))
        
        vinculos_usuario = data.get('data')

        # Busca solicitações do usuário
        dados = buscar_solicitacao()

        if dados['status'] == 'error':
            logging.error(f'{dados['message']} - {dados['traceback']}')
            flash(dados['message'], dados['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))
        
        linhas_solicitacoes = dados.get('data')

        # Renderiza a página
        return render_template(
            'sistema_de_atestados/solicitacao/consulta_solicitacao.html',
            hoje = hoje,
            vinculos_usuario = vinculos_usuario,
            linhas_solicitacoes = linhas_solicitacoes,
            voltar_href=url_for('sistema_de_atestados.home_page')
        )
    
    except Exception as e:
        flash('Erro ao buscar solicitações de atestado.', 'error')
        logging.error(f'Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/ajax_buscar_chefe_unidade', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_buscar_chefe_unidade():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna o chefe da unidade de cada vínculo passado na requisição.
    """

    vinculo = request.args.get('vinculo', default=None, type=str)

    chefia_unidade = buscar_chefia_unidade(vinculo)

    if chefia_unidade['status'] == 'error':
        logging.error(f'{chefia_unidade['message']} - {chefia_unidade['traceback']}')
        flash(chefia_unidade['message'], chefia_unidade['status'])
        return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
        
    return jsonify(chefia_unidade)

@sistema_de_atestados_blueprint.route('/ajax_verificar_limite_atestados', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_verificar_limite_atestados():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna se o vínculo selecionado está dentro do limite de atestados.
    """

    solicitacaoId = request.args.get('solicitacao_id', default=None, type=str)
    if solicitacaoId == '':
        solicitacaoId = None
    vinculo = request.args.get('vinculo', default=None, type=str)
    data = request.args.get('data', default=None, type=str)
    duracaoPeriodo = request.args.get('duracao_periodo', default='0', type=str)
    if duracaoPeriodo == '':
        duracaoPeriodo = '0'
    tipoPeriodo = request.args.get('tipo_periodo', default=None, type=str)

    resultado_verificacao = verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, tipoPeriodo)

    if resultado_verificacao['status'] == 'error':
        logging.error(f'{resultado_verificacao['message']} - {resultado_verificacao['traceback']}')
        flash(resultado_verificacao['message'], resultado_verificacao['status'])
        return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
    
    return jsonify(resultado_verificacao)

@sistema_de_atestados_blueprint.route('/criar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def criar_solicitacao_page():
    """
    Rota para a página de cadastro de nova solicitação de atestado.

    Returns:
        render_template: Template HTML da página de criação de solicitação.
    """

    try:
        hoje = date.today()

        if request.method == 'GET':
            
            data = buscar_vinculos_usuario()

            # Verifica se a requisição foi bem sucedida
            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))
            
            vinculos_usuario = []

            vinculos = data.get('data')

            for vinculo in vinculos:

                situacao_vinculo_normalizado = unicodedata.normalize('NFD', vinculo.get('situacao_vinculo', '').lower()).encode('ascii', 'ignore').decode('utf-8')

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = 'temporario'
                else:
                    tipo = 'efetivo/comissionado'
                
                vinculos_usuario.append(
                    {
                        'vinculo_id': vinculo['vinculo_id'],
                        'vinculo_usuario': vinculo['vinculo_usuario'],
                        'tipo_vinculo': tipo,
                        'cargo_descricao': vinculo['cargo_descricao']
                    }
                )

            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")

            feriados = [data.strftime('%Y-%m-%d') for data in feriados_list]
            
            return render_template(
                'sistema_de_atestados/solicitacao/criar_solicitacao.html',
                hoje = hoje,
                vinculos_usuario = vinculos_usuario,
                feriados = feriados,
                voltar_href=url_for('sistema_de_atestados.solicitacao_page')
            )
        
        if request.method == 'POST':
            vinculos = request.form.getlist('vinculo[]')
            categoria_atestado = request.form.get('categoria', default=None)
            parentesco = request.form.get('parentesco', default=None)
            data_inicio = request.form.get('data_inicio', default=None)
            duracao_periodo = request.form.get('duracao_periodo', default=None)
            tipo_periodo = request.form.get('tipo_periodo', default=None)
            
            justificativa = request.form.get('justificativa', default=None)
            if not justificativa:
                justificativa = None

            caminho_atestado = request.form.get('caminho_atestado', default=None)
            caminho_parentesco = request.form.get('caminho_parentesco', default=None)
            if not caminho_parentesco:
                caminho_parentesco = None

            # Verifica se o atestado foi submetido dentro do prazo de 3 dias úteis

            if (hoje - datetime.strptime(data_inicio, "%Y-%m-%d").date()).days > 3:
                entrega_fora_do_prazo = True
            else:
                entrega_fora_do_prazo = False

            solicitacoes_agrupadas = {}

            for vinculo_id in vinculos:
                info_chefia = buscar_chefia_unidade(vinculo_id)

                if info_chefia['status'] == 'error':
                    logging.error(f'{info_chefia['message']} - {info_chefia['traceback']}')
                    flash(info_chefia['message'], info_chefia['status'])
                    return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
                
                chave_unidade = info_chefia.get('nome_unidade')
                carga_horaria = info_chefia.get('carga_horaria_vinculo')

                chave_agrupamento = (chave_unidade, carga_horaria)
                
                if chave_agrupamento not in solicitacoes_agrupadas:
                    solicitacoes_agrupadas[chave_agrupamento] = []
                
                solicitacoes_agrupadas[chave_agrupamento].append(vinculo_id)

            for (unidade, carga_horaria), lista_vinculos in solicitacoes_agrupadas.items():
                status_cadastro = cadastrar_solicitacao(lista_vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, carga_horaria, justificativa, caminho_atestado, caminho_parentesco, entrega_fora_do_prazo)

                if status_cadastro['status'] == 'error':
                    logging.error(f'{status_cadastro['message']} - {status_cadastro['traceback']}')
                    flash(status_cadastro['message'], status_cadastro['status'])
                    return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
            
            return redirect(url_for(f'sistema_de_atestados.solicitacao_page', **request.args))

    except Exception as e:
        flash('Erro na rota de criação de solicitação.', 'error')
        logging.error(f'Erro ao criar solicitação: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))

@sistema_de_atestados_blueprint.route('/editar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def editar_solicitacao_page():
    """
    Rota para a página de edição de solicitação de atestado.

    Returns:
        render_template: Template HTML da página de edição de solicitação.
    """

    try:

        hoje = date.today()

        if request.method == 'GET':

            dados = request.args.to_dict(flat=False)

            if str(dados['status']).split("'")[1].split(" ")[0] != "Solicitado" and str(dados['status']).split("'")[1].split(" ")[0] != "Devolvido":
                logging.error(f'A solicitação selecionada não pode ser editada.')
                flash('A solicitação selecionada não pode ser editada.', 'error')
                return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))

            dados_editar = {}
            for chave, valor in dados.items():
                if chave == 'data_inicio':
                    dados_editar[chave] = datetime.strptime(valor[0], "%d/%m/%Y").strftime("%Y-%m-%d")

                else:
                    dados_editar[chave] = valor[0] if valor else None

            data_justificativa = buscar_justificativas(int(dados_editar['solicitacao_id']))

            if data_justificativa['status'] == 'error':
                logging.error(f'{data_justificativa['message']} - {data_justificativa['traceback']}')
                flash(data_justificativa['message'], data_justificativa['status'])
                return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))

            justificativas = data_justificativa.get('data')

            # Verifica se a última justificativa adicionada foi adicionada pelo próprio usuário
            if justificativas and justificativas[0]['entidade'] == 'Servidor':
                justificativa_editavel = True
            else:
                justificativa_editavel = False

            # Locale do 'atualizado_em' das justificativas
            DIAS_SEMANA = {
                'Monday': 'Segunda-feira', 'Tuesday': 'Terça-feira', 'Wednesday': 'Quarta-feira',
                'Thursday': 'Quinta-feira', 'Friday': 'Sexta-feira', 'Saturday': 'Sábado', 'Sunday': 'Domingo'
            }

            MESES = {
                'January': 'Janeiro', 'February': 'Fevereiro', 'March': 'Março', 'April': 'Abril',
                'May': 'Maio', 'June': 'Junho', 'July': 'Julho', 'August': 'Agosto',
                'September': 'Setembro', 'October': 'Outubro', 'November': 'Novembro', 'December': 'Dezembro'
            }
            
            for justificativa in justificativas:

                justificativa['autor'] = justificativa['autor'].title()

                if isinstance(justificativa['atualizado_em'], str):
                    
                    data_objeto = datetime.strptime(justificativa['atualizado_em'], '%a, %d %b %Y %H:%M:%S GMT')
            
                    dia_ing = data_objeto.strftime('%A')
                    mes_ing = data_objeto.strftime('%B')
                    dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                    mes_pt = MESES.get(mes_ing, mes_ing)

                    justificativa['atualizado_em'] = f"{dia_pt}, {data_objeto.strftime('%d')} de {mes_pt} de {data_objeto.strftime('%Y')}"
            
            data = buscar_vinculos_usuario()

            if data['status'] == 'error':
                logging.error(f'{data['message']} - {data['traceback']}')
                flash(data['message'], data['status'])
                return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
        
            vinculos_usuario = []

            vinculos = data.get('data')

            for vinculo in vinculos:

                situacao_vinculo_normalizado = unicodedata.normalize('NFD', vinculo.get('situacao_vinculo', '').lower()).encode('ascii', 'ignore').decode('utf-8')

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = 'temporario'
                else:
                    tipo = 'efetivo/comissionado'

                vinculos_usuario.append(
                    {
                        'vinculo_id': vinculo['vinculo_id'],
                        'vinculo_usuario': vinculo['vinculo_usuario'],
                        'tipo_vinculo': tipo,
                        'cargo_descricao': vinculo['cargo_descricao']
                    }
                )

            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")
            feriados = [data.strftime('%Y-%m-%d') for data in feriados_list]

            return render_template(
                'sistema_de_atestados/solicitacao/editar_solicitacao.html',
                dados_editar=dados_editar,
                justificativas=justificativas,
                justificativa_editavel=justificativa_editavel,
                hoje = hoje,
                vinculos_usuario = vinculos_usuario,
                feriados = feriados,
                voltar_href=url_for('sistema_de_atestados.solicitacao_page')
            )
        
        if request.method == 'POST':
            solicitacao_id = request.form.get('solicitacao_id')
            vinculos = request.form.getlist('vinculo[]')
            categoria_atestado = request.form.get('categoria')
            parentesco = request.form.get('parentesco')
            data_inicio = request.form.get('data_inicio')
            duracao_periodo = request.form.get('duracao_periodo')
            tipo_periodo = request.form.get('tipo_periodo')

            justificativa = request.form.get('justificativa')
            if not justificativa:
                justificativa = None

            justificativa_id = request.form.get('justificativa_editada_id')

            caminho_atestado = request.form.get('caminho_atestado')
            caminho_parentesco = request.form.get('caminho_parentesco')
            if not caminho_parentesco:
                caminho_parentesco = None
            status_editar = editar_solicitacao(solicitacao_id, vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, justificativa, justificativa_id, caminho_atestado, caminho_parentesco)

            if status_editar['status'] == 'error':
                logging.error(f'{status_editar['message']} - {status_editar['traceback']}')
                flash(status_editar['message'], status_editar['status'])
                return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
            
            return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))

    except Exception as e:
        flash('Erro na rota de edição de solicitacao.', 'error')
        logging.error(f'Erro ao editar solicitacao: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.solicitacao_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/visualizar_solicitacao', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_solicitacao_modal():
    """
    Rota para o modal de visualização de solicitação de atestado.

    Returns:
        render_template: Template HTML do modal de visualização de solicitação.
    """

    try:

        dados = request.args.to_dict(flat=False)

        if not dados.get('solicitacao_id'):
            return jsonify({'status': 'error', 'message': 'ID da solicitação não fornecido.'}), 400

        dados_visualizar = {}
        for chave, valor in dados.items():
            dados_visualizar[chave] = valor[0] if valor else None

        data_justificativa = buscar_justificativas(int(dados_visualizar['solicitacao_id']))

        if data_justificativa['status'] == 'error':
            logging.error(f"{data_justificativa['message']} - {data_justificativa['traceback']}")
            return jsonify({'status': 'error', 'message': data_justificativa['message']}), 500
        
        justificativas = data_justificativa.get('data', [])

        # Locale do 'atualizado_em' das justificativas
        DIAS_SEMANA = {
            'Monday': 'Segunda-feira', 'Tuesday': 'Terça-feira', 'Wednesday': 'Quarta-feira',
            'Thursday': 'Quinta-feira', 'Friday': 'Sexta-feira', 'Saturday': 'Sábado', 'Sunday': 'Domingo'
        }

        MESES = {
            'January': 'Janeiro', 'February': 'Fevereiro', 'March': 'Março', 'April': 'Abril',
            'May': 'Maio', 'June': 'Junho', 'July': 'Julho', 'August': 'Agosto',
            'September': 'Setembro', 'October': 'Outubro', 'November': 'Novembro', 'December': 'Dezembro'
        }
            
        for justificativa in justificativas:

            justificativa['autor'] = justificativa['autor'].title()
            if isinstance(justificativa['atualizado_em'], str):
                    
                data_objeto = datetime.strptime(justificativa['atualizado_em'], '%a, %d %b %Y %H:%M:%S GMT')
            
                dia_ing = data_objeto.strftime('%A')
                mes_ing = data_objeto.strftime('%B')
                dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                mes_pt = MESES.get(mes_ing, mes_ing)

                justificativa['atualizado_em'] = f"{dia_pt}, {data_objeto.strftime('%d')} de {mes_pt} de {data_objeto.strftime('%Y')}"

        return jsonify({
            'status': 'success',
            'dados_visualizar': dados_visualizar,
            'justificativas': justificativas
        })
        
    except Exception as e:
        logging.error(f'Erro ao processar modal de visualização: {str(e)}\n{traceback.format_exc()}')
        return jsonify({'status': 'error', 'message': 'Erro interno ao carregar os dados.'}), 500

@sistema_de_atestados_blueprint.route('/deletar_solicitacao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def deletar_solicitacao_page():
    """
    Rota para deletar solicitação não analisada.
    
    Returns:
        Deleta a solicitação e retorna para o render_template da tela de consulta de solicitações.
    """

    try:
        solicitacao_id = request.form.get('solicitacao_id')

        deletar_solicitacao(solicitacao_id)

        return redirect(url_for(f'sistema_de_atestados.solicitacao_page', **request.args))
    
    except Exception as e:
        flash('Erro na rota de exclusão de solicitação.', 'error')
        logging.error(f'Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))
    
@sistema_de_atestados_blueprint.route('/solicitacao_analise', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 2", verifica_pasta_z=False)
def solicitacao_analise_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados submetidas para análise.
    
    Returns:
        render_template: Template HTML da página de solicitações para análise.
    """

    try:

        hoje = date.today()

        dados = buscar_solicitacao_analise()

        if dados['status'] == 'error':
            logging.error(f'{dados['message']} - {dados['traceback']}')
            flash(dados['message'], dados['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))
        
        linhas_solicitacoes = dados.get('data')

        return render_template(
            'sistema_de_atestados/solicitacao/consulta_solicitacao_analise.html',
            hoje = hoje,
            linhas_solicitacoes = linhas_solicitacoes,
            voltar_href=url_for('sistema_de_atestados.home_page')
        )
    
    except Exception as e:
        flash('Erro ao buscar solicitações para análise.', 'error')
        logging.error(f'Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))

@sistema_de_atestados_blueprint.route('/analisar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 2", verifica_pasta_z=False)
def analisar_solicitacao_page():
    """
    Rota para a página de análise de solicitação de atestado.

    Returns:
        render_template: Template HTML da página de análise de solicitação.
    """

    try:

        if request.method == 'GET':

            dados = request.args.to_dict(flat=False)

            dados_analisar = {}
            for chave, valor in dados.items():

                dados_analisar[chave] = valor[0] if valor else None

            situacao_vinculo_normalizado = unicodedata.normalize('NFD', dados_analisar.get('situacao_vinculos', '').lower()).encode('ascii', 'ignore').decode('utf-8')
            if "temporario" in situacao_vinculo_normalizado:
                dados_analisar['tipo_vinculo'] = 'temporario'
            else:
                dados_analisar['tipo_vinculo'] = 'efetivo/comissionado'

            data_justificativa = buscar_justificativas(int(dados_analisar['solicitacao_id']))

            if data_justificativa['status'] == 'error':
                logging.error(f'{data_justificativa['message']} - {data_justificativa['traceback']}')
                flash(data_justificativa['message'], data_justificativa['status'])
                return redirect(url_for('sistema_de_atestados.solicitacao_analise_page', **request.args))

            justificativas = data_justificativa.get('data')

            # Locale do 'atualizado_em' das justificativas
            DIAS_SEMANA = {
                'Monday': 'Segunda-feira', 'Tuesday': 'Terça-feira', 'Wednesday': 'Quarta-feira',
                'Thursday': 'Quinta-feira', 'Friday': 'Sexta-feira', 'Saturday': 'Sábado', 'Sunday': 'Domingo'
            }

            MESES = {
                'January': 'Janeiro', 'February': 'Fevereiro', 'March': 'Março', 'April': 'Abril',
                'May': 'Maio', 'June': 'Junho', 'July': 'Julho', 'August': 'Agosto',
                'September': 'Setembro', 'October': 'Outubro', 'November': 'Novembro', 'December': 'Dezembro'
            }
            
            for justificativa in justificativas:

                justificativa['autor'] = justificativa['autor'].title()

                if isinstance(justificativa['atualizado_em'], str):
                    
                    data_objeto = datetime.strptime(justificativa['atualizado_em'], '%a, %d %b %Y %H:%M:%S GMT')
            
                    dia_ing = data_objeto.strftime('%A')
                    mes_ing = data_objeto.strftime('%B')
                    dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                    mes_pt = MESES.get(mes_ing, mes_ing)

                    justificativa['atualizado_em'] = f"{dia_pt}, {data_objeto.strftime('%d')} de {mes_pt} de {data_objeto.strftime('%Y')}"

            return render_template(
                'sistema_de_atestados/solicitacao/analisar_solicitacao.html',
                dados_analisar=dados_analisar,
                justificativas=justificativas,
                voltar_href=url_for('sistema_de_atestados.solicitacao_analise_page')
            )
        
        if request.method == 'POST':
            solicitacao_id = request.form.get('solicitacao_id')
            vinculos = request.form.getlist('vinculo[]')
            categoria_atestado = request.form.get('categoria')
            parentesco = request.form.get('parentesco')
            data_inicio = request.form.get('data_inicio')
            duracao_periodo = request.form.get('duracao_periodo')
            tipo_periodo = request.form.get('tipo_periodo')

            justificativa = request.form.get('justificativa')
            if not justificativa:
                justificativa = None

            justificativa_id = request.form.get('justificativa_editada_id')

            caminho_atestado = request.form.get('caminho_atestado')
            caminho_parentesco = request.form.get('caminho_parentesco')
            if not caminho_parentesco:
                caminho_parentesco = None
            status_editar = editar_solicitacao(solicitacao_id, vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, justificativa, justificativa_id, caminho_atestado, caminho_parentesco)

            if status_editar['status'] == 'error':
                logging.error(f'{status_editar['message']} - {status_editar['traceback']}')
                flash(status_editar['message'], status_editar['status'])
                return redirect(url_for('sistema_de_atestados.solicitacao_analise_page', **request.args))
            
            return redirect(url_for('sistema_de_atestados.solicitacao_analise_page', **request.args))

    except Exception as e:
        flash('Erro na rota de análise de solicitacao.', 'error')
        logging.error(f'Erro ao analisar solicitacao: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.solicitacao_analise_page', **request.args))