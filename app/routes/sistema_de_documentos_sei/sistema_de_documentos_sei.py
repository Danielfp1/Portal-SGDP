# Imports padrões
import logging
import traceback, io, os
from urllib import response
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for, send_file
from app.config.requests import requests_session
from datetime import datetime
import pandas as pd
from werkzeug.utils import secure_filename

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_documentos_sei.sgdp.processos_sei_sgdp import listar_processos_por_unidade_e_atribuicao_sgdp
from app.services.sistema_de_documentos_sei.sgdp.criar_documento import inserir_documento_service_sgdp
from app.services.sistema_de_documentos_sei.sgdp.buscar_ficha_financeira_sgdp import buscar_ficha_rhnet_sgdp
from app.services.sistema_de_documentos_sei.sgdp.buscar_modulacao_sgdp import buscar_modulacao_sgdp
from app.utils.log_utils import registrar_log
from app.services.sistema_de_documentos_sei.atualizar_processos_unidade import executar_atualizacao_sei_por_unidade_service
from app.services.sistema_de_documentos_sei.geaads.concurso_007 import listar_tbETL
from app.services.sistema_de_documentos_sei.geaads.geral import gerar_procedimento_docs
from app.services.sistema_de_documentos_sei.geaads.lote import executar_lote_geaads_service
from app.services.sistema_de_documentos_sei.geaads.botao_conclusao.lote_conclusao import executar_conclusao_lote_service

logger = logging.getLogger(__name__)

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

        # Guarda os cartões na sessão para a sidebar mostrar as mesmas páginas dos cards
        session.setdefault("cartoes_permitidos", {})["Sistema de Documentos SEI"] = cartoes_permitidos
        session.modified = True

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
        erro_str = str(e)
        logging.error(f"Erro na rota criar_documento_sgdp: {erro_str}")
        
        # Intercepta falha de credenciais e retorna 401
        if "LOGIN_FAILED" in erro_str or "login" in erro_str.lower():
            return jsonify({"status": "error", "message": "Credenciais inválidas. Por favor, digite sua senha novamente."}), 401
            
        return jsonify({"status": "error", "message": erro_str}), 500
    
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
    # try:
    #     hoje = datetime.now()
        
    #     # Parâmetros de filtro
    #     query = request.args.get("query", default=None, type=str)
    #     page = request.args.get("page", default=1, type=int)
    #     page_size = 18

    #     # 1. Busca dados da API (banco principal)
    #     response = requests_session.post(
    #         f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_dados_geaads"
    #     )
        
    #     if response.status_code != 200:
    #         flash("Erro ao carregar dados do banco principal.", "error")
    #         return render_template("sistema_de_documentos_sei/geaads/geaads.html", dados=[])

    #     api_resultado = response.json()
    #     if api_resultado.get("status") != "success":
    #         flash(f"Erro: {api_resultado.get('message')}", "error")
    #         return render_template("sistema_de_documentos_sei/geaads/geaads.html", dados=[])

    #     vinculos = api_resultado.get("data", [])
        
    #     # 2. Busca dados da tbETL (Access) para matching
    #     resultado_tbETL = listar_tbETL(page=1, page_size=99999)  # Carrega tudo para matching
        
    #     # Cria um dicionário {cpf: dados_tbETL} para matching rápido
    #     tbETL_por_cpf = {}
    #     if resultado_tbETL.get("status") == "success":
    #         for item in resultado_tbETL.get("data", []):
    #             cpf_limpo = item.get("CPF", "").replace(".", "").replace("-", "")
    #             tbETL_por_cpf[cpf_limpo] = item

    #     # 3. Faz o matching: para cada vínculo, adiciona dados da tbETL se existir
    #     dados_combinados = []
    #     for vinculo in vinculos:
    #         cpf_vinculo = vinculo.get("cpf", "").replace(".", "").replace("-", "")
    #         dados_tbETL = tbETL_por_cpf.get(cpf_vinculo, {})
            
    #         registro = {
    #             **vinculo,  # Dados do banco principal
    #             "tbETL_vinculo": dados_tbETL.get("Vínculo"),
    #             "tbETL_data_inicio": dados_tbETL.get("Data Início"),
    #             "tbETL_data_fim": dados_tbETL.get("Data Fim"),
    #             "tbETL_efetivo_exercicio": dados_tbETL.get("Efetivo Exercício"),
    #             "tbETL_referencia": dados_tbETL.get("Referência"),
    #             "tbETL_processo": dados_tbETL.get("Processo"),
    #             "tem_tbETL": bool(dados_tbETL)  # Flag se encontrou na tbETL
    #         }
    #         dados_combinados.append(registro)

    #     # 4. Filtro textual
    #     if query:
    #         q = query.lower()
    #         dados_combinados = [
    #             d for d in dados_combinados
    #             if q in d.get("cpf", "").lower()
    #             or q in d.get("nome", "").lower()
    #             or q in str(d.get("tbETL_vinculo", "") or "").lower()
    #             or q in str(d.get("tbETL_processo", "") or "").lower()
    #         ]

    #     # 5. Paginação
    #     total = len(dados_combinados)
    #     paginas = max(1, (total + page_size - 1) // page_size)
    #     offset = (page - 1) * page_size
    #     dados_page = dados_combinados[offset:offset + page_size]

    #     return render_template(
    #         "sistema_de_documentos_sei/geaads/geaads.html",
    #         title="GEAADS Concurso 007/2022",
    #         dados=dados_page,
    #         total=total,
    #         paginas=paginas,
    #         pagina_atual=page,
    #         query=query,
    #         meses=range(1, 13),
    #         anos=list(range(2023, 2031))
    #     )

    # except Exception as e:
    #     logging.error(f"Erro em geaads_page: {str(e)}")
    #     flash(f"Erro interno: {str(e)}", "error")
    #     return render_template("sistema_de_documentos_sei/geaads/geaads.html", dados=[])

