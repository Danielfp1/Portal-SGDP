# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, flash, get_template_attribute, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.services.sistema_de_ferias.sistema_de_ferias import (
    buscar_processos_sei_service,
    verificar_vinculos_por_cpf_service,
    criar_processo_sei_service,
    buscar_dados_ferias_por_processo_service,
    buscar_parcelas_lancadas_service,
    cadastrar_ferias_service,
    buscar_ferias_cadastradas_service,
)
from app.services.sistema_de_ferias.automacoes import (
    alterar_parcelas_service,
    listar_esteira_service,
    executar_etapas_service,
    bloco_service,
)
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei_sufop import atualizar_processos_sei_sufop
from app.utils.sei_API_utils import requisicao_consultar_processo

# =================================================================================================================================================================
# Blueprint
# =================================================================================================================================================================

sistema_de_ferias_blueprint = Blueprint('sistema_de_ferias', __name__)

# =================================================================================================================================================================
# Home
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def home_page():
    """Página inicial do Sistema de Férias, com os cards do nível de acesso do usuário."""

    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias")

    return render_template("sistema_de_ferias/home/home.html", nivel_acesso=nivel_acesso)

# =================================================================================================================================================================
# Abrir o processo no SEI (Processos SEI e consulta de férias)
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/get_link_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def get_link_processo():
    """Devolve o LinkAcesso do processo no SEI, que a tela abre numa janela pop-up. Recebe {"processo": "..."}."""

    try:
        protocolo = request.get_json()["processo"]

        # Consulta o processo na API do SEI para pegar o link de acesso
        response = requisicao_consultar_processo("06630", protocolo)
        dados = response.json() if response.content else {}

        if dados.get("status") != "success":
            logging.error(f"A API do SEI não retornou sucesso ao consultar o protocolo {protocolo}: {dados.get('message')}")
            return jsonify({"status": "error", "message": "Não foi possível consultar o protocolo no SEI."}), 502

        link_processo = (dados.get("data") or {}).get("LinkAcesso")

        if link_processo:
            return jsonify({"status": "success", "link": link_processo}), 200

        return jsonify({"status": "error", "message": "Link do processo não encontrado."}), 404

    except Exception as e:
        logging.error(f"Erro ao recuperar o link do processo: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro ao recuperar o link do processo."}), 500

# =================================================================================================================================================================
# Processos SEI e cadastro de férias
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/processos_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def processos_sei_page():
    """Página de Processos SEI: repassa à API a busca, o filtro de atribuição e a página que vêm na URL."""

    try:
        # Página 0 ou negativa digitada na URL vira a 1
        page = max(request.args.get("page", 1, type=int), 1)
        query = request.args.get("query", "", type=str)
        atribuicao = request.args.get("atribuicao", "", type=str)

        data = buscar_processos_sei_service(page=page, page_size=10, query=query, atribuicao=atribuicao)

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))

        return render_template(
            "sistema_de_ferias/processos_sei/processos_sei.html",
            processos=data["processos"],
            atribuicoes=data["atribuicoes"],
            page=data["page"],
            pages=data["pages"],
            total=data["total"],
            query=query,
            atribuicao=atribuicao,
            voltar_href=url_for("sistema_de_ferias.home_page"),
        )

    except Exception as e:
        flash("Não foi possível abrir a página de Processos SEI. Tente novamente.", "error")
        logging.error(f"Erro ao abrir a página de Processos SEI: {e}\n{traceback.format_exc()}")

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/processos_sei/atualizar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def atualizar_processos_sei():
    """Botão "Atualizar": troca o lote do dia da SUFOP em SGDP_PROCESSOS_SEI pelos processos abertos no SEI, pelo webservice."""

    try:
        resultado = atualizar_processos_sei_sufop()

        return jsonify({"status": "success", **resultado}), 200

    except Exception as e:
        logging.error(f"Erro ao atualizar os processos SEI da SUFOP: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao atualizar os processos SEI."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/verificar_vinculos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def verificar_vinculos_por_cpf():
    """Vínculos do servidor pelo CPF (?cpf=...), com o processo de férias de cada um. Modais "Criar processo" e de cadastro."""

    try:
        resultado = verificar_vinculos_por_cpf_service(request.args.get("cpf"))

        return jsonify(resultado), (200 if resultado["status"] == "success" else 404)

    except Exception as e:
        logging.error(f"Erro ao verificar vínculos por CPF: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/criar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def criar_processo_sei():
    """
    Botão "Criar" do modal "Criar processo": abre o processo no SEI, inclui o ofício e liga o processo ao vínculo. Recebe
    {"cpf", "vinculo", "nome", "cargo", "lotacao"}.
    """

    try:
        resultado = criar_processo_sei_service(request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] == "success" else 502)

    except Exception as e:
        logging.error(f"Erro ao criar o processo no SEI: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao criar o processo."}), 500

