# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, url_for, render_template, session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.services.sistema_de_ferias.automacoes import (
    ETAPAS,
    ROTULOS,
    BLOCOS,
    buscar_bloco,
    status_da_automacao,
    executar_etapa_service,
    consultar_bloco_service,
    alterar_disponibilizacao_bloco_service,
)
from app.services.sistema_de_ferias.sistema_de_ferias import (
    buscar_processos_sei_service,
    # Extração dos processos pela API: modelo desativado, mantido para poder
    # voltar a ele em atualizar_processos_sei(). Ver a docstring daquela rota.
    atualizar_processos_sei_service,  # noqa: F401
    verificar_vinculos_por_cpf_service,
    vincular_processo_service,
    buscar_dados_ferias_por_processo_service,
    buscar_parcelas_lancadas_service,
    validar_documento_sei_service,
    cadastrar_ferias_service,
    buscar_ferias_cadastradas_service,
    editar_ferias_service,
    excluir_ferias_service,
    listar_automacoes_service,
)
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei_sufop import atualizar_processos_sei_sufop
from app.utils.sei_API_utils import requisicao_consultar_processo

from app.config.requests import requests_session

################################################################################################################################################################################################
# Blueprint e constantes
################################################################################################################################################################################################

sistema_de_ferias_blueprint = Blueprint('sistema_de_ferias', __name__)

# Base da API do SEI. Os dois passos da criação — gerar o processo e incluir o
# ofício — precisam apontar para a MESMA instância: com bases diferentes, o
# documento seria criado num SEI que não tem o processo recém-gerado.
API_SEI = "https://sgdp.educacao.go.gov.br/api/sei_api"

################################################################################################################################################################################################
# Funções auxiliares
################################################################################################################################################################################################

