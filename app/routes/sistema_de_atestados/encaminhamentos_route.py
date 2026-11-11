# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from flask import flash, jsonify, redirect, request, url_for, render_template 
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_atestados.encaminhamentos_service import (
    buscar_encaminhamento,
    buscar_unidades_encaminhamento,
    buscar_vinculos_por_nome,
    busca_vinculos_por_cpf,
    cadastrar_encaminhamento,
    editar_encaminhamento,
    deletar_encaminhamento,
    buscar_encaminhamento_excecao,
    cadastrar_encaminhamento_excecao,
    editar_encaminhamento_excecao,
    deletar_encaminhamento_excecao
)

################################################################################################################################################################################################
# Rotas de Encaminhamentos
################################################################################################################################################################################################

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
        logging.error(f"Erro ao buscar os dados de encaminhamentos: {str(e)}\n{traceback.format_exc()}")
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
        if request.method == "GET":

            data = buscar_unidades_encaminhamento()

            # Verifica se a requisição foi bem sucedida
            if data["status"] == "error":
                logging.error(f"{data['message']} - {data['traceback']}")
                flash(data["message"], data["status"])
                return redirect(
                    url_for("sistema_de_atestados.encaminhamento_page", **request.args)
                )

            unidades = data.get("unidades")

            return render_template(
                "sistema_de_atestados/encaminhamento/criar_encaminhamento.html",
                unidades=unidades,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_page"),
            )

        if request.method == "POST":
            unidade_lotacao_mdl = request.form.get("unidade_lotacao_mdl", default=None)
            unidade_superior_mdl = request.form.get("unidade_superior_mdl", default=None)
            vinculos_chefia_ids = request.form.getlist("vinculos_chefia_ids[]")

            status_cadastro = cadastrar_encaminhamento(unidade_lotacao_mdl, unidade_superior_mdl, vinculos_chefia_ids)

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
            vinculo_chefia_editado = request.args.getlist("vinculo_chefia_editado")
            vinculo_servidor_nome = request.args.getlist("vinculo_servidor_nome")
            unidade_responsavel = request.args.getlist("unidade_responsavel")
            unidade_superior_mdl = request.args.get("unidade_superior_editada", default=None, type=int)
            
            responsaveis = list(zip(vinculo_chefia_editado, vinculo_servidor_nome, unidade_responsavel))
            
            data = buscar_unidades_encaminhamento()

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
                responsaveis=responsaveis,
                vinculo_chefia_editado=vinculo_chefia_editado,
                vinculo_servidor_nome=vinculo_servidor_nome,
                unidade_responsavel=unidade_responsavel,
                index_unidade_superior=index_unidade_superior,
                unidade_superior_editada=unidade_superior_mdl,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_page"),
            )

        if request.method == "POST":
            encaminhamento_id = request.form.get("encaminhamento_id")
            unidade_lotacao_mdl = request.form.get("unidade_lotacao_mdl")
            vinculos_chefia_ids = request.form.getlist("vinculos_chefia_ids[]")
            vinculos_chefia_id_antigos = request.form.getlist("vinculos_chefia_id_antigos[]")
            unidade_superior_mdl = request.form.get("unidade_superior_mdl")

            status_editar = editar_encaminhamento(
                encaminhamento_id,
                unidade_lotacao_mdl,
                vinculos_chefia_ids,
                vinculos_chefia_id_antigos,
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
# Rotas de Encaminhamento Exceção
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route('/encaminhamento_excecao', methods=['GET'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def encaminhamento_excecao_page():
    try:
        
        dados = buscar_encaminhamento_excecao()
        
        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))
        
        encaminhamentos = dados.get("dados")
        
        return render_template(
            "sistema_de_atestados/encaminhamento/consultar_encaminhamento_excecao.html",
            encaminhamentos=encaminhamentos,
            voltar_href=url_for("sistema_de_atestados.home_page")
        )

    except Exception as e:
        flash("Erro ao buscar os encaminhamentos exceção.", "error")
        logging.error(f"Erro ao buscar os dados de encaminhamentos exceção: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))

@sistema_de_atestados_blueprint.route('/criar_encaminhamento_excecao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def criar_encaminhamento_excecao_page():

    try:
        if request.method == "GET":
            dados = buscar_unidades_encaminhamento()

            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))

            unidades = dados.get("unidades")

            return render_template(
                "sistema_de_atestados/encaminhamento/criar_encaminhamento_excecao.html",
                unidades=unidades,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_excecao_page")
            )

        if request.method == "POST":
            dados = request.form.to_dict()

            status_cadastro = cadastrar_encaminhamento_excecao(dados["vinculo_id"], dados["unidade_id"])

            if status_cadastro["status"] == "error":
                logging.error(f"{status_cadastro['message']} - {status_cadastro['traceback']}")
                flash(status_cadastro["message"], status_cadastro["status"])
                return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))
            
            return redirect(url_for(f"sistema_de_atestados.encaminhamento_excecao_page", **request.args))
        
    except Exception as e:
        flash("Erro na rota de criação de encaminhamento exceção.", "error")
        logging.error(f"Erro ao criar encaminhamento exceção: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))

@sistema_de_atestados_blueprint.route('/editar_encaminhamento_excecao', methods=['GET', 'POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def editar_encaminhamento_excecao_page():

    try:
        if request.method == "GET":
            dados = request.args.to_dict()

            dados['unidade_mdl'] = int(dados['unidade_mdl'])

            dados_unidades = buscar_unidades_encaminhamento()

            if dados_unidades["status"] == "error":
                logging.error(f"{dados_unidades['message']} - {dados_unidades['traceback']}")
                flash(dados_unidades["message"], dados_unidades["status"])
                return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))
            
            unidades = dados_unidades.get("unidades")

            return render_template(
                "sistema_de_atestados/encaminhamento/editar_encaminhamento_excecao.html",
                dados=dados,
                unidades=unidades,
                voltar_href=url_for("sistema_de_atestados.encaminhamento_excecao_page"),
            )

        if request.method == "POST":

            dados = request.form.to_dict()

            status_editar = editar_encaminhamento_excecao(dados["encaminhamento_id"], dados["vinculo_id"], dados["unidade_id"])

            if status_editar["status"] == "error":
                logging.error(f"{status_editar['message']} - {status_editar['traceback']}")
                flash(status_editar["message"], status_editar["status"])
                return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))

            return redirect(url_for(f"sistema_de_atestados.encaminhamento_excecao_page", **request.args))
                    
    except Exception as e:
        flash("Erro na rota de edição de encaminhamento exceção.", "error")
        logging.error(f"Erro ao editar encaminhamento exceção: {str(e)}\n{traceback.format_exc()}")
        return redirect( url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))

@sistema_de_atestados_blueprint.route('/deletar_encaminhamento_excecao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Desenvolvedor", verifica_pasta_z=False)
def deletar_encaminhamento_excecao_page():

    try:
        encaminhamento_id = request.form.get("encaminhamento_id")

        status_deletar = deletar_encaminhamento_excecao(encaminhamento_id)

        if status_deletar["status"] == "error":
            logging.error(f"{status_deletar['message']} - {status_deletar['traceback']}")
            flash(status_deletar["message"], status_deletar["status"])
            return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))

        return redirect(url_for(f"sistema_de_atestados.encaminhamento_excecao_page", **request.args))

    except Exception as e:
        flash("Erro na rota de exclução de encaminhamento exceção.", "error")
        logging.error(f"Erro ao deletar encaminhamento exceção: {str(e)}\n{traceback.format_exc()}")
        return redirect(url_for("sistema_de_atestados.encaminhamento_excecao_page", **request.args))
