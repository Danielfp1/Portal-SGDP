# Imports padrões
import logging
import traceback
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for

import os
from app.config.requests import requests_session

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_documentos_sei.sgdp.processos_sei_sgdp import listar_processos_por_unidade_e_atribuicao_sgdp
from app.services.sistema_de_documentos_sei.sgdp.criar_documento import inserir_documento_service_sgdp
from app.services.sistema_de_documentos_sei.sgdp.buscar_ficha_financeira_sgdp import buscar_ficha_rhnet_sgdp
from app.services.sistema_de_documentos_sei.sgdp.buscar_modulacao_sgdp import buscar_modulacao_sgdp
from app.utils.log_utils import registrar_log
from app.services.sistema_de_documentos_sei.atualizar_processos_unidade import executar_atualizacao_sei_por_unidade_service
# from app.services.sistema_de_documentos_sei.geaads.concurso_007 

sistema_de_documentos_sei_blueprint = Blueprint('sistema_de_documentos_sei', __name__)

@sistema_de_documentos_sei_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def menu():
    """
    Menu Principal: Consulta API para saber quais cards mostrar.
    """
    try:

        api_base_url = os.getenv('API_BASE_URL')
        # 1. Chama a API para pegar os cartoes permitidos
        servidor_id = session["servidor"]["id"]

        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_documentos_sei/verificar_acesso_cartoes", json={"servidor_id": servidor_id}
        )
        
        cartoes_permitidos = []
        
        if response.ok:
            data = response.json()
            if data.get("status") == "success":
                cartoes_permitidos = data.get("cartoes", [])
            else:
                flash(f"Erro de permissão: {data.get('message')}", "error")
        else:
            flash(f"Erro ao consultar API de acessos: {response.status_code}", "error")

        # 2. Renderiza o menu
        # Passa a lista para o template decidir quais cards mostrar
        return render_template(
            "sistema_de_documentos_sei/menu/menu.html",
            cartoes_permitidos=cartoes_permitidos
        )

    except Exception as e:
        flash(f"Erro interno ao carregar menu: {str(e)}", "error")
        return render_template("sistema_de_documentos_sei/menu/menu.html", dashboards_permitidos=[])

# ==============================================================================
# Página SGDP
# ==============================================================================
@sistema_de_documentos_sei_blueprint.route("/sgdp_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def sgdp_page():
    # 1. Capture Params
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)
    
    # New Filters
    filtro_ano = request.args.get('filtro_ano', default='', type=str)
    filtro_mes = request.args.get('filtro_mes', default='', type=str)
    filtro_dia = request.args.get('filtro_dia', default='', type=str)
    filtro_novos = request.args.get('filtro_novos', default='', type=str)
    filtro_sem_cpf = request.args.get('filtro_sem_cpf', default='', type=str)
    filtro_tipo = request.args.get('filtro_tipo', default='', type=str)

    try:
        servidor_id = session["servidor"]["id"]
        ids_permitidos_corset = [36006, 30469, 13522, 35844, 29984, 32523, 42446, 39733, 24938, 514991, 22890]
        exibir_botao_corset = servidor_id in ids_permitidos_corset
        ids_permitidos_editar_html = [36006, 13197, 42446, 39733, 22890, 36865]
        exibir_btn_edit_html = servidor_id in ids_permitidos_editar_html
        
        # 2. Call Service with Filters
        resultado = listar_processos_por_unidade_e_atribuicao_sgdp(
            servidor_id=servidor_id,
            page=page,
            per_page=15,
            search_query=query,
            filtro_ano=filtro_ano,
            filtro_mes=filtro_mes,
            filtro_dia=filtro_dia,
            filtro_novos=filtro_novos,
            filtro_sem_cpf=filtro_sem_cpf,
            filtro_tipo=filtro_tipo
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
    
    filtros_disponiveis = processos_data.get("filtros_disponiveis", {})
    tipos_disponiveis = processos_data.get("tipos_disponiveis", [])

    # 3. Pass filters back to template
    return render_template("sistema_de_documentos_sei/sgdp/sgdp.html", 
        processos=processos_data["items"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=processos_data["pages"],
        total=processos_data["total"],
        assuntos=[],
        exibir_botao_corset=exibir_botao_corset,
        exibir_btn_edit_html=exibir_btn_edit_html,

        # Passa explicitamente para o template
        filtros_disponiveis=filtros_disponiveis,
        tipos_disponiveis=tipos_disponiveis,

        # FILTERS
        filtro_ano=filtro_ano,
        filtro_mes=filtro_mes,
        filtro_dia=filtro_dia,
        filtro_novos=filtro_novos,
        filtro_sem_cpf=filtro_sem_cpf,
        filtro_tipo=filtro_tipo
    )

@sistema_de_documentos_sei_blueprint.route("/get_dados_mainframe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def portal_get_dados_mainframe():
    try:
        data = request.get_json()
        
        # Chama a API externa
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/get_dados_mainframe",
            json=data,
            timeout=10 # Recomendado adicionar timeout
        )
        
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro ao buscar mainframe: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/get_vinculos_by_cpf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def home_page_criar_processo_buscar_vinculos():
    cpf = request.get_json().get("cpf")
    if not cpf: return jsonify({"status": "error", "message": "CPF não informado."}), 400

    try:
        # Calls API to get vinculos AND local name (logic moved to API)
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/get_vinculos_by_cpf",
            json={"cpf": cpf}
        )

        resultado = response.json()

        return jsonify(resultado), response.status_code

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/get_dados_vinculo_interessado", methods=["POST"])
@login_requerido()
def get_dados_vinculo_interessado():
    # Call API
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_vinculo_detalhado",
            json=request.get_json()
        )
        resultado = response.json()
        return jsonify(resultado), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/templates-declaracao", methods=["GET"])