def incluir_oficio_ferias(processo, nome, cpf, cargo, lotacao):
    """
    Inclui o ofício de férias regulamentares no processo recém-criado no SEI.

    As seções seguem, na ordem, o modelo de ofício da SUFOP:
    Data do Documento, Endereçamento-assunto, Separador de Seções 1, Vocativo,
    Separador de Seções 2 e Corpo do Texto. Os nomes precisam bater exatamente
    com os do modelo — o SEI casa o conteúdo pelo nome da seção.

    Returns:
        str | None: número do documento gerado, ou None se a inclusão falhar.
    """

    # O conteúdo vai como HTML: os dados do servidor são escapados para um
    # apóstrofo ou "&" no nome não quebrar a marcação do documento.
    servidor = html.escape(nome or "")
    documento_cpf = html.escape(cpf or "")
    cargo_servidor = html.escape(cargo or "")
    unidade = html.escape(lotacao or "")

    data_documento = """<br><p class="Tabela_Texto_Alinhado_Direita">Goiânia, data da assinatura eletrônica.</p><br>"""

    endereco_assunto = f"""
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">À Sua Senhoria</p>
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">Sr.(ª) <b>{servidor}</b></p>
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">CPF <b>{documento_cpf}</b>, cargo <b>{cargo_servidor}</b></p>
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">{unidade}</p>
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">Secretaria de Estado da Educação</p>
    <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">5ª Avenida, n.º 212, Quadra 71, Lote 10, S/C - Setor Leste Vila Nova - Goiânia - GO - CEP 74643-030.</p>
    <br>
    <p class="Tabela_Texto_Alinhado_Esquerda"><b>Assunto: Férias regulamentares - SEDUC Centralizada.</b></p>
    """

    vocativo = """<p class="Texto_Justificado_Recuo_Primeira_Linha">Prezado(a) Servidor(a),</p>"""

    corpo_texto = """
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Com cordiais cumprimentos, a Superintendência de Gestão e Desenvolvimento de Pessoas informa sobre a alteração na autuação e trâmite de processo administrativo comum que trata da concessão de férias regulamentadas pela Lei n.º 13.909, de 25 de setembro de 2001, Lei n.º 20.756, de 28 de janeiro de 2020 e Lei n.º 20.918, de 21 de dezembro de 2020, bem como Decreto n.º 9.802, de 26 de janeiro de 2021.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">A partir do mês de agosto de 2024, os servidores lotados na unidade centralizada da Secretaria de Estado da Educação são responsáveis pela tramitação do seu próprio processo administrativo comum, com o objetivo de requerer férias. Isso significa que, cada servidor é responsável pelo seu próprio requerimento de férias, devendo seguir as orientações apresentadas neste ofício.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Esclarece que o servidor detentor de cargo efetivo ou comissionado deve, obrigatoriamente, requerer férias com um período mínimo de 60 (sessenta) dias, tendo em vista que a natureza do cargo ocupado por este servidor obriga que a Gerência de Folha de Pagamento e Registros Funcionais lance a ocorrência de férias no contracheque do servidor um mês antes, conforme disciplina o art. 17, do Decreto n.º 9.802, de 26 de janeiro de 2021, sendo que os requerimentos recebidos em desacordo com o prazo instituído no caput do art. 17 serão retornados à unidade requisitante para adequação.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Já o servidor detentor de cargo temporário poderá requer férias com um período mínimo de 60 (sessenta) dias, contudo, a ocorrência de férias será lançada apenas no mês de usufruto das férias regulamentadas, portanto, o servidor contratado temporariamente terá até o prazo no calendário de fechamento da folha de pagamento para tramitar seu processo administrativo comum em que requer o usufruto de férias.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Nesse viés, compete a cada servidor lotado na unidade da centralizada da Secretaria de Estado da Educação solicitar, mediante requerimento administrativo autorização à chefia imediata o usufruto das férias; após autorizo formal da chefia no requerimento, enviar os autos à Supervisão de Folha de Pagamento da Gerência de Folha de Pagamento e Registros Funcionais, unidade SEI SEDUC/SUFOP-06630, para trâmites finais de lançamento da ocorrência de afastamento no Sistema de Recursos Humanos do Estado de Goiás - RHNet, bem como lançamento da rubrica no contracheque do servidor.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Assim, de forma a facilitar o procedimento de autuação de processo administrativo comum, a Superintendência de Gestão e Desenvolvimento de Pessoas informa que irá autuar um processo individual para cada servidor, ficando a cargo desta unidade administrativa informar a cada unidade administrativa da Centralizada os números de processos gerados.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Salienta que, o servidor deverá salvar o número do processo administrativo comum, tendo em vista que deverá usar o mesmo processo para os requerimentos de férias no futuro.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Dito isso, as chefias imediatas dos servidores deverão manter o controle e fiscalização dos requerimentos administrativos de férias, visando evitar transtornos causados por vários afastamentos ao mesmo tempo, sendo que a Superintendência de Gestão e Desenvolvimento de Pessoas sugere que em período de usufruto de férias, sempre tenha um servidor apto a substituir o servidor afastado.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Essa medida será adotada, visando otimizar o serviço e análise dos processos administrativos que tratam de férias, de forma a evitar transtornos para o servidor e para este departamento, portanto, informa que a partir da assinatura da carta de férias pelas chefias e departamento responsáveis, o período de usufruto de férias não poderá ser alterado, sendo de total responsabilidade do servidor a análise e escolha do período correto de afastamento para férias.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Nesse segmento, apenas em caso de <u>emergência pública, calamidade pública, comoção interna, convocação para júri, serviço militar ou eleitoral, licença para tratamento da saúde prejudicada, licença-maternidade ou licença-paternidade</u> poderá ensejar a suspensão às férias em usufruto, ou seja, qualquer outro tipo de afastamento que não esteja no rol mencionado anteriormente, não configura suspensão de férias já concedida.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">A Superintendência de Gestão e Desenvolvimento de Pessoas conta com a compreensão de todos e informa que encontra-se disponível para sanar toda e qualquer dúvida que surja, sendo que seu atendimento pode ser presencial das 8h às 18h, e por telefone pelo número (62) 3220-9588.</p>
    <br>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Respeitosamente,</p>
    <br><br><br>
    <p class="Tabela_Texto_Centralizado"><b>HUDSON AMARAU DE OLIVEIRA</b></p>
    <p class="Tabela_Texto_Centralizado">Superintendente de Gestão e Desenvolvimento de Pessoas</p>
    <br><br>
    """

    payload = {
        "IdUnidade": "06630",
        "Documento": {
            "Interessados": [{"Nome": nome}],
            "IdProcedimento": str(processo),
            "Tipo": "G",
            "IdSerie": "290",
            "Descricao": "",
            "NivelAcesso": "0",
            "Remetente": {"Nome": "PSGDP"},
            "ConteudoSecoes": [
                {"Nome": "Data do Documento", "Conteudo": data_documento},
                {"Nome": "Endereçamento-Vocativo-Destinatario", "Conteudo": ""},
                {"Nome": "Endereçamento-assunto", "Conteudo": endereco_assunto},
                {"Nome": "Vocativo", "Conteudo": vocativo},
                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
            ],
        },
    }

    try:

        response = requests_session.post(f"{API_SEI}/incluir_documento", json=payload)
        resposta = response.json() if response.content else {}

        if resposta.get("status") != "success":
            logging.error(
                f"A API do SEI não incluiu o ofício no processo {processo}: "
                f"{resposta.get('message')} {resposta.get('traceback')}")
            return None

        return (resposta.get("data") or {}).get("DocumentoFormatado")

    except Exception as e:
        logging.error(f"Erro ao incluir o ofício de férias no processo {processo}: {e}\n{traceback.format_exc()}")
        return None