def limpar_prefixo_cre(valor):
    if not valor:
        return ""
    texto = str(valor).replace('\n', ' ').replace('\r', '').strip()
    texto_upper = texto.upper()
    if texto_upper.startswith("CRE-"):
        return texto[4:].strip()
    elif texto_upper.startswith("CRE -"):
        return texto[5:].strip()
    elif texto_upper.startswith("CRE "):
        return texto[4:].strip()
    return texto

@sistema_de_documentos_sei_blueprint.route("/geaads_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def geaads_page():
    try:
        query = request.args.get("query", default=None, type=str)
        page = request.args.get("page", default=1, type=int)
        hoje = datetime.now()
        ref_mes = request.args.get("ref_mes", default=hoje.month, type=int)
        ref_ano = request.args.get("ref_ano", default=hoje.year, type=int)
        filtro = request.args.get("filtro", default="todos", type=str)
        cre_filtro = limpar_prefixo_cre(request.args.get("cre_filtro", default="TODOS", type=str))

        # 1. Dados da tbETL (.accdb)
        resultado_todos = listar_tbETL(
            query=query,
            page=1,
            page_size=999999,
            ref_mes=ref_mes,
            ref_ano=ref_ano
        )

        if resultado_todos['status'] == 'error':
            flash(f"Erro: {resultado_todos['message']}", "error")
            return render_template("sistema_de_documentos_sei/geaads/geaads.html", dados=[], cres=[], tem_sem_cre=False)

        vinculos_todos = [
            item.get("vinculo") 
            for item in resultado_todos['data'] 
            if item.get("vinculo")
        ]

        # 2. Busca DADOS OFICIAIS DE CRE E MUNICÍPIO via API
        mapa_unidades_oficial = {}
        try:
            resp_unidades = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_dados_unidade_vinculos",
                json={"vinculos": vinculos_todos},
                timeout=10
            )
            if resp_unidades.status_code == 200 and resp_unidades.json().get("status") == "success":
                raw_map = resp_unidades.json().get("data", {})
                mapa_unidades_oficial = {int(k): v for k, v in raw_map.items()}
        except Exception as e:
            print(f"Erro ao buscar unidades oficiais: {e}")

        # 3. Busca checkmarks via API
        cpfs_checkmarked = set()
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_checkmark_probatorio",
                json={"vinculos": vinculos_todos},
                timeout=10
            )
            if response.status_code == 200 and response.json().get("status") == "success":
                for item in response.json().get("data", []):
                    cpf_limpo = item.get("cpf", "").replace(".", "").replace("-", "")
                    cpfs_checkmarked.add(cpf_limpo)
        except Exception as e:
            print(f"Erro ao buscar checkmarks: {e}")

        # 4. Sobrescreve CRE e Município limpando prefixos "CRE-"
        cres_set = set()
        tem_sem_cre = False

        for item in resultado_todos['data']:
            v_num = item.get("vinculo")
            
            if v_num and int(v_num) in mapa_unidades_oficial:
                dados_oficiais = mapa_unidades_oficial[int(v_num)]
                if dados_oficiais.get("cre"):
                    item["cre"] = dados_oficiais["cre"]
                if dados_oficiais.get("municipio"):
                    item["municipio"] = dados_oficiais["municipio"]

            # Sanitização e Remoção do prefixo CRE-
            cre_limpa = limpar_prefixo_cre(item.get("cre"))
            item["cre"] = cre_limpa

            if cre_limpa and cre_limpa.upper() not in ["-", "NONE", "NULL", "UNDEFINED"]:
                cres_set.add(cre_limpa)
            else:
                tem_sem_cre = True

        cres_disponiveis = sorted(list(cres_set))

        # 5. Aplica os filtros de CRE e Status Marcado/Não Marcado
        dados_filtrados = []
        cre_filtro_upper = cre_filtro.upper()

        for item in resultado_todos['data']:
            cpf_clean = item.get("cpf", "").replace(".", "").replace("-", "")
            is_checked = cpf_clean in cpfs_checkmarked
            item["checkmarked"] = is_checked

            item_cre_upper = str(item.get("cre") or "").strip().upper()
            is_empty_cre = (not item_cre_upper) or (item_cre_upper in ["-", "NONE", "NULL", "UNDEFINED"])

            if cre_filtro_upper != "TODOS":
                if cre_filtro_upper == "SEM_CRE":
                    if not is_empty_cre:
                        continue
                elif item_cre_upper != cre_filtro_upper:
                    continue

            if filtro == "todos":
                dados_filtrados.append(item)
            elif filtro == "marcados" and is_checked:
                dados_filtrados.append(item)
            elif filtro == "nao_marcados" and not is_checked:
                dados_filtrados.append(item)

        # 6. Paginação
        page_size = 15
        total = len(dados_filtrados)
        paginas = max(1, (total + page_size - 1) // page_size)
        if page > paginas:
            page = paginas

        offset = (page - 1) * page_size
        dados_paginados = dados_filtrados[offset:offset + page_size]

        return render_template(
            "sistema_de_documentos_sei/geaads/geaads.html",
            title="GEAADS — tbETL",
            hide_btn_voltar=True,
            dados=dados_paginados,
            total=total,
            paginas=paginas,
            pagina_atual=page,
            query=query,
            ref_mes=ref_mes,
            ref_ano=ref_ano,
            filtro=filtro,
            cre_filtro=cre_filtro,
            cres=cres_disponiveis,
            tem_sem_cre=tem_sem_cre,
            meses=range(1, 13),
            anos=list(range(2023, 2031))
        )

    except Exception as e:
        print(f"Erro em geaads_page: {str(e)}")
        flash(f"Erro interno: {str(e)}", "error")
        return render_template("sistema_de_documentos_sei/geaads/geaads.html", dados=[], cres=[], tem_sem_cre=False)
    
@sistema_de_documentos_sei_blueprint.route("/incluir_processo", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Documentos SEI", descricao_nivel_minimo="Usuário")
def incluir_processo():
    try:
        # 1. Pega o Servidor ID da sessão
        servidor_id = session.get("servidor", {}).get("id")
        
        # 2. Faz a verificação na API interna
        resp_permissao = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/verificar_permissao_incluir_processo",
            json={"servidor_id": servidor_id}
        )
        
        # 3. Bloqueia acesso se não for success
        if not resp_permissao.ok or resp_permissao.json().get("status") != "success":
            msg = resp_permissao.json().get("message", "Sem permissão de acesso.") if resp_permissao.ok else "Erro de comunicação com a API."
            flash(msg, "warning")
            return redirect(url_for('sistema_de_documentos_sei.geaads_page'))
        
        # 4. Pegar o modo diretamente da resposta da API
        modo = resp_permissao.json().get("modo")

        query = request.args.get("query", default=None, type=str)
        status_filtro = request.args.get("status_filtro", default=None, type=str)
        tipo_execucao = request.args.get("tipo_execucao", default="em_execucao", type=str)
        filtro_pdf = request.args.get("filtro_pdf", default="", type=str)
        filtro_processo = (request.args.get("filtro_processo", default="", type=str) or "").strip()
        filtro_portaria = (request.args.get("filtro_portaria", default="", type=str) or "").strip()

        # Sanitiza o parâmetro do filtro de CRE recebido na URL
        cre_filtro = limpar_prefixo_cre(request.args.get("cre_filtro", default="", type=str))
        
        page = request.args.get("page", default=1, type=int)
        page_size = 15
        
        # Pega os dados brutos da API (todos os verificados)
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_checkmark_completo",
            json={}
        )

        dados_brutos = []
        if response.status_code == 200:
            api_resultado = response.json()
            if api_resultado.get("status") == "success":
                dados_brutos = api_resultado.get("data", [])

        # Sanitiza e remove o prefixo CRE- em todos os itens retornados
        for item in dados_brutos:
            item["cre"] = limpar_prefixo_cre(item.get("cre"))

        # 1. Separação por Tipo de Execução e extração de referências disponíveis
        dados_base = []
        meses_disponiveis = set()
        anos_disponiveis = set()

        for item in dados_brutos:
            if tipo_execucao == "em_execucao":
                # Se não tem referência vinculada, está em execução
                if item.get("referencia_id") is None:
                    dados_base.append(item)
            else:
                # Se tem referência, está concluído no passado
                if item.get("referencia_id") is not None:
                    dados_base.append(item)
                    if item.get("ref_mes"): meses_disponiveis.add(item.get("ref_mes"))
                    if item.get("ref_ano"): anos_disponiveis.add(item.get("ref_ano"))

        meses_disponiveis = sorted(list(meses_disponiveis))
        anos_disponiveis = sorted(list(anos_disponiveis))

        # Extrair CREs disponíveis (agora limpas sem o prefixo CRE-)
        cres_disponiveis = set()
        for item in dados_base:
            cre_val = item.get("cre")
            if cre_val and cre_val.upper() not in ["-", "NONE", "NULL", "UNDEFINED"]:
                cres_disponiveis.add(cre_val)
        cres_disponiveis = sorted(list(cres_disponiveis))

        # 2. Filtragem de Mês e Ano (Aplica APENAS se estiver em 'concluidos')
        ref_mes = request.args.get("ref_mes", type=int)
        ref_ano = request.args.get("ref_ano", type=int)

        if tipo_execucao == "concluidos":
            # Auto-seleciona o último mês/ano disponível caso não tenha selecionado
            if not ref_ano and anos_disponiveis: ref_ano = anos_disponiveis[-1]
            if not ref_mes and meses_disponiveis: ref_mes = meses_disponiveis[-1]
            
            if ref_mes:
                dados_base = [item for item in dados_base if item.get("ref_mes") == ref_mes]
            if ref_ano:
                dados_base = [item for item in dados_base if item.get("ref_ano") == ref_ano]

        # 3. Filtro de PDFs (Tem 2 ou Faltam PDFs)
        if filtro_pdf == "tem_pdfs":
            dados_base = [d for d in dados_base if d.get("caminho_parecer") and d.get("caminho_consolidado")]
        elif filtro_pdf == "faltam_pdfs":
            dados_base = [d for d in dados_base if not (d.get("caminho_parecer") and d.get("caminho_consolidado"))]

        # 4. Filtro de Status
        if status_filtro:
            dados_base = [item for item in dados_base if item.get("status") == status_filtro]

        # Filtro por CRE (Insensível a maiúsculas e minúsculas)
        if cre_filtro:
            cre_filtro_upper = cre_filtro.upper()
            dados_base = [
                item for item in dados_base 
                if str(item.get("cre") or "").strip().upper() == cre_filtro_upper
            ]

        # Filtro por Processo
        if filtro_processo:
            proc_lower = filtro_processo.lower()
            dados_base = [
                item for item in dados_base
                if proc_lower in str(item.get("processo") or "").lower()
            ]

        # Filtro por N° Portaria
        if filtro_portaria:
            port_lower = filtro_portaria.lower()
            dados_base = [
                item for item in dados_base
                if port_lower in str(item.get("numero_portaria") or "").lower()
            ]

        # 5. Filtro textual
        if query:
            query_lower = query.lower()
            dados_base = [
                item for item in dados_base
                if query_lower in str(item.get("cpf") or "").lower()
                or query_lower in str(item.get("nome") or "").lower()
                or query_lower in str(item.get("vinculo_numero") or "").lower()
                or query_lower in str(item.get("processo") or "").lower()
                or query_lower in str(item.get("numero_portaria") or "").lower()
            ]

        # Paginação
        total = len(dados_base)
        paginas = max(1, (total + page_size - 1) // page_size)
        if page > paginas:
            page = paginas
        offset = (page - 1) * page_size
        dados_paginados = dados_base[offset:offset + page_size]

        return render_template(
            "sistema_de_documentos_sei/geaads/incluir_processo/incluir_processo.html",
            title="Incluir Processo SEI",
            hide_btn_voltar=True,
            dados=dados_paginados,
            total=total,
            paginas=paginas,
            pagina_atual=page,
            query=query,
            status_filtro=status_filtro,
            tipo_execucao=tipo_execucao,
            filtro_pdf=filtro_pdf,
            filtro_processo=filtro_processo,
            filtro_portaria=filtro_portaria,
            cres=cres_disponiveis,
            cre_filtro=cre_filtro,
            ref_mes=ref_mes,
            ref_ano=ref_ano,
            meses=meses_disponiveis,
            anos=anos_disponiveis,
            modo=modo
        )

    except Exception as e:
        flash(f"Erro interno: {str(e)}", "error")
        return redirect(url_for('sistema_de_documentos_sei.geaads_page'))
    
@sistema_de_documentos_sei_blueprint.route("/marcar_probatorio", methods=["POST"])
@login_requerido()
def marcar_probatorio():
    """
    Proxy: encaminha para a API marcar/desmarcar checkmark.
    """
    try:
        data = request.get_json()
        
        # Se for desmarcar, envia verificado=0
        if not data.get("checkmarked", True):
            data["verificado"] = 0
        else:
            data["verificado"] = 1
            
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/marcar_probatorio",
            json=data
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/salvar_portaria", methods=["POST"])
@login_requerido()
def salvar_portaria():
    """
    Proxy: encaminha para a API salvar o número da portaria.
    """
    try:
        data = request.get_json()
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/salvar_portaria",
            json=data
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
# @sistema_de_documentos_sei_blueprint.route("/gerar_procedimento_docs_geaads", methods=["POST"])
# @login_requerido()
# def gerar_procedimento_docs_geaads():
#     """
#     Gera o procedimento/documento para o vínculo informado.
#     """
#     try:
#         data = request.get_json()

#         # Buscar mais informações do 
#         response = requests_session.post(
#             f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_processo_geaads",
#             json=data
#         )

#         if response.status_code != 200:
#             return jsonify({"status": "error", "message": "Erro ao buscar dados do vínculo"}), 400

#         api_resultado = response.json()
#         if api_resultado.get("status") != "success":
#             return jsonify(api_resultado), 400

#         dados_vinculo = api_resultado.get("data", {})

#         gerar_procedimento_docs(dados_vinculo)

#         return jsonify(response.json()), response.status_code
#     except Exception as e:
#         return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/gerar_lote_docs_geaads", methods=["POST"])
@login_requerido()
def gerar_lote_docs_geaads():
    try:
        data = request.get_json()
        tipo_lote = data.get("tipo_lote")

        credentials = data.get("credentials")

        # Variáveis Botão 4
        assinatura_supervisora = None
        cargo_supervisora = None
        nome_gerente = None
        cargo_gerente = None
        num_bloco_assinatura_supvf = None

        # Variáveis Botão 5
        assinatura_secretaria = None
        cargo_secretaria = None
        assinatura_gerente_geaads = None
        cargo_gerente_geaads = None
        nome_superintendente_sgdp = None
        cargo_superintendente_sgdp = None
        num_bloco_assinatura_geaads_sgdp = None
        num_bloco_assinatura_geaads_gab = None
        num_bloco_interno_geaads = None


        # =================================================================
        # BOTÃO 2: EXPORTAR EXCEL (Agora recebe 'processo_geaads')
        # =================================================================
        if tipo_lote == "processo_geaads":
            response_api = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/exportar_lote_excel",
                json={"status": "processo_geaads"} # Se a sua API precisar saber qual status exportar
            )

            if response_api.status_code != 200:
                msg = response_api.json().get("message", "Erro ao exportar lote")
                return jsonify({"status": "error", "message": msg}), 400

            hoje = datetime.now()
            
            return send_file(
                io.BytesIO(response_api.content),
                as_attachment=True,
                download_name=f"Relatorio_GEAADS_{hoje.month}_{hoje.year}.xlsx",
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # =================================================================
        # BOTÃO 4: GERAR INFO FUNCIONAL SUPVF (Agora recebe 'numero_portaria')
        # =================================================================
        if tipo_lote == "numero_portaria":
            dados_assinatura = data.get("assinaturas")
            
            if dados_assinatura:
                assinatura_supervisora = dados_assinatura.get("assinatura_supervisora")
                cargo_supervisora = dados_assinatura.get("cargo_supervisora")
                nome_gerente = dados_assinatura.get("nome_gerente")
                cargo_gerente = dados_assinatura.get("cargo_gerente")
                num_bloco_assinatura_supvf = dados_assinatura.get("num_bloco_assinatura_supvf")

        # =================================================================
        # BOTÃO 5: GERAR PORTARIA E DESPACHO (Recebe 'doc_supvf')
        # =================================================================
        if tipo_lote == "doc_supvf":
            dados_assinatura = data.get("assinaturas")
            
            if dados_assinatura:
                assinatura_secretaria = dados_assinatura.get("assinatura_secretaria")
                cargo_secretaria = dados_assinatura.get("cargo_secretaria")
                assinatura_gerente_geaads = dados_assinatura.get("assinatura_gerente_geaads")
                cargo_gerente_geaads = dados_assinatura.get("cargo_gerente_geaads")
                nome_superintendente_sgdp = dados_assinatura.get("nome_superintendente_sgdp")
                cargo_superintendente_sgdp = dados_assinatura.get("cargo_superintendente_sgdp")
                num_bloco_assinatura_geaads_sgdp = dados_assinatura.get("num_bloco_assinatura_geaads_sgdp")
                num_bloco_assinatura_geaads_gab = dados_assinatura.get("num_bloco_assinatura_geaads_gab")
                num_bloco_interno_geaads = dados_assinatura.get("num_bloco_interno_geaads")

        # LÓGICA NORMAL DE AUTOMAÇÃO (LOTE)
        lista_vinculos = data.get("vinculos", [])
        if not lista_vinculos:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_todos_vinculos_filtrados",
                json={
                    "status": tipo_lote
                }
            )
            if response.status_code != 200:
                return jsonify({"status": "error", "message": "Erro ao buscar lista"}), 400
            lista_vinculos = response.json().get("data", [])

        if not lista_vinculos:
            return jsonify({"status": "error", "message": "Nenhum registro apto encontrado. Verifique se os PDFs foram anexados."}), 400

        resultados = executar_lote_geaads_service(
            lista_vinculos=lista_vinculos,
            credentials=credentials,
            assinatura_supervisora=assinatura_supervisora,
            cargo_supervisora=cargo_supervisora,
            nome_gerente=nome_gerente,
            cargo_gerente=cargo_gerente,
            assinatura_secretaria=assinatura_secretaria,
            cargo_secretaria=cargo_secretaria,
            assinatura_gerente_geaads=assinatura_gerente_geaads,
            cargo_gerente_geaads=cargo_gerente_geaads,
            nome_superintendente_sgdp=nome_superintendente_sgdp,
            cargo_superintendente_sgdp=cargo_superintendente_sgdp,
            tipo_lote=tipo_lote,
            num_bloco_assinatura_supvf=num_bloco_assinatura_supvf,
            num_bloco_assinatura_geaads_sgdp=num_bloco_assinatura_geaads_sgdp,
            num_bloco_assinatura_geaads_gab=num_bloco_assinatura_geaads_gab,
            num_bloco_interno_geaads=num_bloco_interno_geaads
        )
        return jsonify({"status": "success", "resultados": resultados, "total_processado": len(lista_vinculos)}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_documentos_sei_blueprint.route("/salvar_data_efetivo", methods=["POST"])
@login_requerido()
def salvar_data_efetivo():
    try:
        data = request.get_json()
        vinculo_id = data.get("vinculo_id")
        data_efetivo = data.get("data_efetivo_sei")

        if not vinculo_id or not data_efetivo:
            return jsonify({"status": "error", "message": "Dados incompletos"}), 400

        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_data_efetivo_geaads",
            json=data
        )
        
        # CORREÇÃO: Adicionado .status_code
        if response.status_code != 200:
            # Tenta pegar a mensagem de erro da API se existir
            msg = response.json().get("message") if response.status_code == 400 else "Erro ao atualizar data"
            return jsonify({"status": "error", "message": msg}), 500

        return jsonify({"status": "success", "message": "Data atualizada"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/importar_portarias_excel", methods=["POST"])
@login_requerido()
def importar_portarias_excel():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Nenhum arquivo enviado.'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Arquivo inválido.'}), 400

        # 1. Lendo o Excel com pandas
        try:
            df = pd.read_excel(file)
        except Exception as e:
            return jsonify({'success': False, 'error': 'Não foi possível ler o arquivo Excel. Certifique-se de que é um formato válido.'}), 400

        # 2. Verifica se as colunas obrigatórias existem
        if 'Processo Gerado' not in df.columns or 'Portaria' not in df.columns:
            return jsonify({
                'success': False, 
                'error': 'O arquivo deve conter as colunas exatas: "Processo Gerado" e "Portaria".'
            }), 400

        df_filtrado = df.dropna(subset=['Processo Gerado', 'Portaria'])

        dados_para_api = []
        for index, row in df_filtrado.iterrows():
            dados_para_api.append({
                "processo": str(row['Processo Gerado']).strip(),
                "portaria": str(row['Portaria']).strip()
            })

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/importar_lote_excel_portarias",
            json={"registros": dados_para_api}
        )
        resultado = response.json()

        return jsonify(resultado), response.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

