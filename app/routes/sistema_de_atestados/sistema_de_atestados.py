# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime
import unicodedata
from holidays import Brazil
<<<<<<< HEAD
<<<<<<< HEAD
import locale
import ast
from pathlib import Path

BASE_PATH = Path("/mnt/heman/Prod")
=======
>>>>>>> be49cf90 (feat(Sistema de Atestados): Inclusão de feriados nacionais e estaduais no controle de prazo de solicitação de atestado)
=======
import locale
>>>>>>> 6357308d (feat(Sistema de Atestados): busca de justificativas da solicitação)

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session, send_file

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.log_utils import registrar_log
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.sistema_de_atestados import (
    buscar_encaminhamento,
    buscar_unidades,
    buscar_vinculos_por_nome,
    busca_vinculos_por_cpf,
    cadastrar_encaminhamento,
    editar_encaminhamento,
    deletar_encaminhamento,
    buscar_solicitacao,
    buscar_chefia_unidade,
    buscar_vinculos_usuario,
<<<<<<< HEAD
<<<<<<< HEAD
    cadastrar_solicitacao,
    buscar_justificativas,
<<<<<<< HEAD
<<<<<<< HEAD
    verificar_limite_atestados,
    editar_solicitacao,
    deletar_solicitacao,
    buscar_solicitacao_analise,
    analisar_solicitacao,
    buscar_aguardando_lancamento,
    verificar_arquivos,
    visualizar_arquivo
=======
    cadastrar_solicitacao
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
=======
    cadastrar_solicitacao,
<<<<<<< HEAD
    buscar_justificativas
>>>>>>> 6357308d (feat(Sistema de Atestados): busca de justificativas da solicitação)
=======
    buscar_justificativas,
    verifica_limite_atestados
>>>>>>> c16cb91b (feat(Sistema de Atestados): verificação de limites de atestados anuais e mensais por vínculo.)
=======
    verifica_limite_atestados,
<<<<<<< HEAD
    editar_solicitacao
>>>>>>> 0b15d4f1 (feat(Sistema de Atestados): implementação de edição de solicitações.)
=======
    editar_solicitacao,
    deletar_solicitacao
>>>>>>> 21e93cc3 (feat(Sistema de Atestados): Implementado opção para deletar solicitações que ainda não foram analisadas.)
=======
    verificar_limite_atestados,
    editar_solicitacao,
    deletar_solicitacao,
    buscar_solicitacao_analise
>>>>>>> ff908efd (feat(Sistema de Atestados): Correções para novas colunas tempo_de_atestado e tipo_periodo na tabela SGDP_SISTEMA_DE_ATESTADOS_SOLICITACOES.)
)

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atestados_blueprint = Blueprint("sistema_de_atestados", __name__)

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

    # Renderiza a página
    return render_template(
        "sistema_de_atestados/home/home.html",
        nivel_acesso=nivel_acesso,
        hide_btn_voltar=True,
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

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_encaminhamentos = dados.get("data")

        # Renderiza a página
        return render_template(
            "sistema_de_atestados/encaminhamento/consulta_encaminhamento.html",
            linhas_encaminhamentos=linhas_encaminhamentos,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar os encaminhamentos.", "error")
        logging.error(
            f"Erro ao buscar os dados de encaminhamentos: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))


@sistema_de_atestados_blueprint.route('/ajax_encaminhamento', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema='Sistema de Atestados', descricao_nivel_minimo='Desenvolvedor', verifica_pasta_z=False)
def ajax_encaminhamento():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de encaminhamento.
    """

    query_nome = request.args.get("query_nome", default=None, type=str)
    
    query_cpf = request.args.get("query_cpf", default=None, type=str)

    if query_nome:
        vinculos = buscar_vinculos_por_nome(query_nome)
    elif query_cpf:
        vinculos = busca_vinculos_por_cpf(query_cpf)
        
    return jsonify(vinculos)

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
<<<<<<< HEAD
        if request.method == "GET":
=======
        if request.method == 'GET':
>>>>>>> e3592fa2 (fix(Sistema de Atestados): Ajuste ajax e visual dos encaminhamentos)

            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            unidades = data.get("unidades")
            vinculos = None

            return render_template(
                "sistema_de_atestados/encaminhamento/criar_encaminhamento.html",
                unidades=unidades,
                vinculos=vinculos,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_page"),
            )

        if request.method == "POST":
            unidade_lotacao_mdl = request.form.get("unidade_lotacao_mdl", default=None)
            unidade_superior_mdl = request.form.get(
                "unidade_superior_mdl", default=None
            )
            vinculo_chefia_id = request.form.get("vinculo_chefia_id", default=None)

            status_cadastro = cadastrar_encaminhamento(unidade_lotacao_mdl, unidade_superior_mdl, vinculo_chefia_id)

            if status_cadastro["status"] == "error":
                logging.error(
                    f"{status_cadastro['message']} - {status_cadastro['traceback']}"
                )
                flash(status_cadastro["message"], status_cadastro["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            return redirect(
                url_for(f"sistema_de_atestados.encaminhamento_page", **request.args)
            )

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
        if request.method == "GET":

            encaminhamento_id = request.args.get('encaminhamento_id', default=None, type=int)
            unidade_lotacao_mdl = request.args.get('unidade_lotacao_editada', default=None, type=int)
            vinculo_chefia_editado = request.args.get('vinculo_chefia_editado', default=None, type=int)
            vinculo_servidor_nome = request.args.get('vinculo_servidor_nome', default=None, type=str)
            unidade_superior_mdl = request.args.get('unidade_superior_editada', default=None, type=int)
            
            data = buscar_unidades()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            unidades = data.get("unidades")

            mapped_index = {u["unidade_mdl"]: i for i, u in enumerate(unidades)}

            index_unidade_lotacao = mapped_index.get(unidade_lotacao_mdl)

            index_unidade_superior = mapped_index.get(unidade_superior_mdl)

            return render_template(
                "sistema_de_atestados/encaminhamento/editar_encaminhamento.html",
                encaminhamento_id=encaminhamento_id,
                unidades=unidades,
                index_unidade_lotacao=index_unidade_lotacao,
                unidade_lotacao_editada=unidade_lotacao_mdl,
                vinculo_chefia_editado=vinculo_chefia_editado,
                vinculo_servidor_nome=vinculo_servidor_nome,
                index_unidade_superior=index_unidade_superior,
                unidade_superior_editada=unidade_superior_mdl,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_page"),
            )

        if request.method == "POST":
            encaminhamento_id = request.form.get("encaminhamento_id")
            unidade_lotacao_mdl = request.form.get("unidade_lotacao_mdl")
            vinculo_chefia_id = request.form.get("vinculo_chefia_id")
            vinculo_chefia_id_antigo = request.form.get("vinculo_chefia_id_antigo")
            unidade_superior_mdl = request.form.get("unidade_superior_mdl")

            status_editar = editar_encaminhamento(
                encaminhamento_id,
                unidade_lotacao_mdl,
                vinculo_chefia_id,
                vinculo_chefia_id_antigo,
                unidade_superior_mdl,
            )

            if status_editar["status"] == "error":
                logging.error(
                    f"{status_editar['message']} - {status_editar['traceback']}"
                )
                flash(status_editar["message"], status_editar["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            return redirect(
                url_for(f"sistema_de_atestados.encaminhamento_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de edição de encaminhamento.", "error")
        logging.error(
            f"Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.encaminhamento_page", **request.args)
        )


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
        encaminhamento_id = request.form.get("encaminhamento_id")

        deletar_encaminhamento(encaminhamento_id)

        return redirect(
            url_for(f"sistema_de_atestados.encaminhamento_page", **request.args)
        )

    except Exception as e:
        flash("Erro na rota de exclução de encaminhamento.", "error")
        logging.error(
            f"Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.encaminhamento_page", **request.args)
        )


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
<<<<<<< HEAD
        data = buscar_vinculos_usuario(session["usuario"]["servidor_id"])

        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        vinculos_usuario = data.get("data")
=======
        data = buscar_vinculos_usuario()
        
        if data['status'] == 'error':
            logging.error(f'{data['message']} - {data['traceback']}')
            flash(data['message'], data['status'])
            return redirect(url_for('sistema_de_atestados.home_page', **request.args))
        
        vinculos_usuario = data.get('data')
>>>>>>> 93d0c1ff (feat(Sistema de Atestados): correção de busca de atestados com mais de um vínculo)

        # Busca solicitações do usuário
        dados = buscar_solicitacao(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        todas_solicitacoes = dados.get("data", [])
        
        for s in todas_solicitacoes:
            data_justificativa = buscar_justificativas(int(s['id']))

            if data_justificativa["status"] == "error":
                logging.error(
                    f"{data_justificativa['message']} - {data_justificativa['traceback']}"
                )
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            justificativas = data_justificativa.get("data")
            s["justificativas"] = justificativas

        solicitacoes_gerais = [
            s for s in todas_solicitacoes if s["status"] != "RHNet"
        ]
        solicitacoes_ocorrencias = [
            s for s in todas_solicitacoes if s["status"] == "RHNet"
        ]

        return render_template(
<<<<<<< HEAD
            "sistema_de_atestados/solicitacao/consulta_solicitacao.html",
            hoje=hoje,
            vinculos_usuario=vinculos_usuario,
            linhas_solicitacoes=solicitacoes_gerais,
            linhas_ocorrencias=solicitacoes_ocorrencias,
            voltar_href=url_for("sistema_de_atestados.home_page"),
=======
            'sistema_de_atestados/solicitacao/consulta_solicitacao.html',
            hoje = hoje,
            vinculos_usuario = vinculos_usuario,
            linhas_solicitacoes = linhas_solicitacoes,
            voltar_href=url_for('sistema_de_atestados.home_page')
>>>>>>> 93d0c1ff (feat(Sistema de Atestados): correção de busca de atestados com mais de um vínculo)
        )

    except Exception as e:
        flash('Erro ao buscar solicitações de atestado.', 'error')
        logging.error(f'Erro ao buscar os dados das solicitações de atestado: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.home_page', **request.args))
    
<<<<<<< HEAD
<<<<<<< HEAD
<<<<<<< HEAD
@sistema_de_atestados_blueprint.route('/ajax_buscar_chefe_unidade', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_buscar_chefe_unidade():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna o chefe da unidade de cada vínculo passado na requisição.
    """

    vinculo = request.args.get("vinculo", default=None, type=str)

    chefia_unidade = buscar_chefia_unidade(vinculo)

    if chefia_unidade["status"] == "error":
        logging.error(f"{chefia_unidade['message']} - {chefia_unidade['traceback']}")
        flash(chefia_unidade["message"], chefia_unidade["status"])
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

    return jsonify(chefia_unidade)

@sistema_de_atestados_blueprint.route('/ajax_verificar_limite_atestados', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def ajax_verificar_limite_atestados():
    """
    Rota para receber requisições assíncronas das páginas de criação e edição de solicitação.
    Retorna se o vínculo selecionado está dentro do limite de atestados.
    """

    solicitacaoId = request.args.get("solicitacao_id", default=None, type=str)
    if solicitacaoId == "":
        solicitacaoId = None
    vinculo = request.args.get("vinculo", default=None, type=str)
    data = request.args.get("data", default=None, type=str)
    duracaoPeriodo = request.args.get("duracao_periodo", default="0", type=str)
    if duracaoPeriodo == "":
        duracaoPeriodo = "0"
    tipoPeriodo = request.args.get("tipo_periodo", default=None, type=str)
    categoria_atestado = request.args.get("categoria_atestado", default=None, type=str)

    resultado_verificacao = verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, tipoPeriodo, categoria_atestado)

    if resultado_verificacao["status"] == "error":
        logging.error(
            f"{resultado_verificacao['message']} - {resultado_verificacao['traceback']}"
        )
        flash(resultado_verificacao["message"], resultado_verificacao["status"])
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

    return jsonify(resultado_verificacao)

=======
@sistema_de_atestados_blueprint.route('/ajax_solicitacao', methods=['GET'])
=======
@sistema_de_atestados_blueprint.route('/ajax_busca_chefe_unidade', methods=['GET'])
>>>>>>> c16cb91b (feat(Sistema de Atestados): verificação de limites de atestados anuais e mensais por vínculo.)
=======
@sistema_de_atestados_blueprint.route('/ajax_buscar_chefe_unidade', methods=['GET'])
>>>>>>> ff908efd (feat(Sistema de Atestados): Correções para novas colunas tempo_de_atestado e tipo_periodo na tabela SGDP_SISTEMA_DE_ATESTADOS_SOLICITACOES.)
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

<<<<<<< HEAD
<<<<<<< HEAD
>>>>>>> 93a7726c (feat(Sistema de Atestados): ajuste ajax e implementação da tela de edição de solicitações)
=======
@sistema_de_atestados_blueprint.route('/ajax_verifica_limite_atestados', methods=['GET'])
=======
@sistema_de_atestados_blueprint.route('/ajax_verificar_limite_atestados', methods=['GET'])
>>>>>>> ff908efd (feat(Sistema de Atestados): Correções para novas colunas tempo_de_atestado e tipo_periodo na tabela SGDP_SISTEMA_DE_ATESTADOS_SOLICITACOES.)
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

>>>>>>> c16cb91b (feat(Sistema de Atestados): verificação de limites de atestados anuais e mensais por vínculo.)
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
            
            data = buscar_vinculos_usuario(session["usuario"]["servidor_id"])

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            vinculos_usuario = []

            vinculos = data.get("data")

            for vinculo in vinculos:

<<<<<<< HEAD
                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", vinculo.get("situacao_vinculo", "").lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = "temporario"
=======
                situacao_vinculo_normalizado = unicodedata.normalize('NFD', vinculo.get('situacao_vinculo', '').lower()).encode('ascii', 'ignore').decode('utf-8')

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = 'temporario'
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
                else:
                    tipo = "efetivo/comissionado"

                vinculos_usuario.append(
                    {
<<<<<<< HEAD
                        "vinculo_id": vinculo["vinculo_id"],
                        "vinculo_usuario": vinculo["vinculo_usuario"],
                        "tipo_vinculo": tipo,
                        "cargo_descricao": vinculo["cargo_descricao"],
=======
                        'vinculo_id': vinculo['vinculo_id'],
                        'vinculo_usuario': vinculo['vinculo_usuario'],
                        'tipo_vinculo': tipo,
                        'cargo_descricao': vinculo['cargo_descricao']
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
                    }
                )

            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")

<<<<<<< HEAD
            feriados = [data.strftime("%Y-%m-%d") for data in feriados_list]

            return render_template(
                "sistema_de_atestados/solicitacao/criar_solicitacao.html",
                hoje=hoje,
                vinculos_usuario=vinculos_usuario,
                feriados=feriados,
                voltar_href=url_for("sistema_de_atestados.solicitacao_page"),
=======
            feriados = [data.strftime('%Y-%m-%d') for data in feriados_list]
            
            return render_template(
                'sistema_de_atestados/solicitacao/criar_solicitacao.html',
                hoje = hoje,
                vinculos_usuario = vinculos_usuario,
                feriados = feriados,
                voltar_href=url_for('sistema_de_atestados.solicitacao_page')
>>>>>>> be49cf90 (feat(Sistema de Atestados): Inclusão de feriados nacionais e estaduais no controle de prazo de solicitação de atestado)
            )
<<<<<<< HEAD

        if request.method == "POST":
            vinculos = request.form.getlist("vinculo[]")
            categoria_atestado = request.form.get("categoria", default=None)
            parentesco = request.form.get("parentesco", default=None)
            data_inicio = request.form.get("data_inicio", default=None)
            duracao_periodo = request.form.get("duracao_periodo", default=None)
            tipo_periodo = request.form.get("tipo_periodo", default=None)
            nome_profissional = request.form.get("nome_profissional", default=None)
            registro_profissional = request.form.get("registro_profissional", default=None)
            especialidade = request.form.get("especialidade", default=None)
            data_consulta = request.form.get("data_consulta", default=None)

            justificativa = request.form.get("justificativa", default=None)
            if not justificativa:
                justificativa = None

            atestado_file = request.files.get("atestado_file")
            parentesco_file = request.files.get("parentesco_file")

            # Verifica se o atestado foi submetido dentro do prazo de 3 dias úteis
=======
        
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

>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
            if (hoje - datetime.strptime(data_inicio, "%Y-%m-%d").date()).days > 3:
                entrega_fora_do_prazo = True
            else:
                entrega_fora_do_prazo = False

<<<<<<< HEAD
<<<<<<< HEAD
            solicitacoes_agrupadas = {}
=======
            unidades_agrupadas = {}
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
=======
            solicitacoes_agrupadas = {}
>>>>>>> 93d0c1ff (feat(Sistema de Atestados): correção de busca de atestados com mais de um vínculo)

            for vinculo_id in vinculos:
                info_chefia = buscar_chefia_unidade(vinculo_id)

<<<<<<< HEAD
                if info_chefia["status"] == "error":
                    logging.error(
                        f"{info_chefia['message']} - {info_chefia['traceback']}"
                    )
                    flash(info_chefia["message"], info_chefia["status"])
                    return redirect(
                        url_for("sistema_de_atestados.solicitacao_page", **request.args)
                    )

                chave_unidade = info_chefia.get("nome_unidade")
                carga_horaria = info_chefia.get("carga_horaria_vinculo")

                chave_agrupamento = (chave_unidade, carga_horaria)
                
                # Define se a solicitação será enviada para análise da chefia da unidade ou para a unidade superior.
                if info_chefia["message"] == "O usuário é o chefe da unidade.":
                    unidade_analise = info_chefia.get("mdl_unidade_superior")
                else:
                    unidade_analise = info_chefia.get("mdl_unidade")

                if chave_agrupamento not in solicitacoes_agrupadas:
                    solicitacoes_agrupadas[chave_agrupamento] = {
                        "vinculos": [],
                        "unidade_analise": unidade_analise,
                    }

                solicitacoes_agrupadas[chave_agrupamento]["vinculos"].append(vinculo_id)

            for (unidade, carga_horaria), dados in solicitacoes_agrupadas.items():
                lista_vinculos = dados["vinculos"]
                unidade_analise = dados["unidade_analise"]
                
                status_cadastro = cadastrar_solicitacao(
                    lista_vinculos,
                    categoria_atestado,
                    parentesco,
                    data_inicio,
                    duracao_periodo,
                    tipo_periodo,
                    carga_horaria,
                    nome_profissional,
                    registro_profissional,
                    especialidade,
                    data_consulta,
                    unidade_analise,
                    justificativa,
                    atestado_file,
                    parentesco_file,
                    session["servidor"]["cpf"],
                    entrega_fora_do_prazo
                )

                if status_cadastro["status"] == "error":
                    logging.error(
                        f"{status_cadastro['message']} - {status_cadastro['traceback']}"
                    )
                    flash(status_cadastro["message"], status_cadastro["status"])
                    return redirect(
                        url_for("sistema_de_atestados.solicitacao_page", **request.args)
                    )

            return redirect(
                url_for(f"sistema_de_atestados.solicitacao_page", **request.args)
            )
=======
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
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)

    except Exception as e:
        flash("Erro na rota de criação de solicitação.", "error")
        logging.error(f"Erro ao criar solicitação: {str(e)}\n{traceback.format_exc()}")
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/atestado/<cpf>/<int:solicitacao_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_atestado(cpf, solicitacao_id):
    
    return visualizar_arquivo(cpf, solicitacao_id, "atestado.pdf")

@sistema_de_atestados_blueprint.route("/comprovante_de_parentesco/<cpf>/<int:solicitacao_id>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def visualizar_comprovante_de_parentesco(cpf, solicitacao_id):

    return visualizar_arquivo(cpf, solicitacao_id, "comprovante_de_parentesco.pdf")

@sistema_de_atestados_blueprint.route('/editar_solicitacao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário", verifica_pasta_z=False)
def editar_solicitacao_page():
    """
    Rota para a página de edição de solicitação de atestado.
<<<<<<< HEAD
=======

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
<<<<<<< HEAD
>>>>>>> 93a7726c (feat(Sistema de Atestados): ajuste ajax e implementação da tela de edição de solicitações)
=======
    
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
>>>>>>> d081f5e0 (feat(Sistema de Atestados): modal de detalhes da solicitação)

<<<<<<< HEAD
    Returns:
        render_template: Template HTML da página de edição de solicitação.
    """

    try:

        hoje = date.today()

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)

            if (
                str(dados["status"]).split("'")[1].split(" ")[0] != "Solicitado"
                and str(dados["status"]).split("'")[1].split(" ")[0] != "Devolvido"
            ):
                logging.error(f"A solicitação selecionada não pode ser editada.")
                flash("A solicitação selecionada não pode ser editada.", "error")
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            dados_editar = {}
            for chave, valor in dados.items():
                if chave == "data_inicio" or chave == "data_consulta":
                    dados_editar[chave] = datetime.strptime(valor[0], "%d/%m/%Y").strftime("%Y-%m-%d")
                
                elif chave == 'vinculos_id':
                    if valor and len(valor) == 1 and isinstance(valor[0], str) and valor[0].startswith('['):
                        try:
                            dados_editar[chave] = ast.literal_eval(valor[0])
                        except (ValueError, SyntaxError):
                            dados_editar[chave] = valor
                    else:
                        dados_editar[chave] = valor if valor else []
                        
                else:
                    dados_editar[chave] = valor[0] if valor else None

            data_justificativa = buscar_justificativas(int(dados_editar['solicitacao_id']))

            if data_justificativa["status"] == "error":
                logging.error(
                    f"{data_justificativa['message']} - {data_justificativa['traceback']}"
                )
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            justificativas = data_justificativa.get("data")

            # Locale do 'atualizado_em' das justificativas
            DIAS_SEMANA = {
                "Monday": "Segunda-feira",
                "Tuesday": "Terça-feira",
                "Wednesday": "Quarta-feira",
                "Thursday": "Quinta-feira",
                "Friday": "Sexta-feira",
                "Saturday": "Sábado",
                "Sunday": "Domingo",
            }

            MESES = {
                "January": "Janeiro",
                "February": "Fevereiro",
                "March": "Março",
                "April": "Abril",
                "May": "Maio",
                "June": "Junho",
                "July": "Julho",
                "August": "Agosto",
                "September": "Setembro",
                "October": "Outubro",
                "November": "Novembro",
                "December": "Dezembro",
            }

            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()
                                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')

                dia_ing = date_obj.strftime('%A')
                mes_ing = date_obj.strftime('%B')
                dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                mes_pt = MESES.get(mes_ing, mes_ing)
            
                data_formatada = date_obj.strftime('%d')
                ano_formatado = date_obj.strftime('%Y')
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = (
                    f"{dia_pt}, {data_formatada} de {mes_pt} de {ano_formatado} às {hora_formatada}"
                )

            data = buscar_vinculos_usuario(session["usuario"]["servidor_id"])

            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            vinculos_usuario = []

            vinculos = data.get("data")

            for vinculo in vinculos:

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", vinculo.get("situacao_vinculo", "").lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    tipo = "temporario"
                else:
                    tipo = "efetivo/comissionado"

                vinculos_usuario.append(
                    {
                        "vinculo_id": vinculo["vinculo_id"],
                        "vinculo_usuario": vinculo["vinculo_usuario"],
                        "tipo_vinculo": tipo,
                        "cargo_descricao": vinculo["cargo_descricao"],
                    }
                )

            # Feriados nacionais e estaduais
            feriados_list = Brazil(years=datetime.now().year, subdiv="GO")
            feriados = [data.strftime("%Y-%m-%d") for data in feriados_list]
            
            # Verifica se existe comprovante de parentesco
            cpf_servidor = session["servidor"]["cpf"]
            solicitacao_id = dados_editar["solicitacao_id"]
            
            res_verificacao = verificar_arquivos(cpf_servidor, solicitacao_id)

            tem_comprovante_parentesco = False
            if res_verificacao.status_code == 200:
                tem_comprovante_parentesco = res_verificacao.json().get("tem_comprovante_parentesco", False)

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=cpf_servidor,
                solicitacao_id=solicitacao_id,
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=cpf_servidor,
                solicitacao_id=solicitacao_id,
            )

            return render_template(
                "sistema_de_atestados/solicitacao/editar_solicitacao.html",
                dados_editar=dados_editar,
                justificativas=justificativas,
                hoje=hoje,
                vinculos_usuario=vinculos_usuario,
                feriados=feriados,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                tem_comprovante_parentesco=tem_comprovante_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            vinculos = request.form.getlist("vinculo[]")
            categoria_atestado = request.form.get("categoria")
            parentesco = request.form.get("parentesco")
            data_inicio = request.form.get("data_inicio")
            duracao_periodo = request.form.get("duracao_periodo")
            tipo_periodo = request.form.get("tipo_periodo")
            nome_profissional = request.form.get("nome_profissional")
            registro_profissional = request.form.get("registro_profissional")
            especialidade = request.form.get("especialidade")
            data_consulta = request.form.get("data_consulta")
            
            info_chefia = buscar_chefia_unidade(vinculos[0])
            if info_chefia["status"] == "error":
                logging.error(
                    f"{info_chefia['message']} - {info_chefia['traceback']}"
                )
                flash(info_chefia["message"], info_chefia["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )
            
            # Define se a solicitação será enviada para análise da chefia da unidade ou para a unidade superior.
            if info_chefia["message"] == "O usuário é o chefe da unidade.":
                unidade_analise = info_chefia.get("mdl_unidade_superior")
            else:
                unidade_analise = info_chefia.get("mdl_unidade")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            justificativa_id = request.form.get("justificativa_editada_id")

            atestado_file = request.files.get("atestado_file")
            parentesco_file = request.files.get("parentesco_file")

            status_editar = editar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                vinculos,
                categoria_atestado,
                parentesco,
                data_inicio,
                duracao_periodo,
                tipo_periodo,
                nome_profissional,
                registro_profissional,
                especialidade,
                data_consulta,
                unidade_analise,
                justificativa,
                justificativa_id,
                atestado_file,
                parentesco_file,
                session["servidor"]["cpf"]
            )

            if status_editar["status"] == "error":
                logging.error(
                    f"{status_editar['message']} - {status_editar['traceback']}"
                )
                flash(status_editar["message"], status_editar["status"])
                return redirect(
                    url_for("sistema_de_atestados.solicitacao_page", **request.args)
                )

            return redirect(
                url_for("sistema_de_atestados.solicitacao_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de edição de solicitacao.", "error")
        logging.error(f"Erro ao editar solicitacao: {str(e)}\n{traceback.format_exc()}")
        return redirect(
            url_for("sistema_de_atestados.solicitacao_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/visualizar_solicitacao", methods=["GET"])
=======
@sistema_de_atestados_blueprint.route('/deletar_solicitacao', methods=['POST'])
>>>>>>> 21e93cc3 (feat(Sistema de Atestados): Implementado opção para deletar solicitações que ainda não foram analisadas.)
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

        if not dados.get("solicitacao_id"):
            return (
                jsonify(
                    {"status": "error", "message": "ID da solicitação não fornecido."}
                ),
                400,
            )

        chaves_lista = {"vinculos", "vinculos_num", "situacao_vinculos"}
        
        dados_visualizar = {}
        for chave, valor in dados.items():
            if chave in chaves_lista:
                if valor and len(valor) == 1 and isinstance(valor[0], str) and valor[0].startswith('['):
                    try:
                        dados_visualizar[chave] = ast.literal_eval(valor[0])
                    except (ValueError, SyntaxError):
                        dados_visualizar[chave] = valor
                else:
                    dados_visualizar[chave] = valor if valor else []
            else:
                dados_visualizar[chave] = valor[0] if valor else None

        for index, v in enumerate(dados_visualizar["vinculos"]):
            
            situacao_vinculo_normalizado = (
                unicodedata.normalize(
                    "NFD", dados_visualizar["situacao_vinculos"][index].lower()
                )
                .encode("ascii", "ignore")
                .decode("utf-8")
            )
            
            if "temporario" in situacao_vinculo_normalizado:
                dados_visualizar["tipo_vinculo"] = "temporario"
                break
            
            else:
                dados_visualizar["tipo_vinculo"] = "efetivo/comissionado"
        
        data_justificativa = buscar_justificativas(
            int(dados_visualizar["solicitacao_id"])
        )

        if data_justificativa["status"] == "error":
            logging.error(
                f"{data_justificativa['message']} - {data_justificativa['traceback']}"
            )
            return (
                jsonify({"status": "error", "message": data_justificativa["message"]}),
                500,
            )

        justificativas = data_justificativa.get("data", [])

        # Locale do 'atualizado_em' das justificativas
        DIAS_SEMANA = {
            "Monday": "Segunda-feira",
            "Tuesday": "Terça-feira",
            "Wednesday": "Quarta-feira",
            "Thursday": "Quinta-feira",
            "Friday": "Sexta-feira",
            "Saturday": "Sábado",
            "Sunday": "Domingo",
        }

        MESES = {
            "January": "Janeiro",
            "February": "Fevereiro",
            "March": "Março",
            "April": "Abril",
            "May": "Maio",
            "June": "Junho",
            "July": "Julho",
            "August": "Agosto",
            "September": "Setembro",
            "October": "Outubro",
            "November": "Novembro",
            "December": "Dezembro",
        }

        for justificativa in justificativas:

            justificativa["autor"] = justificativa["autor"].title()
                
            date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')
            dia_ing = date_obj.strftime('%A')
            mes_ing = date_obj.strftime('%B')
            dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
            mes_pt = MESES.get(mes_ing, mes_ing)
        
            data_formatada = date_obj.strftime('%d')
            ano_formatado = date_obj.strftime('%Y')
            hora_formatada = date_obj.strftime('%H:%M')

            justificativa["atualizado_em"] = (
                f"{dia_pt}, {data_formatada} de {mes_pt} de {ano_formatado} às {hora_formatada}"
            )

        # Arquivos de atestado e comprovante de parentesco
        url_atestado = url_for(
            "sistema_de_atestados.visualizar_atestado",
            cpf=dados_visualizar["cpf"],
            solicitacao_id=dados_visualizar["solicitacao_id"],
        )

        url_comprovante_de_parentesco = url_for(
            "sistema_de_atestados.visualizar_comprovante_de_parentesco",
            cpf=dados_visualizar["cpf"],
            solicitacao_id=dados_visualizar["solicitacao_id"],
        )

        return jsonify(
            {
                "status": "success",
                "dados_visualizar": dados_visualizar,
                "justificativas": justificativas,
                "url_atestado": url_atestado,
                "url_comprovante_de_parentesco": url_comprovante_de_parentesco,
            }
        )

    except Exception as e:
        logging.error(
            f"Erro ao processar modal de visualização: {str(e)}\n{traceback.format_exc()}"
        )
        return (
            jsonify(
                {"status": "error", "message": "Erro interno ao carregar os dados."}
            ),
            500,
        )


@sistema_de_atestados_blueprint.route('/deletar_solicitacao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário")
def deletar_solicitacao_page():
    """
    Rota para deletar solicitação não analisada.
<<<<<<< HEAD

=======
    
>>>>>>> 21e93cc3 (feat(Sistema de Atestados): Implementado opção para deletar solicitações que ainda não foram analisadas.)
    Returns:
        Deleta a solicitação e retorna para o render_template da tela de consulta de solicitações.
    """

    try:
<<<<<<< HEAD
        solicitacao_id = request.form.get("solicitacao_id")

        deletar_solicitacao(session["servidor"]["cpf"], solicitacao_id)

        return redirect(
            url_for(f"sistema_de_atestados.solicitacao_page", **request.args)
        )

    except Exception as e:
        flash("Erro na rota de exclusão de solicitação.", "error")
        logging.error(
            f"Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.encaminhamento_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/solicitacao_analise", methods=["GET"])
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

        dados = buscar_solicitacao_analise(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))

@sistema_de_atestados_blueprint.route("/analisar_solicitacao", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 2", verifica_pasta_z=False)
def analisar_solicitacao_page():
    """
    Rota para a página de análise de solicitação de atestado.

    Returns:
        render_template: Template HTML da página de análise de solicitação.
    """

    try:

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)

            # formata data
            data_formatada = datetime.strptime(dados["data_inicio"][0], "%d/%m/%Y").strftime("%Y-%m-%d")
            
            meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
            
            dados["data_referencia"] = f"{meses[date.fromisoformat(data_formatada).month-1]}/{date.fromisoformat(data_formatada).year}"

            # Verifica limites de 18 atestados no a no e 3 atestados no mês para cadas vínculo na lista de vínculos
            lista_resultados_verificacao = []
            lista_tipos_vinculos = []
            for index, vinculo in enumerate(dados["vinculos_id"]):

                lista_resultados_verificacao.append(
                    verificar_limite_atestados(
                        dados["solicitacao_id"][0],
                        vinculo,
                        data_formatada,
                        dados["tempo_de_atestado"][0],
                        dados["tipo_periodo"][0],
                        dados["categoria"][0]
                    )
                )

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", dados["situacao_vinculos"][index].lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    lista_tipos_vinculos.append("temporario")
                else:
                    lista_tipos_vinculos.append("efetivo/comissionado")

            dados["limites_atestados"] = lista_resultados_verificacao
            dados["tipos_vinculos"] = lista_tipos_vinculos

            data_justificativa = buscar_justificativas(
                int(dados["solicitacao_id"][0])
            )

            if data_justificativa["status"] == "error":
                logging.error(
                    f"{data_justificativa['message']} - {data_justificativa['traceback']}"
                )
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_page", **request.args
                    )
                )

            justificativas = data_justificativa.get("data")

            # Locale do 'atualizado_em' das justificativas
            DIAS_SEMANA = {
                "Monday": "Segunda-feira",
                "Tuesday": "Terça-feira",
                "Wednesday": "Quarta-feira",
                "Thursday": "Quinta-feira",
                "Friday": "Sexta-feira",
                "Saturday": "Sábado",
                "Sunday": "Domingo",
            }

            MESES = {
                "January": "Janeiro",
                "February": "Fevereiro",
                "March": "Março",
                "April": "Abril",
                "May": "Maio",
                "June": "Junho",
                "July": "Julho",
                "August": "Agosto",
                "September": "Setembro",
                "October": "Outubro",
                "November": "Novembro",
                "December": "Dezembro",
            }

            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()
                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')

                dia_ing = date_obj.strftime('%A')
                mes_ing = date_obj.strftime('%B')
                dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                mes_pt = MESES.get(mes_ing, mes_ing)
            
                data_formatada = date_obj.strftime('%d')
                ano_formatado = date_obj.strftime('%Y')
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = (
                    f"{dia_pt}, {data_formatada} de {mes_pt} de {ano_formatado} às {hora_formatada}"
                )

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao.html",
                dados_analisar=dados,
                justificativas=justificativas,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_analise_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            resultado_analise = request.form.get("resultado_analise")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            status_analisar = analisar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                resultado_analise,
                justificativa,
            )

            if status_analisar["status"] == "error":
                logging.error(
                    f"{status_analisar['message']} - {status_analisar['traceback']}"
                )
                flash(status_analisar["message"], status_analisar["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_page", **request.args
                    )
                )

            return redirect(
                url_for("sistema_de_atestados.solicitacao_analise_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de análise de solicitacao.", "error")
        logging.error(
            f"Erro ao analisar solicitacao: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.solicitacao_analise_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/solicitacao_analise_folha", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def solicitacao_analise_folha_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados submetidas para análise da folha.

    Returns:
        render_template: Template HTML da página de solicitações para análise da folha.
    """

    try:

        hoje = date.today()

        dados = buscar_solicitacao_analise(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/consulta_solicitacao_analise_folha.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))
        
@sistema_de_atestados_blueprint.route("/analisar_solicitacao_folha", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def analisar_solicitacao_folha_page():
    """
    Rota para a página de análise de solicitação de atestado pela folha.

    Returns:
        render_template: Template HTML da página de análise da folha.
    """

    try:

        if request.method == "GET":

            dados = request.args.to_dict(flat=False)

            # formata data
            data_formatada = datetime.strptime(dados["data_inicio"][0], "%d/%m/%Y").strftime("%Y-%m-%d")
            
            meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"];
            
            dados["data_referencia"] = f"{meses[date.fromisoformat(data_formatada).month-1]}/{date.fromisoformat(data_formatada).year}"

            # Verifica limites de 18 atestados no a no e 3 atestados no mês para cadas vínculo na lista de vínculos
            lista_resultados_verificacao = []
            lista_tipos_vinculos = []
            for index, vinculo in enumerate(dados["vinculos_id"]):

                lista_resultados_verificacao.append(
                    verificar_limite_atestados(
                        dados["solicitacao_id"][0],
                        vinculo,
                        data_formatada,
                        dados["tempo_de_atestado"][0],
                        dados["tipo_periodo"][0],
                        dados["categoria"][0]
                    )
                )

                situacao_vinculo_normalizado = (
                    unicodedata.normalize(
                        "NFD", dados["situacao_vinculos"][index].lower()
                    )
                    .encode("ascii", "ignore")
                    .decode("utf-8")
                )

                if "temporario" in situacao_vinculo_normalizado:
                    lista_tipos_vinculos.append("temporario")
                else:
                    lista_tipos_vinculos.append("efetivo/comissionado")

            dados["limites_atestados"] = lista_resultados_verificacao
            dados["tipos_vinculos"] = lista_tipos_vinculos

            data_justificativa = buscar_justificativas(
                int(dados["solicitacao_id"][0])
            )

            if data_justificativa["status"] == "error":
                logging.error(
                    f"{data_justificativa['message']} - {data_justificativa['traceback']}"
                )
                flash(data_justificativa["message"], data_justificativa["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_folha_page", **request.args
                    )
                )

            justificativas = data_justificativa.get("data")

            # Locale do 'atualizado_em' das justificativas
            DIAS_SEMANA = {
                "Monday": "Segunda-feira",
                "Tuesday": "Terça-feira",
                "Wednesday": "Quarta-feira",
                "Thursday": "Quinta-feira",
                "Friday": "Sexta-feira",
                "Saturday": "Sábado",
                "Sunday": "Domingo",
            }

            MESES = {
                "January": "Janeiro",
                "February": "Fevereiro",
                "March": "Março",
                "April": "Abril",
                "May": "Maio",
                "June": "Junho",
                "July": "Julho",
                "August": "Agosto",
                "September": "Setembro",
                "October": "Outubro",
                "November": "Novembro",
                "December": "Dezembro",
            }

            for justificativa in justificativas:

                justificativa["autor"] = justificativa["autor"].title()

                
                date_obj = datetime.strptime(justificativa["atualizado_em"], '%a, %d %b %Y %H:%M:%S %Z')

                dia_ing = date_obj.strftime('%A')
                mes_ing = date_obj.strftime('%B')
                dia_pt = DIAS_SEMANA.get(dia_ing, dia_ing)
                mes_pt = MESES.get(mes_ing, mes_ing)
            
                data_formatada = date_obj.strftime('%d')
                ano_formatado = date_obj.strftime('%Y')
                hora_formatada = date_obj.strftime('%H:%M')

                justificativa["atualizado_em"] = (
                    f"{dia_pt}, {data_formatada} de {mes_pt} de {ano_formatado} às {hora_formatada}"
                )

            # Arquivos de atestado e comprovante de parentesco
            url_atestado = url_for(
                "sistema_de_atestados.visualizar_atestado",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            url_comprovante_de_parentesco = url_for(
                "sistema_de_atestados.visualizar_comprovante_de_parentesco",
                cpf=dados["cpf"][0],
                solicitacao_id=dados["solicitacao_id"][0],
            )

            return render_template(
                "sistema_de_atestados/solicitacao/analisar_solicitacao_folha.html",
                dados_analisar=dados,
                justificativas=justificativas,
                url_atestado=url_atestado,
                url_comprovante_de_parentesco=url_comprovante_de_parentesco,
                voltar_href=url_for("sistema_de_atestados.solicitacao_analise_folha_page"),
            )

        if request.method == "POST":
            solicitacao_id = request.form.get("solicitacao_id")
            resultado_analise = request.form.get("resultado_analise")

            justificativa = request.form.get("justificativa")
            if not justificativa:
                justificativa = None

            status_analisar = analisar_solicitacao(
                session["usuario"]["servidor_id"],
                solicitacao_id,
                resultado_analise,
                justificativa,
            )

            if status_analisar["status"] == "error":
                logging.error(
                    f"{status_analisar['message']} - {status_analisar['traceback']}"
                )
                flash(status_analisar["message"], status_analisar["status"])
                return redirect(
                    url_for(
                        "sistema_de_atestados.solicitacao_analise_folha_page", **request.args
                    )
                )

            return redirect(
                url_for("sistema_de_atestados.solicitacao_analise_folha_page", **request.args)
            )

    except Exception as e:
        flash("Erro na rota de análise de solicitacao.", "error")
        logging.error(
            f"Erro ao analisar solicitacao: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(
            url_for("sistema_de_atestados.solicitacao_analise_folha_page", **request.args)
        )

@sistema_de_atestados_blueprint.route("/aguardando_lancamento_folha", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def aguardando_lancamento_folha_page():
    """
    Rota para acessar a página de consulta de solicitações de atestados que estão aguardando lançamento no RHNet.

    Returns:
        render_template: Template HTML da página de solicitações aguardando lançamento no RHNet.
    """

    try:

        hoje = date.today()

        dados = buscar_aguardando_lancamento(session["usuario"]["servidor_id"])

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_solicitacoes = dados.get("data")

        return render_template(
            "sistema_de_atestados/solicitacao/lancar_rhnet.html",
            hoje=hoje,
            linhas_solicitacoes=linhas_solicitacoes,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(
            f"Erro ao buscar os dados das solicitações para análise: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))
    
@sistema_de_atestados_blueprint.route("/lancar_rhnet", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def lancar_rhnet():
    """
    Rota para lançar as solicitações no RHNet.
    """

    try:
        data = request.get_json()
        solicitacao_ids = data.get("solicitacao_ids", [])

        # Executa a lógica de lançamento no RHNet aqui
        # ...

        return jsonify({"status": "success", "message": f"{len(solicitacao_ids)} solicitação(ões) lançada(s) com sucesso!"})

    except Exception as e:
        flash("Erro ao buscar solicitações para análise.", "error")
        logging.error(f"Erro ao lançar no RHNet: {str(e)}\n{traceback.format_exc()}")

        return redirect(url_for("sistema_de_atestados.aguardando_lancamento_folha_page", **request.args))
=======
        solicitacao_id = request.form.get('solicitacao_id')

        deletar_solicitacao(solicitacao_id)

        return redirect(url_for(f'sistema_de_atestados.solicitacao_page', **request.args))
    
    except Exception as e:
        flash('Erro na rota de exclusão de solicitação.', 'error')
        logging.error(f'Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}')
        return redirect(url_for('sistema_de_atestados.encaminhamento_page', **request.args))
<<<<<<< HEAD
>>>>>>> 21e93cc3 (feat(Sistema de Atestados): Implementado opção para deletar solicitações que ainda não foram analisadas.)
=======
    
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
<<<<<<< HEAD
>>>>>>> 9d9692eb (feat(Sistema de Atestados): Implementação de página de consulta de solicitações para análise.)
=======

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
>>>>>>> 3c113593 (feat(Sistema de Atestados): Ajustes nos templates e implementação da tela de análise)