################################################################################################################################################################################################
# Rotas — Home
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

################################################################################################################################################################################################
# Rotas — compartilhadas entre Processos SEI e a consulta de férias
################################################################################################################################################################################################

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
        response_documento = requisicao_consultar_processo("06630", protocolo)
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

        return jsonify(resultado), (200 if resultado["status"] == "success" else 404)

    except Exception as e:
        logging.error("Erro ao verificar vínculos por CPF: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/validar_documento_sei", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def validar_documento_sei():
    """
    Endpoint acionado pelo campo de documento das parcelas, nos modais de
    cadastro (Processos SEI) e de edição (consulta de férias).

    - /validar_documento_sei?processo=...&documento=... (GET)

    Responde 200 com `valido: False` e a `message` quando o documento não
    existe ou é de outro processo; erro só quando o SEI não pôde ser consultado.
    """

    try:

        processo = (request.args.get("processo") or "").strip()
        documento = (request.args.get("documento") or "").strip()

        if not processo or not documento:
            return jsonify({"status": "error", "message": "Informe o processo e o documento SEI."}), 400

        resultado = validar_documento_sei_service(processo, documento)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 502)

    except Exception as e:
        logging.error("Erro ao validar o documento SEI: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

################################################################################################################################################################################################
# Rotas — Processos SEI e cadastro de férias
################################################################################################################################################################################################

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
        data = buscar_processos_sei_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))
        
        return render_template(
            "sistema_de_ferias/processos_sei/processos_sei.html",
            processos=data["processos"],
            quantidade=data["quantidade"],
            voltar_href=url_for("sistema_de_ferias.home_page"),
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
        cargo = (dados.get("cargo") or "").strip()
        lotacao = (dados.get("lotacao") or "").strip()

        if not cpf or not vinculo:
            return jsonify({"status": "error", "message": "Informe o CPF e o vínculo do servidor."}), 400

        payload = {
            "IdUnidade": "06630",
            "Procedimento": {
                "IdTipoProcedimento": "217",
                "Especificacao": f"FÉRIAS - {nome} - VÍNCULO {vinculo}".strip(),
                "Assuntos": [],
                "NivelAcesso": "0",
            },
            # Documentos: []
        }

        response = requests_session.post(f"{API_SEI}/gerar_procedimento", json=payload)

        resposta = response.json() if response.content else {}

        if resposta.get("status") != "success":
            logging.error(
                "A API do SEI não gerou o processo de férias do vínculo "
                f"{vinculo}: {resposta.get('message')} {resposta.get('traceback')}")

            return jsonify({"status": "error", "message": "Não foi possível criar o processo no SEI."}), 502

        processo = (resposta.get("data") or {}).get("ProcedimentoFormatado")

        if not processo:
            return jsonify({"status": "error", "message": "O SEI não devolveu o número do processo criado."}), 502

        documento = incluir_oficio_ferias(processo, nome, cpf, cargo, lotacao)

        vinculado = vincular_processo_service(
            {"processo": processo, "cpf": cpf, "vinculo": vinculo},
            session['usuario']['id'],
        )

        pendencias = []

        if not documento:
            pendencias.append("o ofício não pôde ser incluído")

        if vinculado.get("status") != "success":
            pendencias.append(f"o servidor não foi vinculado ({vinculado.get('message')})")

        return jsonify({
            "status": "success",
            "processo": processo,
            "documento": documento,
            "message": (
                f"Processo {processo} criado no SEI, mas {' e '.join(pendencias)}. "
                "Resolva a pendência antes de cadastrar as férias."
            ) if pendencias else (
                f"Processo {processo} criado no SEI com o ofício {documento} "
                "e vinculado ao servidor. Ele entra na lista no próximo \"Atualizar\"."
            ),
        }), 200

    except Exception as e:
        logging.error("Erro ao criar o processo no SEI: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao criar o processo."}), 500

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
        return jsonify(resultado), (200 if resultado["status"] == "success" else 404)

    except Exception as e:
        logging.error("Erro ao buscar os dados do servidor: " + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

@sistema_de_ferias_blueprint.route("/processos_sei/parcelas_lancadas", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def buscar_parcelas_lancadas():
    """
    Endpoint acionado pelo modal de cadastro de férias da página de Processos SEI.

    - /processos_sei/parcelas_lancadas?cpf=...&vinculo=...&inicio_aquisitivo=...&fim_aquisitivo=... (GET)

    Retorna as parcelas de gozo do período aquisitivo que já estão lançadas no
    RHNet. O modal as mostra bloqueadas e, no cadastro, a API as grava como
    "Concluído" junto das parcelas novas.
    """

    try:

        parametros = {
            chave: (request.args.get(chave) or "").strip()
            for chave in ("cpf", "vinculo", "inicio_aquisitivo", "fim_aquisitivo")
        }

        if not all(parametros.values()):
            return jsonify({"status": "error", "message": "Informe CPF, vínculo e período aquisitivo."}), 400

        resultado = buscar_parcelas_lancadas_service(**parametros)

        return jsonify(resultado), (200 if resultado["status"] == "success" else 404)

    except Exception as e:
        logging.error("Erro ao buscar parcelas já lançadas: " + str(e) + '\n' + traceback.format_exc())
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

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error("Erro ao cadastrar férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

################################################################################################################################################################################################
# Rotas — Consulta de férias cadastradas
################################################################################################################################################################################################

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
        query = (request.args.get("query") or "").strip()
        ano = (request.args.get("ano") or "").strip()
        status = (request.args.get("status") or "").strip()

        data = buscar_ferias_cadastradas_service(
            page=page,
            page_size=10,
            query=query,
            ano=ano,
            status=status,
        )

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page", **request.args))

        return render_template(
            "sistema_de_ferias/consultar_ferias_sei/consultar_ferias_sei.html",
            ferias=data["ferias_cadastradas"],
            anos=data.get("anos") or [],
            status_disponiveis=data.get("status_disponiveis") or [],
            page=data.get("page", page),
            pages=data.get("pages", 1),
            total=data.get("total", len(data["ferias_cadastradas"])),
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
    Endpoint acionado pelo botão "Editar" da página de consulta de férias.

    - /editar_ferias (POST)

    Recebe um período aquisitivo inteiro, com todas as suas parcelas de gozo,
    e encaminha para o service responsável pela comunicação com a API.
    """

    try:

        dados = request.get_json(silent=True)

        if not dados:
            return jsonify({"status": "error", "message": "Nenhum dado foi enviado."}), 400

        if not dados.get("id"):
            return jsonify({"status": "error", "message": "Registro não identificado."}), 400

        resultado = editar_ferias_service(dados, session['usuario']['id'])

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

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

        return jsonify(resultado), (200 if resultado["status"] == "success" else 400)

    except Exception as e:
        logging.error("Erro ao excluir o cadastro de férias: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro no servidor ao processar a requisição."}), 500

################################################################################################################################################################################################
# Rotas — Automações
################################################################################################################################################################################################

@sistema_de_ferias_blueprint.route("/automacoes")
@login_requerido()
@acesso_requerido(sistema="Sistema de Férias", descricao_nivel_minimo="Usuário")
def automacoes_page():
    """
    Rota para a página de automações.

    - /automacoes (GET)

    Lista as solicitações que ainda não concluíram a esteira de automações, com
    o status e o resultado de cada etapa vindos do campo `automacoes`.
    """

    try:

        data = listar_automacoes_service()

        if data["status"] != "success":
            flash(data["message"], "error")
            return redirect(url_for("sistema_de_ferias.home_page"))

        # O status resolvido vai pronto para o template, que também o usa no data-status da linha.
        solicitacoes = [
            {**item, "automacao_status": status_da_automacao(item.get("automacoes"))}
            for item in data.get("solicitacoes") or []
        ]

        return render_template(
            "sistema_de_ferias/automacoes/automacoes.html",
            solicitacoes=solicitacoes,
            rotulos=ROTULOS,
            blocos=BLOCOS,
            # Sem a função de execução, que não é serializável para o JavaScript.
            etapas={
                acao: {chave: etapa[chave] for chave in ("exige", "rotulo", "verbo", "exige_bloco")}
                for acao, etapa in ETAPAS.items()
            },
            voltar_href=url_for("sistema_de_ferias.home_page"),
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
      só é exigido pela etapa que inclui a concessão no bloco de assinatura.

    A elegibilidade é validada no servidor, registro a registro.
    """

    try:

        if acao not in ETAPAS:
            return jsonify({"status": "error", "message": "Ação inválida."}), 400

        dados = request.get_json(silent=True) or {}

        try:
            ids = [int(item) for item in dados.get("ids") or []]
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "Solicitação inválida."}), 400

        if not ids:
            return jsonify({"status": "error", "message": "Nenhuma solicitação informada."}), 400

        # Só blocos da lista BLOCOS recebem concessões, qualquer que seja o número enviado pela tela.
        opcoes = {}
        if ETAPAS[acao]["exige_bloco"]:
            opcoes["bloco"] = buscar_bloco(dados.get("bloco"))
            if not opcoes["bloco"]:
                return jsonify({"status": "error", "message": "Selecione um bloco de assinatura válido."}), 400

        usuario_id = session['usuario']['id']

        return jsonify({
            "status": "success",
            "resultados": [executar_etapa_service(acao, solicitacao_id, usuario_id, opcoes) for solicitacao_id in ids],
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