BASE_PATH_PDFS_GEAADS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads\pareceres"

@sistema_de_documentos_sei_blueprint.route("/upload_pareceres_geaads", methods=["POST"])
@login_requerido()
def upload_pareceres_geaads():
    try:
        vinculo_id = request.form.get("vinculo_id")
        tipo = request.form.get("tipo")  # 'Parecer' ou 'Consolidado'
        arquivo = request.files.get("arquivo")

        if not vinculo_id or not tipo or not arquivo:
            return jsonify({"status": "error", "message": "Dados incompletos enviados."}), 400

        pasta_vinculo = os.path.join(BASE_PATH_PDFS_GEAADS, str(vinculo_id))
        if not os.path.exists(pasta_vinculo):
            os.makedirs(pasta_vinculo)

        nome_seguro = secure_filename(arquivo.filename)
        nome_final = f"{nome_seguro}"
        
        caminho_final = os.path.join(pasta_vinculo, nome_final)
        arquivo.save(caminho_final)

        # =========================================================
        # Chamada para a API salvar o caminho no banco de dados
        # =========================================================
        dados_para_api = {
            "vinculo_id": vinculo_id,
            "tipo": tipo,
            "caminho_arquivo": caminho_final
        }
        
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/inserir_pdf_pareceres",
            json=dados_para_api
        )
        resultado_api = response.json()
        
        if not resultado_api.get("success"):
            # Opcional: apagar o arquivo se o banco falhar
            os.remove(caminho_final)
            return jsonify({"status": "error", "message": f"Arquivo salvo, mas erro ao registrar no banco: {resultado_api.get('error')}"}), 500

        return jsonify({"status": "success", "message": f"{tipo} salvo e registrado com sucesso!"}), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/extrair_portarias_e_enviar_lote", methods=["POST"])
