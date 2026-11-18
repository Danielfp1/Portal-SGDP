# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session

# Imports locais
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.acessos_utils import get_nivel_acesso_usuario
from app.services.sistema_de_atestados.controle_permissoes_service import (
    buscar_unidades,
    buscar_servidores_unidade,
    cadastra_autorizacao,
    inclui_cadastrador,
    desautoriza_cadastro,
    remove_cadastrador,
)

################################################################################################################################################################################################
# Rotas de Cadastro de Atestados de Terceiros
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route("/controle_permissoes", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def controle_permissoes_page():
    """
    Página que renderiza e mostra as permissões de cada usuário da lotação do servidor
    Permite alterar a permissão 
    """

    try:
        # Busca informações relevantes para a consulta 
        nivel_acesso = get_nivel_acesso_usuario("Sistema de Atestados")
        mdl = request.args.get("mdl", "vazio")

        # Busca as unidades de acordo com o nivel do usuário
        response = buscar_unidades(session['servidor']['id'], nivel_acesso, session['modulacao']['unidade']['mdl'])

        if response["status"] == "error":
            flash(response["message"], response["status"])
            return redirect(url_for("sistema_de_atestados.home_page"))
        
        unidades = response["unidades"]

        if mdl == "vazio":
            mdl = response.get('mdl')

        # Busca os dados para alimentar o modal de autorização de cadastro via terceiros
        response = buscar_servidores_unidade(mdl)
        
        if response["status"] == "error":
            flash(response["message"], response["status"])
            return redirect(url_for("sistema_de_atestados.home_page"))

        servidores_unidade = response["dados"]

        # Cria uma flag para utilizar no jinja
        tem_autorizados = any(
            servidor["autorizado_cadastro_terceiro"]
            for servidor in servidores_unidade
        )

        tem_cadastradores = any(
            servidor["nivel"] > 1
            for servidor in servidores_unidade
        )

        return render_template("sistema_de_atestados/controle_permissoes/controle_permissoes.html", 
            unidade_atual=int(mdl), 
            unidades=unidades, 
            servidores=servidores_unidade,
            tem_autorizados=tem_autorizados,
            tem_cadastradores=tem_cadastradores,
            nivel_acesso=nivel_acesso
        )

    except Exception as e:
        flash(f"Não foi possível carregar página - {str(e)}", "error")
        return redirect(url_for("sistema_de_atestados.home_page"))

@sistema_de_atestados_blueprint.route("/autorizar_cadastro_terceiros", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def autorizar_cadastro_terceiros():
    """
    Endpoint responsável por cadastrar um servidor como apto á cadastro de terceiros
    """
    
    try:

        # Busca os dados vindo da requisição
        servidor_id = request.form.get("servidor_id")
        data_solicitacao = request.form.get("data_solicitacao")
        obs = request.form.get("observacao")
        mdl = request.form.get("mdl")

        if not servidor_id:
            flash("Precisa informar o servidor_id!", "error")
            return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

        response = cadastra_autorizacao(servidor_id, data_solicitacao, obs, session["usuario"]["id"])

        flash(response["message"], response["status"])

        return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))
    
    except Exception as e:
        flash(f"Não foi possivel autorizar o cadastro - {str(e)}")
        return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

@sistema_de_atestados_blueprint.route("/incluir_cadastrador", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def incluir_cadastrador():
    """
    Endpoint responsável por cadastrar um servidor como cadastrador de atestados para terceiros
    """

    # Busca os dados vindo da requisição
    servidor_id = request.form.get("servidor_id")
    mdl = request.form.get("mdl")

    if not servidor_id:
        flash("Precisa informar o servidor_id!", "error")
        return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

    response = inclui_cadastrador(servidor_id)

    flash(response["message"], response["status"])

    return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

@sistema_de_atestados_blueprint.route("/desautorizar_cadastro", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def desautorizar_cadastro():
    """
    Endpoint responsável por desautorizar um servidor de ter atestados cadastrados por terceiros
    """

    # Busca os dados vindo da requisição
    servidor_id = request.form.get("servidor_id_confirmar_exclusao")
    mdl = request.form.get("mdl")

    if not servidor_id:
        flash("Precisa informar o servidor_id!", "error")
        return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

    response = desautoriza_cadastro(servidor_id)

    flash(response["message"], response["status"])

    return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

@sistema_de_atestados_blueprint.route("/remover_cadastrador", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 3", verifica_pasta_z=False)
def remover_cadastrador():
    """
    Endpoint responsável por remover um cadastrador
    """

    # Busca os dados vindo da requisição
    servidor_id = request.form.get("servidor_id_confirmar_exclusao")
    mdl = request.form.get("mdl")

    if not servidor_id:
        flash("Precisa informar o servidor_id!", "error")
        return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))

    response = remove_cadastrador(servidor_id)

    flash(response["message"], response["status"])

    return redirect(url_for("sistema_de_atestados.controle_permissoes_page", mdl=mdl))