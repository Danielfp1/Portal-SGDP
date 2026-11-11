# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import date, datetime

# Imports de terceiros
from flask import flash, jsonify, redirect, request, url_for, render_template, send_file
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_atestados.sistema_de_atestados import (
    buscar_devolucoes,
    confirmar_analise_devolucao,
    buscar_devolucoes,
    retornar_devolucao_para_analise
)
from app.services.sistema_de_atestados.lancar_devolucoes_rhnet import incluir_devolucoes_rhnet

################################################################################################################################################################################################
# Rotas de Devoluções
################################################################################################################################################################################################

@sistema_de_atestados_blueprint.route("/aguardando_analise_devolucao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def aguardando_analise_devolucao_page():
    """
    Rota para acessar a página de consulta de devoluções de rubricas calculadas com base em dias completos de atestados de horas.

    Returns:
        render_template: Template HTML da página de devoluções de rubricas.
    """

    try:

        hoje = date.today()

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        dados = buscar_devolucoes("não analisada", page=page, per_page=per_page)

        if dados["status"] == "error":
            logging.error(f"{dados['message']} - {dados['traceback']}")
            flash(dados["message"], dados["status"])
            return redirect(url_for("sistema_de_atestados.home_page", **request.args))

        linhas_devolucoes = dict(
            sorted(dados.get("data").items(), key=lambda item: item[1]["nome"].upper())
        )
        pagination = dados.get("pagination")

        return render_template(
            "sistema_de_atestados/devolucao/analisar_devolucao.html",
            hoje=hoje,
            linhas_devolucoes=linhas_devolucoes,
            pagination=pagination,
            voltar_href=url_for("sistema_de_atestados.home_page"),
        )

    except Exception as e:
        flash("Erro ao buscar devoluções de rubricas.", "error")
        logging.error(
            f"Erro ao buscar os dados das devoluções de rubricas: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))
    
@sistema_de_atestados_blueprint.route("/analisar_devolucao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def analisar_devolucao():
    """
    Rota para analisar devoluções.
    """

    try:
        devolucoes = request.get_json().get("devolucoes", [])

        if not devolucoes:
            return jsonify({
                "status": "error",
                "message": "Nenhum registro foi enviado para lançamento."
            }), 400
        
        confirmar_analise_devolucao(devolucoes)

        return jsonify({"status": "success", "message": f"Devolução(ões) analisada(s) com sucesso!"})

    except Exception as e:
        flash("Erro ao analisar devoluções.", "error")
        logging.error(f"Erro ao analisar devoluções: {str(e)}\n{traceback.format_exc()}")

        return redirect(url_for("sistema_de_atestados.aguardando_analise_devolucao_page", **request.args))
    
@sistema_de_atestados_blueprint.route("/aguardando_lancamento_devolucao", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def aguardando_lancamento_devolucao_page():
    """
    Rota para acessar a página de consulta de devoluções de rubricas calculadas com base em dias completos de atestados de horas.

    Returns:
        render_template: Template HTML da página de devoluções de rubricas.
    """

    try:
        if request.method == "GET":

            hoje = date.today()

            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 10, type=int)

            dados = buscar_devolucoes("aguardando lançamento", page=page, per_page=per_page)

            if dados["status"] == "error":
                logging.error(f"{dados['message']} - {dados['traceback']}")
                flash(dados["message"], dados["status"])
                return redirect(url_for("sistema_de_atestados.home_page", **request.args))

            linhas_devolucoes = dict(
                sorted(dados.get("data").items(), key=lambda item: item[1]["nome"].upper())
            )
            pagination = dados.get("pagination")

            return render_template(
                "sistema_de_atestados/devolucao/lancar_devolucao.html",
                hoje=hoje,
                linhas_devolucoes=linhas_devolucoes,
                pagination=pagination,
                voltar_href=url_for("sistema_de_atestados.home_page"),
            )

        if request.method == "POST":
            devolucoes = request.get_json().get("devolucoes")
            
            if not devolucoes:
                return jsonify({
                    "status": "error",
                    "message": "Nenhum registro retornado para análise."
                }), 400

            retornar_devolucao_para_analise(devolucoes)

            return jsonify({"status": "success", "message": f"Devolução retornada para etapa de análise!"})

    except Exception as e:
        flash("Erro ao buscar devoluções de rubricas.", "error")
        logging.error(
            f"Erro ao buscar os dados das devoluções de rubricas: {str(e)}\n{traceback.format_exc()}"
        )
        return redirect(url_for("sistema_de_atestados.home_page", **request.args))

@sistema_de_atestados_blueprint.route("/lancar_devolucao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atestados", descricao_nivel_minimo="Usuário 4", verifica_pasta_z=False)
def lancar_devolucao():
    """
    Rota para lançar devoluções no RHNet.
    """

    try:
        devolucoes = request.get_json().get("devolucoes", [])

        if not devolucoes:
            return jsonify({
                "status": "error",
                "message": "Nenhum registro foi enviado para lançamento."
            }), 400
        
        num_sucessos = incluir_devolucoes_rhnet(devolucoes)

        return jsonify({"status": "success", "message": f"{num_sucessos} de {len(devolucoes)} devolução(ões) lançada(s) com sucesso!"})

    except Exception as e:
        logging.error(f"Erro ao lançar no RHNet: {str(e)}\n{traceback.format_exc()}")

        return redirect(url_for("sistema_de_atestados.aguardando_lancamento_devolucao_page", **request.args))