@login_requerido()
def extrair_portarias_e_enviar_lote():
    try:
        data = request.get_json()
        tipo_lote = data.get("tipo_lote")
        diretorios = data.get("diretorios")

        # LÓGICA NORMAL DE AUTOMAÇÃO (LOTE)
        lista_vinculos = data.get("vinculos", [])
        if not lista_vinculos:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_todos_vinculos_filtrados",
                json={
                    "status": tipo_lote
                }
            )
            if response.status_code != 200:
                return jsonify({"status": "error", "message": "Erro ao buscar lista"}), 400
            lista_vinculos = response.json().get("data", [])

        if not lista_vinculos:
            return jsonify({"status": "error", "message": "Nenhum registro apto encontrado. Verifique se os PDFs foram anexados."}), 400
        
        # Capture the results from the service
        resultados = executar_conclusao_lote_service(lista_vinculos, diretorios)
        
        # MUST RETURN THE SUCCESSFUL RESPONSE HERE
        return jsonify({
            "status": "success", 
            "message": "Lote processado com sucesso", 
            "data": resultados
        }), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/buscar_usuarios", methods=["POST"])
@login_requerido()
def home_page_criar_acessos_opcoes_api():
    try:
        cpf_ou_nome = request.json.get("cpf")

        # Chama a API correta
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/get_usuarios_by_cpf_or_nome",
            json={"cpf": cpf_ou_nome}
        )

        if response.status_code != 200:
            return jsonify({"status": "error", "message": "Erro ao buscar lista"}), 400
            
        # Pega a lista retornada pelo service
        # O service retorna uma lista diretamente, então response.json() já é a lista [ {nome: ..., cpf:...} ]
        lista_usuarios = response.json() 

        # Retorna a lista para o JavaScript (exatamente como no Sistema de Acessos)
        return jsonify(lista_usuarios), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/salvar_parametros", methods=["POST"])
