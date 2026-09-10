# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.services.sistema_de_ferias.sistema_de_ferias import (
    buscar_processos_sei_service,
    buscar_dados_ferias_por_processo_service,
    cadastrar_ferias_service,
    buscar_ferias_cadastradas_service,
    verificar_vinculos_por_cpf_service,
    editar_ferias_service,
    excluir_ferias_service,
    # Extração dos processos pela API: modelo desativado, mantido para poder
    # voltar a ele em atualizar_processos_sei(). Ver a docstring daquela rota.
    atualizar_processos_sei_service,  # noqa: F401
)
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei_sufop import atualizar_processos_sei_sufop
from app.utils.sei_API_utils import requisicao_consultar_processo, requisicao_gerar_processo

from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_ferias_blueprint = Blueprint('sistema_de_ferias', __name__)

# ID da unidade da SUFOP no SEI (sufixo numérico da sigla SEDUC/SUFOP-06630)
ID_UNIDADE_SUFOP = "06630"

# ---------------------------------------------------------------------------
# Classificação do processo de férias no SEI, usada por criar_processo_sei().
#
# PREENCHER ANTES DE USAR O BOTÃO "CRIAR". Enquanto ID_TIPO_PROCEDIMENTO_FERIAS
# estiver vazio a rota recusa a criação: um processo aberto com o tipo errado
# vira registro oficial no SEI e não se desfaz com um clique.
#
# Os ids saem do próprio SEI e podem ser consultados pelos endpoints
# /api/sei_api/listar_tipos_procedimentos e /api/sei_api/listar_hipoteses_legais.
# ---------------------------------------------------------------------------
ID_TIPO_PROCEDIMENTO_FERIAS = "217"     # id do tipo de processo de férias
NIVEL_ACESSO_FERIAS = "0"            # 0 público, 1 restrito, 2 sigiloso
ID_HIPOTESE_LEGAL_FERIAS = ""        # obrigatório quando o nível de acesso não é público

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_ferias_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do sistema de férias.

    - /home (GET) - Rota para a página inicial do sistema de férias.

    Returns:
        render_template: Template HTML da página inicial do sistema de férias.
    """

    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Férias")

    # Registra o log de acesso ao sistema
    # registrar_log(tipo="info", mensagem=f"Usuário {session['servidor']['nome']} acessou o sistema de férias")

    # Renderiza a página
    return render_template("sistema_de_ferias/home/home.html", nivel_acesso=nivel_acesso)

@sistema_de_ferias_blueprint.route("/processos_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def processos_sei_page():
    """
        Rota para a página de processos SEI.
    
        - / (GET) - Rota para a página de validação de férias coletivas.
    
        Returns:
            render_template: Template HTML da página de cadastro de férias.
    """
    
    try:
        data =  buscar_processos_sei_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))
        
        return render_template(
            "sistema_de_ferias/processos_sei/processos_sei.html",
            processos=data["processos"],
            quantidade=data["quantidade"],
        )

    except Exception as e:

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/processos_sei/atualizar", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def atualizar_processos_sei():
    """
    Endpoint acionado pelo botão "Atualizar" da página de Processos SEI.

    - /processos_sei/atualizar (POST)

    Extrai do SEI os processos abertos da unidade SEDUC/SUFOP-06630 e
    sincroniza a tabela SGDP_PROCESSOS_SEI apenas para essa unidade.

    Existem dois modelos de extração, e apenas um fica ativo por vez:

    1. ATIVO — webscraping local com Selenium, em atualizar_processos_sei_sufop().
       Abre o SEI, lê os processos abertos da SUFOP e escreve direto no banco.
    2. DESATIVADO — atualizar_processos_sei_service(), que delega a extração
       para a API (onde ela é feita pelo webservice do SEI).

    Para alternar entre os dois, inverta qual das duas linhas está comentada
    dentro do try abaixo. O resto da rota serve aos dois casos.
    """

    try:

        # --- Modelo ATIVO: webscraping local (Selenium) ---------------------
        resultado = atualizar_processos_sei_sufop()

        # --- Modelo DESATIVADO: extração pela API ---------------------------
        # resultado = atualizar_processos_sei_service()

        return jsonify({"status": "success", **resultado}), 200

    except Exception as e:
        logging.error("Erro ao atualizar os processos SEI da SUFOP: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao atualizar os processos SEI."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/verificar_vinculos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def verificar_vinculos_por_cpf():
    """
    Endpoint acionado pelo modal "Criar processo" da página de Processos SEI.

    - /processos_sei/verificar_vinculos?cpf=... (GET)

    Recebe o CPF de um servidor e retorna os vínculos dele com a indicação
    de quais já possuem um processo de férias associado e quais ainda não.
    """

    try:

        cpf = request.args.get("cpf")

        if not cpf:
            return jsonify({"status": "error", "message": "Informe um CPF."}), 400

        resultado = verificar_vinculos_por_cpf_service(cpf)

        if resultado["status"] != "success":
            return jsonify(resultado), 404

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao verificar vínculos por CPF: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/criar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def criar_processo_sei():
    """
    Endpoint acionado pelo botão "Criar" do modal "Criar processo".

    - /processos_sei/criar_processo (POST): recebe {"cpf", "vinculo", "nome"},
      abre no SEI o processo de férias do servidor na unidade
      SEDUC/SUFOP-06630 e devolve o número gerado.

    O processo nasce aberto na própria SUFOP. Ele passa a aparecer na lista de
    Processos SEI depois do botão "Atualizar", e a ligação com o vínculo em
    SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS é criada pela API no primeiro cadastro
    de férias, pelo par CPF + vínculo.
    """

    try:

        dados = request.get_json(silent=True) or {}
        cpf = (dados.get("cpf") or "").strip()
        vinculo = str(dados.get("vinculo") or "").strip()
        nome = (dados.get("nome") or "").strip()

        if not cpf or not vinculo:
            return jsonify({"status": "error", "message": "Informe o CPF e o vínculo do servidor."}), 400

        # Guarda de segurança: sem a classificação definida, não se cria nada.
        if not ID_TIPO_PROCEDIMENTO_FERIAS:
            return jsonify({
                "status": "error",
                "message": "Tipo de processo de férias ainda não configurado no Portal. "
                           "Defina ID_TIPO_PROCEDIMENTO_FERIAS antes de usar este botão.",
            }), 501

        payload = {
                    "IdUnidade": ID_UNIDADE_SUFOP,
                    "Procedimento": {
                        "IdTipoProcedimento": ID_TIPO_PROCEDIMENTO_FERIAS,
                        "Especificacao": f"FÉRIAS - {nome} - VÍNCULO {vinculo}".strip(),
                        "Assuntos": [],
                        "NivelAcesso": NIVEL_ACESSO_FERIAS,
                        "IdHipoteseLegal": ID_HIPOTESE_LEGAL_FERIAS
                    },
                    # Documentos: []
                }

        response = requests_session.post(
            'https://sgdp.educacao.go.gov.br/api/sei_api/gerar_procedimento',
            json=payload
        )

        resposta = response.json() if response.content else {}

        if resposta.get("status") != "success":
            logging.error(
                "A API do SEI não gerou o processo de férias do vínculo "
                f"{vinculo}: {resposta.get('message')} {resposta.get('traceback')}")

            return jsonify({"status": "error", "message": "Não foi possível criar o processo no SEI."}), 502

        processo = (resposta.get("data") or {}).get("ProcedimentoFormatado")

        if not processo:
            return jsonify({"status": "error", "message": "O SEI não devolveu o número do processo criado."}), 502

        return jsonify({
            "status": "success",
            "processo": processo,
            "message": f"Processo {processo} criado no SEI.",
        }), 200

    except Exception as e:
        logging.error("Erro ao criar o processo no SEI: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao criar o processo."}), 500

@sistema_de_ferias_blueprint.route("/get_link_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def get_link_processo():
    """
    Retorna a URL de acesso do protocolo no SEI para que o cliente possa abri-lo
    em uma nova janela.

    - /get_link_processo (POST): recebe {"processo": "..."} e devolve o LinkAcesso.

    Consulta a API do SEI em /api/sei_api/consultar_processo, que responde no
    """

    dados = request.get_json(silent=True) or {}
    protocolo = (dados.get("processo") or "").strip()

    if not protocolo:
        return jsonify({"status": "error", "message": "Número do processo não informado."}), 400

    try:
        # Consulta o protocolo na API do SEI para recuperar o link de acesso
        response_documento = requisicao_consultar_processo(ID_UNIDADE_SUFOP, protocolo)
        response_documento_data = response_documento.json() if response_documento.content else {}

        if response_documento_data.get("status") != "success":
            logging.error(
                "A API do SEI não retornou sucesso ao consultar o protocolo "
                f"{protocolo}: {response_documento_data.get('message')}")
            
            return jsonify({"status": "error", "message": "Não foi possível consultar o protocolo no SEI."}), 502

        link_processo = (response_documento_data.get("data") or {}).get("LinkAcesso")

        if link_processo:
            return jsonify({"status": "success", "link": link_processo}), 200

        return jsonify({"status": "error", "message": "Link do processo não encontrado."}), 404

    except Exception as e:
        logging.error("Erro ao recuperar o link do processo: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro ao recuperar o link do processo."}), 500

@sistema_de_ferias_blueprint.route("/consultar_ferias_sei")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def consultar_ferias_sei_page():
    """
        Rota para a página de consulta das férias já cadastradas nos processos SEI.

        - /consultar_ferias_sei (GET)

        Returns:
            render_template: Template HTML da página de consulta de férias SEI.
    """

    try:
        
        data = buscar_ferias_cadastradas_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))

        return render_template(
            "sistema_de_ferias/consultar_ferias_sei/consultar_ferias_sei.html",
            ferias=data["ferias_cadastradas"],
        )

    except Exception as e:

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar as férias cadastradas: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/buscar_dados_ferias_por_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def buscar_dados_ferias_por_processo():
    """
    Endpoint para buscar dados do servidor atraves do processo informado.
    """
    try:
        
        processo = request.args.get("processo")
        
        # Executa o service
        resultado = buscar_dados_ferias_por_processo_service(processo)
        
        # Retorna a resposta em formato JSON para o JavaScript
        if resultado["status"] != "success":
            return jsonify(resultado), 404
        
        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao buscar os dados do servidor: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500
    
@sistema_de_ferias_blueprint.route("/cadastrar_ferias",methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias",descricao_nivel_minimo="Usuário")
def cadastrar_ferias():
    """
    Endpoint responsável por cadastrar as férias.

    - /cadastrar_ferias (POST)

    Recebe os dados do formulário e encaminha
    para o service responsável pela comunicação
    com a API.
    """

    try:

        dados = request.get_json(silent=True)

        if not dados:
            return jsonify({"status": "error","message": "Nenhum dado foi enviado."}), 400

        resultado = cadastrar_ferias_service(dados, session['usuario']['id'])

        if resultado["status"] != "success":
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao cadastrar férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/editar_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def editar_ferias():
    """
    Endpoint acionado pelo botão "Editar" da página de consulta de férias.

    - /editar_ferias (POST)

    Recebe um período aquisitivo inteiro, com todas as suas parcelas de gozo,
    e encaminha para o service responsável pela comunicação com a API:

        {
            "id": <id do registro clicado>,
            "cpf": "...", "nome": "...", "vinculo": "...",
            "processo": "...", "observacao": "...",
            "inicio_aquisitivo": "2024-01-01", "fim_aquisitivo": "2024-12-30",
            "parcelas": [
                {"id": 12, "parcela": 1, "pg_inicio": "...", "pg_fim": "...", "dias": 15},
                {"id": null, "parcela": 2, "pg_inicio": "...", "pg_fim": "...", "dias": 15}
            ],
            "parcelas_removidas": [13]
        }
    """

    try:

        dados = request.get_json(silent=True)

        if not dados:
            return jsonify({"status": "error", "message": "Nenhum dado foi enviado."}), 400

        if not dados.get("id"):
            return jsonify({"status": "error", "message": "Registro não identificado."}), 400

        resultado = editar_ferias_service(dados, session['usuario']['id'])

        if resultado["status"] != "success":
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao editar o cadastro de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/excluir_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def excluir_ferias():
    """
    Endpoint acionado pelo botão "Excluir" da página de consulta de férias.

    - /excluir_ferias (POST): recebe {"ids": [...]} com as parcelas de um
      período aquisitivo e apaga todas definitivamente.

    A tabela mostra uma linha por período aquisitivo, e não por parcela, então
    o botão apaga o conjunto inteiro.
    """

    try:

        dados = request.get_json(silent=True) or {}
        ferias_ids = dados.get("ids") or []

        if not ferias_ids:
            return jsonify({"status": "error", "message": "Registro não identificado."}), 400

        resultado = excluir_ferias_service(ferias_ids, session['usuario']['id'])

        if resultado["status"] != "success":
            return jsonify(resultado), 400

        return jsonify(resultado), 200

    except Exception as e:
        logging.error("Erro ao excluir o cadastro de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500