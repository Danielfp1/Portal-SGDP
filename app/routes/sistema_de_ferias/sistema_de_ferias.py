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
    verificar_vinculos_por_cpf_service,
    criar_processo_sei_service,
    buscar_dados_ferias_por_processo_service,
    buscar_parcelas_lancadas_service,
    cadastrar_ferias_service,
    buscar_ferias_cadastradas_service,
    listar_automacoes_service,
)
from app.services.sistema_de_ferias.automacoes import (
    alterar_parcelas_service,
    blocos_de_assinatura,
    buscar_bloco,
    status_da_automacao,
    rotulo_da_etapa,
    referencia_padrao,
    etapas_da_tela,
    executar_etapas_service,
    consultar_bloco_service,
    alterar_disponibilizacao_bloco_service,
    retirar_assinados_do_bloco_service,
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
        flash("Erro na rota principal.", "error")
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
    """
        Rota para a página de consulta das férias já cadastradas nos processos SEI.

        - /consultar_ferias_sei?page=1&query=...&ano=...&status=... (GET)

        A busca, os filtros por ano do período aquisitivo e por status e a
        paginação são resolvidos pela API; aqui só repassamos os parâmetros
        da URL e devolvemos ao template o que veio de lá.

        Returns:
            render_template: Template HTML da página de consulta de férias SEI.
    """

    try:

        # A navegação pode chegar em page=0 pelo link "anterior" da primeira página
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

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar as férias cadastradas: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/editar_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def editar_ferias():
    """
    Endpoint acionado pelo lápis e pelo "Adicionar parcela" dos cartões de gozo,
    na página de consulta de férias.

    - /editar_ferias (POST)

    Recebe um período aquisitivo inteiro, com todas as suas parcelas de gozo (a
    editada ou a nova entre elas). Quando a edição apaga documentos da esteira no
    SEI, devolve "confirmar" com a lista, e a tela reenvia com "confirmado".
    """

    try:

        resultado = alterar_parcelas_service("editar", request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] in ("success", "confirmar") else 400)

    except Exception as e:
        logging.error("Erro ao editar o cadastro de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/excluir_ferias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def excluir_ferias():
    """
    Endpoint acionado pelo botão "Excluir" de uma parcela, na página de consulta de férias.

    - /excluir_ferias (POST): recebe {"ids": [...]} com as parcelas de gozo a excluir. Quando
      a exclusão apaga documentos da esteira no SEI, devolve "confirmar" com a lista, e a tela
      reenvia com "confirmado".
    """

    try:

        resultado = alterar_parcelas_service("excluir", request.get_json(), session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] in ("success", "confirmar") else 400)

    except Exception as e:
        logging.error("Erro ao excluir o cadastro de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

# =================================================================================================================================================================
# Automações
# =================================================================================================================================================================

@sistema_de_ferias_blueprint.route("/automacoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def automacoes_page():
    """
    Rota para a página de automações.

    - /automacoes (GET)

    Lista as solicitações que ainda não concluíram a esteira de automações, com
    o status e o resultado de cada etapa vindos do campo `automacoes`. O parâmetro
    `referencia` ("10/2026") escolhe a folha do lançamento; sem ele, a página abre na
    folha aberta ou na referência mais próxima dela.
    """

    try:

        # A esteira inteira: as opções do filtro e a referência padrão saem dela, e o filtro é aplicado aqui.
        data = listar_automacoes_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page"))

        # O status da esteira e o rótulo dele vão prontos para o template, que usa o status
        # no data-status da linha e o rótulo no badge.
        solicitacoes = [
            {
                **item,
                "automacao_status": status_da_automacao(item.get("automacoes")),
                "automacao_rotulo": rotulo_da_etapa(status_da_automacao(item.get("automacoes"))),
            }
            for item in data.get("solicitacoes") or []
        ]

        # As opções do filtro são as referências da esteira, sem "todas as referências". Escolha que não está
        # entre elas (nenhuma, ou referência que já saiu da esteira) dá lugar à padrão.
        referencias = data.get("referencias") or []
        valores = [item["referencia"] for item in referencias]
        referencia = request.args.get("referencia", "", type=str)

        if referencia not in valores:
            referencia = referencia_padrao(valores, data.get("folha_aberta")) or ""

        solicitacoes = [item for item in solicitacoes if item.get("referencia") == referencia]

        return render_template(
            "sistema_de_ferias/automacoes/automacoes.html",
            solicitacoes=solicitacoes,
            referencias=referencias,
            referencia=referencia,
            blocos=blocos_de_assinatura(),
            etapas=etapas_da_tela(),
            voltar_href=url_for("sistema_de_ferias.home_page"),
            # O Voltar fica na barra de ações da página, junto das automações.
            hide_btn_voltar=True,
        )

    except Exception as e:

        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar as automações de férias: ' + str(e) + '\n' + traceback.format_exc())

    return redirect(url_for("sistema_de_ferias.home_page"))

@sistema_de_ferias_blueprint.route("/automacoes/<acao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def executar_automacao(acao):
    """
    Endpoint acionado pelos botões da página de automações.

    - /automacoes/<acao> (POST): recebe {"ids": [...], "bloco": N} e executa a
      etapa em cada solicitação, devolvendo o resultado de cada uma. O `bloco`
      só é exigido pelas etapas que incluem a concessão ou o despacho no bloco
      de assinatura.

    As etapas do SEI chegam com uma solicitação por requisição; a do RHNet chega
    com o lote inteiro, porque abre um Chrome só para todas as parcelas.

    A elegibilidade é validada no servidor, registro a registro.
    """

    try:

        dados = request.get_json()
        ids = [int(item) for item in dados["ids"]]

        # Só blocos da lista da tela recebem documentos, qualquer que seja o número enviado.
        # Sem o bloco, nenhuma solicitação é tocada, em vez de todas registrarem o mesmo erro.
        opcoes = {}
        etapa = etapas_da_tela().get(acao)

        if etapa and etapa["exige_bloco"]:
            opcoes["bloco"] = buscar_bloco(dados.get("bloco"))

            if not opcoes["bloco"]:
                return jsonify({"status": "error", "message": "Selecione um bloco de assinatura válido."}), 400

            # Cada bloco recebe o documento de uma etapa só: concessão e despacho não se misturam.
            if opcoes["bloco"]["documento"] != acao:
                return jsonify({"status": "error", "message": f"O bloco {opcoes['bloco']['id']} não recebe o documento desta etapa."}), 400

        usuario_id = session['usuario']['id']

        return jsonify({
            "status": "success",
            "resultados": executar_etapas_service(acao, ids, usuario_id, opcoes),
        }), 200

    except Exception as e:
        logging.error("Erro ao executar a automação de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/automacoes/bloco/<int:id_bloco>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def consultar_bloco_automacoes(id_bloco):
    """
    Endpoint do botão "Ver bloco" da página de automações.

    - /automacoes/bloco/<id_bloco> (GET): devolve o resumo do bloco de assinatura
      no SEI (tipo, estado, unidades e quantos documentos já estão assinados).
    """

    try:

        if not buscar_bloco(id_bloco):
            return jsonify({"status": "error", "message": "Bloco não disponível nesta tela."}), 404

        resultado = consultar_bloco_service(id_bloco)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 502)

    except Exception as e:
        logging.error("Erro ao consultar o bloco de assinatura: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/automacoes/bloco/<int:id_bloco>/<operacao>", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def alterar_disponibilizacao_bloco(id_bloco, operacao):
    """
    Endpoint do botão de disponibilidade do modal do bloco.

    - /automacoes/bloco/<id_bloco>/disponibilizar (POST): disponibiliza o bloco
      para as unidades superiores configuradas nele no SEI.
    - /automacoes/bloco/<id_bloco>/cancelar_disponibilizacao (POST): cancela a
      disponibilização, para o bloco voltar a receber concessões.
    """

    try:

        if not buscar_bloco(id_bloco):
            return jsonify({"status": "error", "message": "Bloco não disponível nesta tela."}), 404

        resultado = alterar_disponibilizacao_bloco_service(id_bloco, operacao)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error("Erro ao alterar a disponibilização do bloco: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/automacoes/bloco/<int:id_bloco>/retirar_assinados", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def retirar_assinados_bloco(id_bloco):
    """
    Endpoint do botão "Retirar assinados" do modal do bloco.

    - /automacoes/bloco/<id_bloco>/retirar_assinados (POST): retira do bloco todos os
      documentos que já têm as assinaturas mínimas. O segmento fixo tem prioridade sobre
      o <operacao> da rota de disponibilização.
    """

    try:

        if not buscar_bloco(id_bloco):
            return jsonify({"status": "error", "message": "Bloco não disponível nesta tela."}), 404

        resultado = retirar_assinados_do_bloco_service(id_bloco)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error("Erro ao retirar os documentos assinados do bloco: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500