@login_requerido()
def get_templates_declaracao():
    # Call API to retrieve declaration templates
    try:
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao")
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/templates-declaracao", methods=["POST"])
@login_requerido()
def save_template_declaracao():
    # Call API to save a template
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
# Página para gerar documentos
@sistema_de_documentos_sei_blueprint.route("/gerar_documento", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def gerar_documento_page():
    if request.method == "GET":
        # Captura os dados da URL vindos da tabela
        dados = {
            "processo": request.args.get('processo', ''),
            "interessado": request.args.get('interessado', ''),
            "unidade": request.args.get('unidade', ''),
            "cpf": request.args.get('cpf', '')
        }
        return render_template("sistema_de_documentos_sei/sgdp/gerar_documento/gerar_documento.html", **dados, hide_btn_voltar=True)
    
    # Lógica de POST para salvar o documento final (implementar depois)
    return redirect(url_for('sistema_de_documentos_sei.sgdp_page'))

# Fetch data from ProcessosPGE
@sistema_de_documentos_sei_blueprint.route("/buscar_dados_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def portal_buscar_dados_processo_sgdp():
    processo_numero = request.args.get("processo_numero")
    if not processo_numero:
        return jsonify({"status": "error", "message": "Número do processo não informado."}), 400

    try:
        # CORREÇÃO: URL alinhada com a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_dados_processo_sgdp",
            json={"processo_numero": processo_numero},
            timeout=10
        )
        resultado = response.json()
        return jsonify(resultado), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/criar_documento_sgdp", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def home_page_criar_documento_sgdp():
    try:
        dados = request.get_json()
        tipo_doc = dados.get("tipo_documento")

        # Lógica de detecção do serviço baseada no tipo de documento
        if tipo_doc == "ficha_financeira_anual":
            # Certifique-se de importar esta função no topo do arquivo
            resultado = buscar_ficha_rhnet_sgdp(dados)
        elif tipo_doc == "anexo_modulacao":
            # Certifique-se de importar esta função no topo do arquivo
            resultado = buscar_modulacao_sgdp(dados)
        else:
            # Serviço padrão para os outros despachos
            resultado = inserir_documento_service_sgdp(dados)
            
        return jsonify(resultado)
    except Exception as e:
        logging.error(f"Erro na rota criar_documento_sgdp: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/executar_atualizacao_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def executar_atualizacao_sei():
    """
    Rota chamada quando o usuário clica em "Confirmar" no modal.
    """
    unidade_selecionada = "SEDUC/SGDP-15916"
    # Chama o serviço de scraping REAL (importado do arquivo atualizar_processos_unidade.py)
    # Este serviço roda o Selenium e salva no banco
    try:
        resultado = executar_atualizacao_sei_por_unidade_service(unidade_selecionada)
        
        if resultado['status'] == 'success':
            flash(f"Sucesso! {resultado['message']}", "success")
            registrar_log("info", f"Atualizou processos da unidade {unidade_selecionada}")
        else:
            flash(f"Erro ao atualizar: {resultado['message']}", "danger")
            
    except Exception as e:
        logging.error(f"Erro crítico na rota de atualização: {e}")
        flash(f"Erro interno: {str(e)}", "danger")
        
    return redirect(url_for('sistema_de_documentos_sei.sgdp_page'))

# ==============================================================================
# Página GEAADS
# ==============================================================================
# @sistema_de_cadastro_de_processos_blueprint.route("/geaads_page", methods=["GET"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
# def geaads_page():

#     api_base_url = os.getenv('API_BASE_URL')

#     usuario_logado = session["servidor"]["id"]
    
#     # 1. LÓGICA DE REFERÊNCIA PADRÃO
#     hoje = datetime.now()
#     mes_padrao = hoje.month
#     ano_padrao = hoje.year

#     # bloco_f = request.args.get("blocoInterno")

#     # Regra de virada de folha (ajuste o dia conforme sua regra de negócio, ex: 10 ou 19)
#     if hoje.day > 10:
#         if mes_padrao == 12:
#             mes_padrao = 1
#             ano_padrao += 1
#         else:
#             mes_padrao += 1
    
#     # Busca os valores da página (filtros da URL)
#     mes = request.args.get("mes", default=mes_padrao, type=int)
#     ano = request.args.get("ano", default=ano_padrao, type=int)
#     query = request.args.get("query", default=None, type=str)
#     page = request.args.get("page", default=1, type=int)
#     usuario = request.args.get("usuario", default=0, type=int)
#     status = request.args.getlist("status")
#     if not status:
#         status = ["todos"]

#     # Monta o payload para enviar para a API
#     payload = {
#         "mes": mes,
#         "ano": ano,
#         "query": query,
#         "usuario": usuario,
#         "status": status,
#         "page": page,
#         "page_size": 15,
#         "usuario_logado": usuario_logado
#     }

#     # Retornamos todos os dados para a página HTML
#     return render_template(
#         "sistema_de_cadastro_de_processos/geaads/geaads.html",
#         title="Módulo SUAP",
#     )