@sistema_de_ferias_blueprint.route("/buscar_dados_ferias_por_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def buscar_dados_ferias_por_processo():
    """Servidor e períodos aquisitivos do vínculo ligado ao processo (?processo=...), para o modal de cadastro."""

    try:
        resultado = buscar_dados_ferias_por_processo_service(request.args.get("processo"))

        # Processo sem vínculo é sucesso com a lista vazia: o erro aqui é falha da API, e não "processo sem vínculo".
        return jsonify(resultado), (200 if resultado["status"] == "success" else 500)

    except Exception as e:
        logging.error(f"Erro ao buscar os dados do servidor: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/parcelas_lancadas", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def buscar_parcelas_lancadas():
    """
    Parcelas do período aquisitivo já lançadas no RHNet (?cpf, vinculo, inicio_aquisitivo, fim_aquisitivo). O modal de
    cadastro as mostra bloqueadas.
    """

    try:
        resultado = buscar_parcelas_lancadas_service(
            cpf=request.args.get("cpf"),
            vinculo=request.args.get("vinculo"),
            inicio_aquisitivo=request.args.get("inicio_aquisitivo"),
            fim_aquisitivo=request.args.get("fim_aquisitivo"),
        )

        return jsonify(resultado), (200 if resultado["status"] == "success" else 404)

    except Exception as e:
        logging.error(f"Erro ao buscar parcelas já lançadas: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/cadastrar_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def cadastrar_ferias():
    """Botão "Cadastrar" do modal de cadastro: grava o período aquisitivo com as parcelas de gozo."""

    try:
        resultado = cadastrar_ferias_service(request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error(f"Erro ao cadastrar férias: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

# =================================================================================================================================================================
# Consulta de férias
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/consultar_ferias_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def consultar_ferias_sei_page():
    """Página de consulta de férias: repassa à API a busca, os filtros de ano e de status e a página que vêm na URL."""

    try:
        # Página 0 ou negativa digitada na URL vira a 1
        page = max(request.args.get("page", 1, type=int), 1)
        query = request.args.get("query", "", type=str)
        ano = request.args.get("ano", "", type=str)
        status = request.args.get("status", "", type=str)

        data = buscar_ferias_cadastradas_service(page=page, page_size=10, query=query, ano=ano, status=status)

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))

        return render_template(
            "sistema_de_ferias/consultar_ferias_sei/consultar_ferias_sei.html",
            ferias=data["ferias_cadastradas"],
            anos=data["anos"],
            status_disponiveis=data["status_disponiveis"],
            page=data["page"],
            pages=data["pages"],
            total=data["total"],
            query=query,
            ano=ano,
            status=status,
            voltar_href=url_for("sistema_de_ferias.home_page"),
        )

    except Exception as e:
        flash("Não foi possível abrir a consulta de férias. Tente novamente.", "error")
        logging.error(f"Erro ao buscar as férias cadastradas: {e}\n{traceback.format_exc()}")

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/editar_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def editar_ferias():
    """
    Lápis e "Adicionar parcela" dos cartões da consulta: recebe o período aquisitivo inteiro, com todas as parcelas. Quando
    a edição apaga documentos da esteira no SEI, devolve "confirmar" com a lista, e a tela reenvia com "confirmado".
    """

    try:
        resultado = alterar_parcelas_service("editar", request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] in ("success", "confirmar") else 400)

    except Exception as e:
        logging.error(f"Erro ao editar o cadastro de férias: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/excluir_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def excluir_ferias():
    """
    Botão "Excluir" de uma parcela da consulta: recebe {"ids": [...]}. Quando a exclusão apaga documentos da esteira no
    SEI, devolve "confirmar" com a lista, e a tela reenvia com "confirmado".
    """

    try:
        resultado = alterar_parcelas_service("excluir", request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] in ("success", "confirmar") else 400)

    except Exception as e:
        logging.error(f"Erro ao excluir o cadastro de férias: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

# =================================================================================================================================================================
# Automações
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/automacoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def automacoes_page():
    """Página de automações: a esteira na referência escolhida em ?referencia= ("todas", "10/2026"...), ou na padrão."""

    try:
        data = listar_esteira_service(request.args.get("referencia", "", type=str))

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page"))

        return render_template(
            "sistema_de_ferias/automacoes/automacoes.html",
            solicitacoes=data["solicitacoes"],
            referencias=data["referencias"],
            referencia=data["referencia"],
            voltar_href=url_for("sistema_de_ferias.home_page"),
            # O Voltar fica na barra de ações da página, junto das automações.
            hide_btn_voltar=True,
        )

    except Exception as e:
        flash("Não foi possível abrir a página de automações. Tente novamente.", "error")
        logging.error(f"Erro ao buscar as automações de férias: {e}\n{traceback.format_exc()}")

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/automacoes/<acao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def executar_automacao(acao):
    """
    Botões da página de automações: recebe {"ids": [...], "bloco": N} e devolve o resultado da etapa em cada solicitação.
    As etapas do SEI chegam com uma solicitação por requisição; a do RHNet chega com o lote inteiro.
    """

    try:
        dados = request.get_json()
        resultado = executar_etapas_service(acao, dados["ids"], dados.get("bloco"), session['usuario']['id'])

        # As células da linha voltam renderizadas pelas mesmas macros da página, e a tela só troca o HTML delas.
        celula_etapa = get_template_attribute("sistema_de_ferias/automacoes/_macros.html", "celula_etapa")
        badge_status = get_template_attribute("sistema_de_ferias/automacoes/_macros.html", "badge_status")

        # A linha cujo registro não foi relido fica como estava. A coluna do encaminhamento mostra a atribuição da GEAPGP.
        for item in resultado.get("resultados") or []:
            automacoes = item.get("automacoes")

            if automacoes:
                item["celulas"] = {
                    "status": str(badge_status(item["status"], item["rotulo"])),
                    "concessao": str(celula_etapa(automacoes.get("concessao"))),
                    "despacho": str(celula_etapa(automacoes.get("despacho"))),
                    "encaminhamento": str(celula_etapa(automacoes.get("encaminhamento") or automacoes.get("atribuicao"))),
                    "rhnet": str(celula_etapa(automacoes.get("rhnet"))),
                }

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error(f"Erro ao executar a automação de férias: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/automacoes/bloco/<int:id_bloco>/<operacao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def bloco_automacoes(id_bloco, operacao):
    """
    Modal "Ver bloco": consulta o bloco de assinatura no SEI ("consultar") ou faz nele a operação do botão
    ("disponibilizar", "cancelar_disponibilizacao" ou "retirar_assinados").
    """

    try:
        resultado = bloco_service(id_bloco, operacao)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error(f"Erro no bloco de assinatura: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500
