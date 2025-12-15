# Imports padrões
import logging
import os
import traceback
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from selenium.common.exceptions import TimeoutException, WebDriverException

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_cadastro_de_processos.processos_sei_service import listar_processos_por_unidade_e_atribuicao
from app.services.sistema_de_cadastro_de_processos.criar_documento import inserir_documento_service
# from app.services.sistema_de_consultas_de_pad.sistema_de_consultas_de_pad import consultar_sei
from app.services.sistema_de_cadastro_de_processos.consulta_sei import consultar_sei

sistema_de_cadastro_de_processos_blueprint = Blueprint('sistema_de_cadastro_de_processos', __name__)

@sistema_de_cadastro_de_processos_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page():
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)

    try:
        servidor_id = session["servidor"]["id"]
        ids_permitidos_corset = [36006, 30469, 13522, 35844, 29984, 32523, 42446, 39733]
        exibir_botao_corset = servidor_id in ids_permitidos_corset
        # Permissões para editar HTML (Editar Template) - lista restrita
        ids_permitidos_editar_html = [36006, 13197, 42446, 39733]
        exibir_btn_edit_html = servidor_id in ids_permitidos_editar_html
        
        # Calls the service which now calls the API
        resultado = listar_processos_por_unidade_e_atribuicao(
            servidor_id=servidor_id,
            page=page,
            per_page=15,
            search_query=query
        )

        if resultado.get("status") == "error":
            flash(resultado["message"], "error")
            processos_data = {"items": [], "pages": 0, "total": 0}
        else:
            processos_data = resultado["processos"]

    except Exception as e:
        flash("Erro ao acessar a página de processos.", "error")
        logging.error('Erro ao carregar home: ' + str(e) + '\n' + traceback.format_exc())
        processos_data = {"items": [], "pages": 0, "total": 0}
        exibir_botao_corset = False
    
    return render_template("sistema_de_cadastro_de_processos/home/home.html", 
        processos=processos_data["items"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=processos_data["pages"],
        total=processos_data["total"],
        assuntos=[],
        exibir_botao_corset=exibir_botao_corset,
        exibir_btn_edit_html=exibir_btn_edit_html)

@sistema_de_cadastro_de_processos_blueprint.route("/criar_processo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_processo():
    """
    Rota para criar um processo (Chama a API).
    """
    # Busca os dados da requisição
    data_autuacao = request.form.get("data_novo_processo")
    assunto_id = request.form.get("assunto_novo_processo")
    numero_processo = request.form.get("numero_novo_processo")
    cpf = request.form.get("cpf_novo_processo")
    vinculo_id = request.form.get("vinculo_novo_processo")
    servidor_externo = int(request.form.get("servidor_externo_novo_processo", 0))
    observacao = request.form.get("observacao_novo_processo")

    # Verifica se os dados foram informados
    if not data_autuacao or not assunto_id or not numero_processo:
        flash("Preencha todos os campos obrigatórios.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:
        # Envia a requisição para a API
        payload = {
            "data_autuacao": data_autuacao, 
            "assunto_id": assunto_id, 
            "numero_processo": numero_processo, 
            "cpf": cpf, 
            "servidor_externo": servidor_externo, 
            "observacao": observacao, 
            "vinculo_id": vinculo_id
        }
        
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/create_processo", 
            json=payload
        )
        
        data = response.json()

        if response.ok and data.get("status") == "success":
            registrar_log("info", "Criou um processo no Sistema de Criação de processos.")
            flash(data["message"], "success")
        else:
            flash(data.get("message", "Erro ao criar processo via API."), "error")

        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:
        flash("Erro interno ao criar processo.", "error")
        logging.error('Erro ao criar processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

@sistema_de_cadastro_de_processos_blueprint.route("/marcar_processo_como_excluido", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_marcar_processo_como_excluido():
    """
    Rota para excluir um processo (Chama a API).
    """
    processo_id = request.form.get("processo_id_remocao")

    if not processo_id:
        flash("Erro: ID do processo não informado.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page"))

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/marcar_como_excluido", 
            json={"processo_id": processo_id}
        )
        data = response.json()

        if response.ok and data.get("status") == "success":
            registrar_log("info", f"Excluiu o processo {processo_id}.")
            flash(data["message"], "success")
        else:
            flash(data.get("message", "Erro ao excluir processo."), "error")

        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))
        
    except Exception as e:
        flash("Erro interno ao excluir processo.", "error")
        logging.error('Erro ao excluir processo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

@sistema_de_cadastro_de_processos_blueprint.route("/get_vinculos_by_cpf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_processo_buscar_vinculos():
    cpf = request.get_json().get("cpf")
    if not cpf: return {"status": "error", "message": "CPF não informado."}, 400

    try:
        # Calls API to get vinculos AND local name (logic moved to API)
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_vinculos_by_cpf",
            json={"cpf": cpf}
        )
        # Note: You might need to update the API endpoint 'get_vinculos_by_cpf' to also return 'nome_servidor_local'
        # or use the 'get_dados_servidor_cre' endpoint I created.
        # Assuming the existing API endpoint returns what is needed or you update it.
        return jsonify(response.json()), response.status_code

    except Exception as e:
        return {"status": "error", "message": str(e)}, 500


@sistema_de_cadastro_de_processos_blueprint.route("/api/get_ocorrencias_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def portal_get_ocorrencias_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_ocorrencias_vinculo",
            json=data
        )
        
        return jsonify(response.json()), response.status_code

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/criar_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Cadastro de Processos", descricao_nivel_minimo="Usuário")
def home_page_criar_documento():
    # 1. Captura dos dados do formulário
    numero_processo = request.form.get("numero_processo_doc")
    id_unidade_processo = request.form.get("id_unidade_processo")
    cpf_raw = request.form.get("cpf_interessado_doc")
    vinculo_id = request.form.get("vinculo_interessado")
    tipo_documento = request.form.get("tipo_documento_selecao")
    
    # Captura genérica dos subtipos (Certidão ou Diligência)
    # Nota: No HTML, o select da diligência chama 'tipo_diligencia_corset_sub' e da certidão 'tipo_certidao_corset_sub'
    # Vamos pegar o que estiver preenchido dependendo do tipo_documento
    tipo_certidao = None
    if tipo_documento == "certidao_corset":
        tipo_certidao = request.form.get("tipo_certidao_corset_sub")
    elif tipo_documento == "diligencia_corset":
        tipo_certidao = request.form.get("tipo_diligencia_corset_sub")

    # --- VARIÁVEIS ESPECÍFICAS (Captura tudo, passa tudo, o Service decide o que usar) ---
    
    # 1. Diligência > Licença Prêmio (Processo)
    lp_processo = request.form.get("lp_processo")

    # 2. Certidão/CORSET > Aposentadoria (Evento/Despacho Padrão)
    evento_certidao_var = request.form.get("num_despacho_certidao")

    # 3. Certidão/CORSET > Licença Prêmio (Evento)
    evento_certidao_lp_var = request.form.get("num_evento_lp")

    # 4. Diligência/CORSET > Licença Prêmio (Evento)
    evento_diligencia_lp_var = request.form.get("num_evento_diligencia_lp")

    # --- TEXTOS ---
    texto_intro = None
    texto_status_list = []
    
    tipo_aposentadoria = request.form.get("tipo_aposentadoria")
    MAPA_APOSENTADORIA = {
        "texto_aposentadoria_voluntaria": "Voluntária",
        "texto_aposentadoria_invalidez": "Invalidez",
        "texto_aposentadoria_pcd": "PcD",
        "texto_aposentadoria_compulsoria": "Compulsória",
        "texto_aposentadoria_capacidade": "Capacidade"
    }
    if tipo_aposentadoria in MAPA_APOSENTADORIA:
        tipo_aposentadoria = MAPA_APOSENTADORIA[tipo_aposentadoria]

    if tipo_documento == "certidao_corset":
        texto_intro = request.form.get("texto_certidao_corset_intro")
        texto_status_list = request.form.getlist("texto_situacao_corset[]")
    elif tipo_documento == "diligencia":
        texto_intro = request.form.get("texto_introdutorio_final")
    elif tipo_documento == "diligencia_corset":
        texto_intro = request.form.get("texto_diligencia_corset_intro")

    nome_analista = session["servidor"]["nome"]
    detalhes_declaracao = request.form.getlist("detalhe_declaracao[]")

    try:
        # API Call para dados do servidor
        api_payload = {"cpf": cpf_raw, "vinculo_id": vinculo_id}
        api_resp = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_servidor_cre",
            json=api_payload
        )
        
        nome_servidor = "NOME NÃO ENCONTRADO"
        nome_cre = "COORDENAÇÃO REGIONAL NÃO IDENTIFICADA"
        
        if api_resp.ok:
            data_api = api_resp.json()
            if data_api.get("status") == "success":
                nome_servidor = data_api.get("nome_servidor", nome_servidor)
                nome_cre = data_api.get("nome_cre", nome_cre)

        texto_status_final = ""
        if texto_status_list:
            texto_status_final = "<br>".join(texto_status_list)

        # --- CHAMADA DO SERVIÇO CORRIGIDA ---
        # Mapeamos as variáveis da rota (lado esquerdo) para os argumentos do serviço (lado direito)
        resultado = inserir_documento_service(
            id_unidade=id_unidade_processo,
            numero_processo=numero_processo,
            nome_servidor=nome_servidor,
            nome_cre=nome_cre,
            detalhes_declaracao=detalhes_declaracao,
            texto_intro=texto_intro,
            texto_status=texto_status_final,
            nome_analista=nome_analista,
            tipo_documento=tipo_documento,
            tipo_certidao=tipo_certidao,
            tipo_aposentadoria=tipo_aposentadoria,
            lp_processo=lp_processo,
            
            # CORREÇÃO DOS NOMES DOS ARGUMENTOS:
            # Nome no Serviço = Variável na Rota
            evento_certidao_aposentadoria=evento_certidao_var, 
            evento_certidao_lp=evento_certidao_lp_var,
            evento_diligencia_lp=evento_diligencia_lp_var
        )

        if resultado['status'] == 'success':
            flash(f"Documento ({tipo_documento}) inserido com sucesso!", "success")
            registrar_log("info", f"Inseriu {tipo_documento} no processo {numero_processo}")
        else:
            flash(f"Erro ao inserir: {resultado.get('message')}", "error")

        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

    except Exception as e:
        logging.error(f"Erro ao criar documento: {traceback.format_exc()}")
        flash("Erro interno ao processar documento.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.home_page", **request.args))

@sistema_de_cadastro_de_processos_blueprint.route("/api/templates-declaracao", methods=["GET"])
@login_requerido()
def get_templates_declaracao():
    # Call API
    try:
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao")
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/api/templates-declaracao", methods=["POST"])
@login_requerido()
def save_template_declaracao():
    # Call API
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/get_dados_vinculo_interessado", methods=["POST"])
@login_requerido()
def get_dados_vinculo_interessado():
    # Call API
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_vinculo_detalhado",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/api/consultar_pad_corset", methods=["POST"])
@login_requerido()
def api_consultar_pad_corset():
    data = request.get_json()
    cpf_raw = data.get("cpf")
    nome_raw = data.get("nome")

    if not cpf_raw:
        return jsonify({"status": "error", "message": "CPF não informado."}), 400

    cpf_limpo = cpf_raw.replace(".", "").replace("-", "").strip()
    
    try:
        cpf_formatado = formatar_cpf(cpf_limpo)
        # Service busca cpf e nome
        resultados = consultar_sei(cpf=cpf_formatado, nome=nome_raw)
        return jsonify({"status": "success", "resultados": resultados})

    except Exception as e:
        logging.error(f"Erro consulta PAD: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500