@login_requerido()
def salvar_parametros():
    """
    Recebe um dicionário JSON {elemento: valor} e repassa para a API salvar.
    """
    try:
        dados = request.get_json()
        usuario_id = session["usuario"]["id"]
        
        # Repassa o payload inteiro para a API
        payload = {
            "parametros": dados,
            "usuario_id": usuario_id
        }

        # Repassa para a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/salvar_parametros",
            json=payload # Envia o payload estruturado
        )
        
        if response.status_code == 200:
            return jsonify({"status": "success", "message": "Parâmetros salvos com sucesso!"}), 200
        else:
            erro = response.json().get("error", "Erro desconhecido na API")
            return jsonify({"status": "error", "message": erro}), response.status_code
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/carregar_parametros", methods=["GET"])
@login_requerido()
def carregar_parametros():
    """
    Solicita à API todos os parâmetros salvos no formato {elemento: valor}.
    """
    try:
        # GET na API não precisa de payload
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/carregar_parametros"
        )

        if response.status_code == 200:
            # Retorna exatamente a estrutura de dados que o frontend espera
            dados_api = response.json()
            return jsonify({"status": "success", "data": dados_api}), 200
        else:
            erro = response.json().get("error", "Erro ao carregar parâmetros da API")
            return jsonify({"status": "error", "message": erro}), response.status_code

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_documentos_sei_blueprint.route("/visualizar_pdf_geaads/<int:vinculo_id>/<string:tipo>", methods=["GET"])
@login_requerido()
def visualizar_pdf_geaads(vinculo_id, tipo):
    """
    Busca o caminho físico via API e serve o arquivo diretamente pelo Portal.
    """
    try:
        # Monta a URL da API
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_caminho_pdf_geaads/{vinculo_id}/{tipo}"
        
        # EXECUTA A REQUISIÇÃO HTTP (Faltava o requests_session.get)
        response = requests_session.get(url_api)

        if response.status_code != 200:
            msg_erro = response.json().get('message', 'Erro ao localizar metadados do arquivo.') if response.headers.get('Content-Type') == 'application/json' else response.text
            return f"<h3>Erro ao localizar arquivo: {msg_erro}</h3>", response.status_code

        dados = response.json()
        caminho_no_servidor = dados.get('caminho')

        if not caminho_no_servidor or not os.path.exists(caminho_no_servidor):
            logger.error(f"Arquivo não encontrado no disco: {caminho_no_servidor}")
            return "<h3>Arquivo físico não encontrado no diretório do servidor.</h3>", 404

        return send_file(
            caminho_no_servidor,
            mimetype='application/pdf',
            as_attachment=False
        )

    except Exception as e:
        logger.error(f"Erro na rota visualizar_pdf_geaads: {str(e)}")
        return f"<h3>Erro interno: {str(e)}</h3>", 500