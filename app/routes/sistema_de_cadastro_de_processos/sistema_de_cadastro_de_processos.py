# Imports padrões
import logging
import os
import traceback
import requests
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from selenium.common.exceptions import TimeoutException, WebDriverException
from datetime import datetime
import json
import re

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido, get_nivel_acesso_usuario
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_cadastro_de_processos.processos_sei_service import listar_processos_por_unidade_e_atribuicao
from app.services.sistema_de_cadastro_de_processos.criar_documento import inserir_documento_service
from app.services.sistema_de_cadastro_de_processos.consulta_sei import consultar_sei
from app.services.sistema_de_cadastro_de_processos.atualizar_processos_unidade import executar_atualizacao_sei_por_unidade_service
from app.services.sistema_de_cadastro_de_processos.historico_funcional import *
from app.services.sistema_de_cadastro_de_processos.gemos_mdl.gemos_mdl import ocorrencia_modulacoes, ocorrencia_modulacoes_lote
from app.services.sistema_de_cadastro_de_processos.suspe_sfr.suspe_sfr import inativar_servidor_bot, inativar_servidores_lote_bot
from app.services.sistema_de_cadastro_de_processos.suap.geral import gerar_docs
from app.utils.acessos_utils import save_user_data
from app.services.sistema_de_cadastro_de_processos.suap.lote import executar_lote
from app.services.sistema_de_cadastro_de_processos.gefop.etapa_final import finalizar_vinculo_rhnet
from app.services.sistema_de_cadastro_de_processos.gefop.lote_finalizar import executar_lote_finalizar
from ...services.sistema_de_cadastro_de_processos.gefop.bot_contra_cheques import bot_contracheques_service, visualizar_pdf_contra_cheques_service
from app.services.sistema_de_cadastro_de_processos.suap.retificados.geral_retificado import gerar_docs_retificados
from app.services.sistema_de_cadastro_de_processos.suap.retificados.apostila_retificada import apostila_ja_gerada, montar_modelo_apostila_retificada, validar_apostila_retificada
from app.services.sistema_de_cadastro_de_processos.suap.referencia_sei import ReferenciaSeiErro, consultar_referencia_sei, listar_documentos_processo_sei
from app.services.sistema_de_documentos_sei.sgdp.processos_sei_sgdp import listar_processos_por_unidade_e_atribuicao_sgdp

sistema_de_cadastro_de_processos_blueprint = Blueprint('sistema_de_cadastro_de_processos', __name__)

@sistema_de_cadastro_de_processos_blueprint.route("/", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def menu():
    """
    Menu Principal: Consulta API para saber quais cards mostrar.
    """
    try:

        api_base_url = os.getenv('API_BASE_URL')
        # 1. Chama a API para pegar os cartoes permitidos
        servidor_id = session["servidor"]["id"]

        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_acesso_cartoes", json={"servidor_id": servidor_id}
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
        session.setdefault("cartoes_permitidos", {})["Sistema de Aposentadoria"] = cartoes_permitidos
        session.modified = True

        # 2. Renderiza o menu
        # Passa a lista para o template decidir quais cards mostrar
        return render_template(
            "sistema_de_cadastro_de_processos/menu/menu.html",
            cartoes_permitidos=cartoes_permitidos
        )

    except Exception as e:
        logging.error(f"Erro em menu: {e}\n{traceback.format_exc()}")
        flash(f"Erro interno ao carregar menu: {str(e)}", "error")
        return render_template("sistema_de_cadastro_de_processos/menu/menu.html", cartoes_permitidos=[])

# ======================================================================
# GOIASPREV
# ======================================================================

@sistema_de_cadastro_de_processos_blueprint.route("/goiasprev", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def goiasprev_page():
    
    api_base_url = os.getenv('API_BASE_URL')
    
    # 1. LÓGICA DE REFERÊNCIA PADRÃO (Regra do dia 19)
    hoje = datetime.now()
    mes_padrao = hoje.month
    ano_padrao = hoje.year

    # Se hoje for depois do dia 19, a folha atual está fechada, 
    # então sugerimos a próxima referência.
    if hoje.day > 19:
        if mes_padrao == 12:
            mes_padrao = 1
            ano_padrao += 1
        else:
            mes_padrao += 1

    # -------------------------------------------------------------------------
    # LÓGICA DO POST (Salvar Processo)
    # -------------------------------------------------------------------------
    if request.method == "POST":
        try:
            # Prepara os dados para enviar para a API
            # Note que pegamos mes/ano do form caso o usuário tenha alterado manualmente
            payload = {
                "vinculo_id": request.form.get("vinculo_id"),
                "processo": request.form.get("processo"),
                "portaria": request.form.get("portaria"),
                "data_publicacao": request.form.get("data_publicacao"),
                "mes": request.form.get("mes"),
                "ano": request.form.get("ano")
            }

            # Chama o Serviço da API
            response = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/goiasprev/processos",
                json=payload
            )

            if response.ok:
                flash("Processo Goiasprev cadastrado com sucesso!", "success")
            else:
                msg = response.json().get("message", "Erro desconhecido")
                flash(f"Erro ao salvar: {msg}", "error")

        except Exception as e:
            logging.error(f"Erro em goiasprev_page: {e}\n{traceback.format_exc()}")
            flash(f"Erro de conexão ao tentar salvar: {str(e)}", "error")
            
        return redirect(url_for('sistema_de_cadastro_de_processos.goiasprev_page'))

    # -------------------------------------------------------------------------
    # LÓGICA DO GET (Carregar Lista)
    # -------------------------------------------------------------------------
    lista_processos = []
    try:
        response = requests_session.get(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/goiasprev/processos"
        )
        if response.ok:
            lista_processos = response.json().get("data", [])
    except Exception as e:
        logging.error(f"Erro em goiasprev_page: {e}\n{traceback.format_exc()}")
        flash(f"Não foi possível carregar a lista: {e}", "warning")

    # Retornamos mes_padrao e ano_padrao para o template selecionar automaticamente
    return render_template(
        "sistema_de_cadastro_de_processos/goiasprev/goiasprev.html",
        title="Módulo Goiasprev",
        processos=lista_processos,
        mes_padrao=mes_padrao,
        ano_padrao=ano_padrao,
        now=hoje
    )

# =================================================================================================
# ROTA PROXY AJAX: Busca Servidor por CPF
# =================================================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/goiasprev/buscar_servidor/<cpf>", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def goiasprev_buscar_servidor_proxy(cpf):
    """
    Rota auxiliar chamada pelo JavaScript via AJAX.
    Ela repassa a chamada para a API.
    """
    try:
        api_base_url = os.getenv('API_BASE_URL')
        
        # Chama a API
        response = requests_session.get(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/goiasprev/buscar_servidor/{cpf}"
        )
        
        # Retorna o JSON da API para o JavaScript do navegador
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em goiasprev_buscar_servidor_proxy: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ======================================================================
# CADASTRO DE PROCESSOS APOSENTADORIA
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/aposentadoria", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def aposentadoria_page():
    # 1. Capture Params
    query = request.args.get('query', default='', type=str)
    page = request.args.get("page", 1, type=int)
    
    # New Filters
    filtro_ano = request.args.get('filtro_ano', default='', type=str)
    filtro_mes = request.args.get('filtro_mes', default='', type=str)
    filtro_dia = request.args.get('filtro_dia', default='', type=str)
    filtro_novos = request.args.get('filtro_novos', default='', type=str)
    filtro_unidade = request.args.get('filtro_unidade', default='', type=str)
    filtro_sem_cpf = request.args.get('filtro_sem_cpf', default='', type=str)

    # Botões ficam escondidos se a página cair no except antes de calcular as permissões
    exibir_botao_corset = False
    exibir_btn_edit_html = False
    exibir_btn_atualizar_html = False

    try:
        servidor_id = session["servidor"]["id"]
        ids_permitidos_corset = [36006, 30469, 13522, 35844, 29984, 32523, 42446, 39733, 24938, 514991, 22890]
        exibir_botao_corset = servidor_id in ids_permitidos_corset
        ids_permitidos_editar_html = [36006, 13197, 42446, 39733, 22890, 36865, 517644]
        exibir_btn_edit_html = servidor_id in ids_permitidos_editar_html
        ids_permitidos_processos = [36006, 42446, 39733, 22890, 24650, 36865, 517644, 13197]
        exibir_btn_atualizar_html = servidor_id in ids_permitidos_processos
        
        # 2. Call Service with Filters
        resultado = listar_processos_por_unidade_e_atribuicao(
            servidor_id=servidor_id,
            page=page,
            per_page=15,
            search_query=query,
            filtro_ano=filtro_ano,
            filtro_mes=filtro_mes,
            filtro_dia=filtro_dia,
            filtro_novos=filtro_novos,
            filtro_unidade=filtro_unidade,
            filtro_sem_cpf=filtro_sem_cpf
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

    filtros_disponiveis = processos_data.get("filtros_disponiveis", {})
    unidades_disponiveis = processos_data.get("unidades_disponiveis", [])

    # 3. Pass filters back to template
    return render_template("sistema_de_cadastro_de_processos/home/home.html", 
        processos=processos_data["items"],
        hide_btn_voltar=True,
        page=page,
        query=query,
        pages=processos_data["pages"],
        total=processos_data["total"],
        assuntos=[],
        exibir_botao_corset=exibir_botao_corset,
        exibir_btn_edit_html=exibir_btn_edit_html,
        exibir_btn_atualizar_html=exibir_btn_atualizar_html,

        # Passa explicitamente para o template
        filtros_disponiveis=filtros_disponiveis,
        unidades_disponiveis=unidades_disponiveis,

        # FILTERS
        filtro_ano=filtro_ano,
        filtro_mes=filtro_mes,
        filtro_dia=filtro_dia,
        filtro_novos=filtro_novos,
        filtro_unidade=filtro_unidade,
        filtro_sem_cpf=filtro_sem_cpf
    )

# --- ROTA 1: Retorna as unidades para o Modal (JSON) ---
@sistema_de_cadastro_de_processos_blueprint.route("get_unidades_modal", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_get_unidades_modal():
    """
    Rota chamada pelo JavaScript do Modal para listar as unidades.
    Chama a API /listar_unidades passando o ID do servidor.
    """
    try:
        servidor_id = session["servidor"]["id"]
        
        # Chama a API
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_unidades_modal"
        
        # Faz o POST para a API
        resp = requests_session.post(url_api, json={"servidor_id": servidor_id})
        
        if resp.ok:
            data = resp.json()
            if data.get("status") == "success":
                # Retorna a lista para o Frontend
                return jsonify({"status": "success", "unidades": data.get("lista_codigos", [])})
            else:
                return jsonify({"status": "error", "message": data.get("message")})
        else:
            return jsonify({"status": "error", "message": f"Erro na API: {resp.status_code}"})
            
    except Exception as e:
        logging.error(f"Erro em portal_get_unidades_modal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# --- ROTA 2: EXECUTA A ATUALIZAÇÃO (POST) ---
@sistema_de_cadastro_de_processos_blueprint.route("/executar_atualizacao_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def executar_atualizacao_sei():
    """
    Rota chamada quando o usuário clica em "Confirmar" no modal.
    """
    unidade_selecionada = request.form.get('unidade_selecionada')
    
    if not unidade_selecionada:
        flash("Nenhuma unidade selecionada.", "warning")
        return redirect(url_for('sistema_de_cadastro_de_processos.aposentadoria_page'))

    # Chama o serviço de scraping REAL (importado do arquivo atualizar_processos_unidade.py)
    # Este serviço roda o Selenium e salva no banco
    try:
        resultado = executar_atualizacao_sei_por_unidade_service(unidade_selecionada)
        
        if resultado['status'] == 'success':
            flash(f"Sucesso! {resultado['message']}", "success")
            registrar_log("info", f"Atualizou processos da unidade {unidade_selecionada}")
        else:
            flash(f"Erro ao atualizar: {resultado['message']}", "error")

    except Exception as e:
        logging.error(f"Erro em executar_atualizacao_sei: {e}\n{traceback.format_exc()}")
        logging.error(f"Erro crítico na rota de atualização: {e}")
        flash(f"Erro interno: {str(e)}", "error")
        
    return redirect(url_for('sistema_de_cadastro_de_processos.aposentadoria_page'))

@sistema_de_cadastro_de_processos_blueprint.route("/get_vinculos_by_cpf", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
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
        logging.error(f"Erro em home_page_criar_processo_buscar_vinculos: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}, 500


@sistema_de_cadastro_de_processos_blueprint.route("get_ocorrencias_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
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
        logging.error(f"Erro em portal_get_ocorrencias_vinculo: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/criar_documento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def home_page_criar_documento():
    try:
        # 1. Captura dos dados do formulário
        numero_processo = request.form.get("numero_processo_doc")
        id_unidade_processo = request.form.get("id_unidade_processo")
        cpf_raw = request.form.get("cpf_interessado_doc")
        vinculo_id = request.form.get("vinculo_interessado")
        tipo_documento = request.form.get("tipo_documento_selecao")

        servidor_id_raw = session["servidor"]["id"]

        artigo_termo_ciencia = None

        # Se for o grupo_carga_horaria, pegamos o valor do radio button
        if tipo_documento == "grupo_carga_horaria":
            subtipo = request.form.get("subtipo_carga_horaria")
            if subtipo:
                tipo_documento = subtipo # 'tabela_carga_horaria' ou 'planilha_carga_horaria'
            else:
                flash("Erro: Selecione um modelo de Carga Horária (Tabela ou Planilha).", "error")
                return redirect(url_for("sistema_de_cadastro_de_processos.aposentadoria_page", **request.args))

        # --- LÓGICA ESPECÍFICA PARA CARGA HORÁRIA (TABELA OU PLANILHA) ---
        nivel_progressao = None
        cargo_servidor = None
        cargo_id = None
        dados_tabela_hf = None
        dados_planilha_ch = None # Novo para Planilha

        if tipo_documento  in ["tabela_carga_horaria", "planilha_carga_horaria"]:
            response = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/buscar_letra_servidor",
                    json={"vinculo_id": vinculo_id} 
                )
            data_resp = response.json()
            nivel_progressao = data_resp.get("nivel_progressao", None)
            cargo_servidor = data_resp.get("cargo", None)
            cargo_id = data_resp.get("cargo_id", None)

        if tipo_documento == "tabela_carga_horaria":
            # Pega o JSON da tabela se necessário
            json_tabela = request.form.get("tabela_carga_horaria_json")
            if json_tabela:
                dados_tabela_hf = json.loads(json_tabela)

        elif tipo_documento == "planilha_carga_horaria":
            json_planilha = request.form.get("json_memoria_calculo_planilha")
            dados_financeiros_planilha = {
                "vencimento_base": request.form.get("fin_vencimento_base_200h"),
                "hora_aula": request.form.get("fin_valor_hora_aula"),
                "vencimento_mensal": request.form.get("fin_vencimento_mensal"),
                "vencimento_anual": request.form.get("fin_vencimento_anual"),
                "qq_porcentagem": request.form.get("fin_qq_porcentagem"),
                "qq_valor": request.form.get("fin_qq_valor_anual"),
                "total_geral": request.form.get("fin_total_geral"),
                "valor_mensal_final": request.form.get("fin_valor_mensal"),
                "total_horas": request.form.get("footer_total_horas_hidden"), 
                "media_final": request.form.get("media_carga_horaria"),
                "qq_quantidade": request.form.get("qq_quantidade_final"),
                "quadro_permanente": request.form.get("tbody_quadro_permanente"),
                "quadro_transitorio": request.form.get("tbody_quadro_transitorio"),
                # Salário mínimo vigente, vindo da API (formato "1.621,00")
                "salario_minimo": request.form.get("salario_minimo"),

                # NOVO: Captura o cargo e letra que vieram do JS (que já estão corrigidos para 2019 se for Art 3/6)
                # "cargo_nome": request.form.get("fin_cargo_nome"), 
                # "letra": request.form.get("fin_letra")

                # NOVO: Captura os campos editáveis do cabeçalho
                "cargo_editavel": request.form.get("cargo_editavel"),
                "classe_editada": request.form.get("classe_editada"),
                "tipo_nivel_ref": request.form.get("tipo_nivel_ref"),
                "nivel_ref_editado": request.form.get("nivel_ref_editado")

            }
            json_tabela = request.form.get("tabela_carga_horaria_json")
            try:
                dados_planilha_ch = json.loads(json_planilha)
                # Você pode passar os dados financeiros dentro do dicionário da planilha
                dados_planilha_ch['financeiro'] = dados_financeiros_planilha
                # CAPTURA DO NOVO CAMPO
                artigo_termo_ciencia = request.form.get("tipo_artigo_termo_ciencia")
                dados_planilha_ch['artigo_termo_ciencia'] = artigo_termo_ciencia

                # Fallback: inclui linhas adicionadas manualmente pelo usuário
                def parse_percentual(valor):
                    if not valor: return 0
                    texto = re.sub(r'[^0-9\.-]', '', valor)
                    try:
                        return int(round(float(texto)))
                    except:
                        return 0

                def parse_moeda(valor):
                    if not valor: return 0
                    texto = re.sub(r'[^0-9,\.-]', '', valor).replace('.', '').replace(',', '.')
                    try:
                        return float(texto)
                    except:
                        return 0

                descricao_vals = request.form.getlist("calculo_integral_descricao[]")
                percentual_vals = request.form.getlist("calculo_integral_percentual[]")
                valor_vals = request.form.getlist("calculo_integral_valor[]")
                manual_rubricas = []
                max_len = max(len(descricao_vals), len(percentual_vals), len(valor_vals))
                for i in range(max_len):
                    descricao = descricao_vals[i].strip() if i < len(descricao_vals) and descricao_vals[i] else ''
                    percentual = parse_percentual(percentual_vals[i]) if i < len(percentual_vals) else 0
                    valor_anual = parse_moeda(valor_vals[i]) if i < len(valor_vals) else 0
                    if descricao or valor_anual > 0:
                        manual_rubricas.append({
                            'nome': descricao or 'Valor Adicional',
                            'percentual': percentual,
                            'valor_anual': valor_anual,
                            'qtd_qq': 0
                        })

                if manual_rubricas:
                    existing = dados_planilha_ch.get('rubricas_calculadas', []) or []
                    for manual in manual_rubricas:
                        duplicate = any(
                            str(item.get('nome')).strip() == manual['nome'].strip() and
                            float(item.get('valor_anual', 0)) == float(manual['valor_anual'])
                            for item in existing
                        )
                        if not duplicate:
                            existing.append(manual)
                    dados_planilha_ch['rubricas_calculadas'] = existing
            except Exception:
                logging.error(f"Erro ao ler os dados da planilha de carga horária: {traceback.format_exc()}")
                flash("Não foi possível ler os dados da planilha. Recalcule a planilha e tente de novo.", "error")
                return redirect(url_for("sistema_de_cadastro_de_processos.aposentadoria_page", **request.args))

        # Captura genérica dos subtipos (Certidão ou Diligência)
        # Nota: No HTML, o select da diligência chama 'tipo_despacho_corset_sub' e da certidão 'tipo_certidao_corset_sub'
        # Vamos pegar o que estiver preenchido dependendo do tipo_documento
        tipo_certidao = None
        if tipo_documento == "certidao_corset":
            tipo_certidao = request.form.get("tipo_certidao_corset_sub")
        elif tipo_documento == "despacho_corset":
            tipo_certidao = request.form.get("tipo_despacho_corset_sub")

        # Dados para Despacho GOIASPREV
        artigo_goiasprev_final = None
        if tipo_documento == "despacho_goiasprev":
            # Get the select value
            sel_artigo = request.form.get("tipo_artigo_goiasprev")
            # Get the text area value (if OUTRO)
            txt_outro = request.form.get("outro_artigo_goiasprev_texto")
        
            # Validação: Selecione um artigo ou preencha o texto
            if not sel_artigo or (sel_artigo == "OUTRO" and not (txt_outro or "").strip()):
                flash("Selecione um artigo ou preencha o texto para 'Outro'.", "warning")
                return redirect(url_for("sistema_de_cadastro_de_processos.aposentadoria_page", **request.args))

            # Logic: If OUTRO, use the text area; otherwise use the select
            if sel_artigo == "OUTRO":
                artigo_goiasprev_final = txt_outro
            else:
                artigo_goiasprev_final = sel_artigo

        # --- VARIÁVEIS ESPECÍFICAS (Captura tudo, passa tudo, o Service decide o que usar) ---
    
        # 2. Certidão/CORSET > Cadastro de Processos (Evento/Despacho Padrão)
        evento_certidao_var = request.form.get("num_despacho_certidao")

        # 3. Certidão/CORSET > Licença Prêmio (Evento)
        evento_certidao_lp_var = request.form.get("num_evento_lp")

        # 4. Despacho/CORSET > Licença Prêmio (Evento)
        evento_despacho_lp_var = request.form.get("num_evento_despacho_lp")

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
        elif tipo_documento == "despacho_corset":
            texto_intro = request.form.get("texto_despacho_corset_intro")
        elif tipo_documento == "oficio_compulsoria":
            texto_intro = request.form.get("texto_oficio_compulsoria_intro")
        elif tipo_documento == "despacho_goiasprev":
            texto_intro = request.form.get("texto_goiasprev_intro")
        elif tipo_documento == "retificacao_casa_civil":
            texto_intro = request.form.get("texto_retificacao_casa_civil")
        elif tipo_documento == "despacho_suplic":
            texto_intro = request.form.get("texto_despacho_suplic_intro")
        elif tipo_documento == "notificacao_lp":
            texto_intro = request.form.get("texto_notificacao_lp_intro")

        nome_analista = session["servidor"]["nome"]
        detalhes_declaracao = request.form.getlist("detalhe_declaracao[]")

        # API Call para dados do servidor
        api_payload = {"cpf": cpf_raw, "vinculo_id": vinculo_id}
        api_resp = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_servidor_cre",
            json=api_payload
        )
        
        nome_servidor = "NOME NÃO ENCONTRADO"
        nome_cre = "COORDENAÇÃO REGIONAL NÃO IDENTIFICADA"
        numero_vinculo = ""
        
        if api_resp.ok:
            data_api = api_resp.json()
            if data_api.get("status") == "success":
                nome_servidor = data_api.get("nome_servidor", nome_servidor)
                numero_vinculo = data_api.get("numero_vinculo", numero_vinculo)
                nome_cre = data_api.get("nome_cre", nome_cre)
                if nome_cre == "COORDENAÇÃO REGIONAL NÃO IDENTIFICADA":
                    nome_cre = request.form.get("cre_interessado_doc")

        texto_status_final = ""
        if texto_status_list:
            texto_status_final = "<br>".join(texto_status_list)

        # --- CHAMADA DO SERVIÇO CORRIGIDA ---
        # Mapeamos as variáveis da rota (lado esquerdo) para os argumentos do serviço (lado direito)
        resultado = inserir_documento_service(
            id_unidade=id_unidade_processo,
            numero_processo=numero_processo,
            nome_servidor=nome_servidor,
            detalhes_declaracao=detalhes_declaracao,
            texto_intro=texto_intro,
            texto_status=texto_status_final,
            nome_analista=nome_analista,
            tipo_documento=tipo_documento,
            tipo_certidao=tipo_certidao,
            tipo_aposentadoria=tipo_aposentadoria,
            evento_certidao_aposentadoria=evento_certidao_var, 
            evento_certidao_lp=evento_certidao_lp_var,
            evento_despacho_lp=evento_despacho_lp_var,
            artigo_goiasprev=artigo_goiasprev_final,
            dados_tabela_hf=dados_tabela_hf,
            dados_planilha_ch=dados_planilha_ch,
            numero_vinculo=numero_vinculo,
            cargo_servidor=cargo_servidor,
            nivel_progressao=nivel_progressao,
            cargo_id=cargo_id,
            artigo_termo_ciencia=artigo_termo_ciencia,
            cpf_raw=cpf_raw,
            servidor_id_raw=servidor_id_raw,

            cargo_editavel=request.form.get("cargo_editavel"),
            classe_editada=request.form.get("classe_editada"),
            tipo_nivel_ref=request.form.get("tipo_nivel_ref", "NÍVEL"),
            nivel_ref_editado=request.form.get("nivel_ref_editado")
        )

        if resultado['status'] == 'success':
            flash(f"Documento ({tipo_documento}) inserido com sucesso!", "success")
            registrar_log("info", f"Inseriu {tipo_documento} no processo {numero_processo}")
        else:
            flash(f"Erro ao inserir: {resultado.get('message')}", "error")

        return redirect(url_for("sistema_de_cadastro_de_processos.aposentadoria_page", **request.args))

    except Exception as e:
        logging.error(f"Erro ao criar documento: {traceback.format_exc()}")
        flash("Erro interno ao processar documento.", "error")
        return redirect(url_for("sistema_de_cadastro_de_processos.aposentadoria_page", **request.args))

@sistema_de_cadastro_de_processos_blueprint.route("/templates-declaracao", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_templates_declaracao():
    # Call API to retrieve declaration templates
    try:
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao")
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em get_templates_declaracao: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/templates-declaracao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def save_template_declaracao():
    # Call API to save a template
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/templates_declaracao",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em save_template_declaracao: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/get_dados_vinculo_interessado", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_dados_vinculo_interessado():
    # Call API
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_vinculo_detalhado",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em get_dados_vinculo_interessado: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/consultar_pad_corset", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_consultar_pad_corset():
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
        logging.error(f"Erro em portal_consultar_pad_corset: {e}\n{traceback.format_exc()}")
        logging.error(f"Erro consulta PAD: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route('get_processos_sem_atribuicao', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_processos_sem_atribuicao():
    """
    Rota AJAX: Busca processos com pendência de atribuição na API.
    """
    try:
        data = request.get_json()
        # Chama a API que criamos anteriormente
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_processos_sem_atribuicao"
        
        resp = requests_session.post(url_api, json=data)
        if not resp.ok:
            return jsonify({"status": "error", "message": f"Erro ao buscar processos no banco: {resp.status_code}"})

        dados_db = resp.json()
        if dados_db.get("status") != "success":
            return jsonify(dados_db)

        lista_processos = dados_db.get("lista", [])
        
        # 2. Ordenação Garantida no Python (Mais Antigo Primeiro)
        # Convertemos a string 'dd/mm/yyyy' de volta para data para ordenar corretamente
        def sort_key(item):
            dt_str = item.get("data_autuacao")
            if not dt_str or dt_str == "-":
                return datetime.max # Processos sem data vão para o final
            try:
                return datetime.strptime(dt_str, "%d/%m/%Y")
            except ValueError:
                return datetime.max

        # reverse=False -> Crescente (Antigo -> Novo)
        lista_processos.sort(key=sort_key, reverse=False)

        return jsonify({"status": "success", "lista": lista_processos})
            
    except Exception as e:
        logging.error(f"Erro em get_processos_sem_atribuicao: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route('get_processos_geral', methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_processos_geral():
    """
    Rota AJAX: Busca processos com pendência de atribuição na API.
    """
    try:
        data = request.get_json()
        # Chama a API que criamos anteriormente
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_processos_geral"
        
        resp = requests_session.post(url_api, json=data)
        if not resp.ok:
            return jsonify({"status": "error", "message": f"Erro ao buscar processos no banco: {resp.status_code}"})

        dados_db = resp.json()
        if dados_db.get("status") != "success":
            return jsonify(dados_db)

        lista_processos = dados_db.get("lista", [])

        return jsonify({"status": "success", "lista": lista_processos})
    
    except Exception as e:
        logging.error(f"Erro em get_processos_geral: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/atribuir_processo_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def atribuir_processo_sei():
    """
    1. Se Vínculo preenchido: Consulta API do SEI para pegar Nome e Sigla do Interessado.
    2. Se Servidor preenchido: Chama API Externa para atribuir no SEI.
    3. Chama API Local para salvar tudo no banco de dados.
    """
    try:
        data = request.get_json()
        processo = data.get("processo")
        id_usuario = data.get("id_usuario") 
        sigla = data.get("sigla")
        unidade_completa = data.get("unidade_id")
        vinculo_id = data.get("vinculo_id")
        tipo_aposentadoria = data.get("tipo_aposentadoria") 

        if not processo:
            return jsonify({"status": "error", "message": "Dados incompletos."}), 400
        
        if not unidade_completa:
            return jsonify({"status": "error", "message": "Unidade não informada."}), 400

        if not id_usuario and not vinculo_id:
            return jsonify({"status": "error", "message": "Nenhuma ação selecionada (Atribuição ou Vínculo)."}), 400

        # Extrai ID da Unidade para o SEI (ex: "15916")
        id_unidade_sei = unidade_completa.split("-")[-1].strip() if "-" in unidade_completa else unidade_completa 
        
        nome_interessado_sei_api = None
        sigla_interessado_sei_api = None

        # =====================================================================
        # AÇÃO 1: SE VÍNCULO PREENCHIDO -> BUSCAR DADOS DO INTERESSADO NO SEI
        # =====================================================================
        if vinculo_id:
            payload_consultar = {
                "IdUnidade": id_unidade_sei,
                "ProtocoloProcedimento": processo,
                "SinRetornarAssuntos": "",
                "SinRetornarInteressados": "S", # <--- Traz a lista de interessados
                "SinRetornarObservacoes": "",
                "SinRetornarAndamentoGeracao": "",
                "SinRetornarAndamentoConclusao": "",
                "SinRetornarUltimoAndamento": "",
                "SinRetornarUnidadesProcedimentoAberto": "",
                "SinRetornarProcedimentosRelacionados": "",
                "SinRetornarProcedimentosAnexados": ""
            }
            
            resp_consultar = requests_session.post(
                "https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento",
                json=payload_consultar,
                timeout=10
            )
            
            if resp_consultar.ok:
                dados_api = resp_consultar.json().get("data", {})
                interessados = dados_api.get("Interessados", [])
                
                # Pega o primeiro interessado da lista retornada pelo SEI
                if interessados and len(interessados) > 0:
                    primeiro_interessado = interessados[0]
                    nome_interessado_sei_api = primeiro_interessado.get("Nome")
                    sigla_interessado_sei_api = primeiro_interessado.get("Sigla")

        # =====================================================================
        # AÇÃO 2: SE SERVIDOR PREENCHIDO -> ATRIBUIR PROCESSO NO SEI
        # =====================================================================
        if id_usuario:
            # Sem o 0 inicial da unidade ("06631" -> "6631"), como no GEVAN e na Licença-Prêmio
            payload_atribuir = {
                "IdUnidade": id_unidade_sei.lstrip("0"),
                "ProtocoloProcedimento": processo,
                "IdUsuario": id_usuario,
            }
            
            resp_atribuir = requests_session.post(
                "https://sgdp.educacao.go.gov.br/api/sei_api/atribuir_processo",
                json=payload_atribuir,
                timeout=10
            )

            if not resp_atribuir.ok:
                return jsonify({"status": "error", "message": f"Erro na API SEI (Atribuição): {resp_atribuir.text}"}), resp_atribuir.status_code

        # =====================================================================
        # AÇÃO 3: SALVAR TUDO NO BANCO DE DADOS LOCAL
        # =====================================================================
        url_local = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_atribuido"
        
        payload_local = {
            "processo": processo,
            "unidade": unidade_completa,
            "atribuicao": sigla if id_usuario else None,
            "vinculo_id": vinculo_id,
            "tipo_aposentadoria": tipo_aposentadoria,
            "nome_interessado_sei": nome_interessado_sei_api,   # Veio da API
            "sigla_interessado_sei": sigla_interessado_sei_api  # Veio da API
        }
        
        dados = requests_session.post(url_local, json=payload_local, timeout=5)

        # Se não gravou no banco, a tela precisa saber (a atribuição no SEI, se houve, já foi feita)
        if not dados.ok:
            logging.error(f"Erro ao gravar a atribuição do processo {processo}: {dados.status_code} - {dados.text}")
            return jsonify({"status": "error", "message": "Não foi possível gravar no sistema. Tente salvar de novo."}), 500

        return jsonify({"status": "success", "message": "Ação realizada com sucesso!"})

    except Exception as e:
        logging.error(f"Erro em atribuir_processo_sei: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("/listar_usuarios_unidade", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def listar_usuarios_unidade():
    """
    Consulta a API do SEI para listar usuários.
    SE for a unidade 06631, retorna lista fixa.
    SE for outra, consulta a API externa.
    """
    try:
        data = request.get_json()
        unidade_completa = data.get("unidade") # Ex: SEDUC/SUAP-06631
        
        if not unidade_completa:
            return jsonify({"status": "error", "message": "Unidade não informada"}), 400

        # Extrai ID da Unidade
        id_unidade_sei = ""
        if "-" in unidade_completa:
            id_unidade_sei = unidade_completa.split("-")[-1].strip()
        else:
            id_unidade_sei = unidade_completa

        # --- LÓGICA HÍBRIDA ---

        # CASO 1: Unidade 06631 (Lista Fixa)
        if id_unidade_sei == "06631":
            try:
                response = requests_session.post(
                        f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/lista_atribuido_suap"
                    )
                
                # Verifica se deu certo
                if response.status_code == 200:
                    # Extrai o JSON da resposta
                    resposta_api = response.json()
                    # Pega a lista que veio da API (que já estará ordenada)
                    lista_usuarios = resposta_api.get("lista", [])
                    
                    return jsonify({"status": "success", "usuarios": lista_usuarios})
                else:
                    return jsonify({"status": "error", "message": "Erro ao consultar API interna"}), 500

            except Exception as e:
                logging.error(f"Erro em listar_usuarios_unidade: {e}\n{traceback.format_exc()}")
                return jsonify({"status": "error", "message": str(e)}), 500

        # CASO 2: Outras Unidades (Consulta API)
        else:
            payload = {
                "IdUnidade": id_unidade_sei,
                "IdUsuario": "" # Traz todos
            }

            # Chama a API do SEI
            resp = requests_session.post(
                "https://sgdp.educacao.go.gov.br/api/sei_api/listar_usuarios",
                json=payload,
                timeout=5
            )

            if resp.ok:
                dados = resp.json()
                return jsonify({"status": "success", "usuarios": dados.get("data", [])})
            else:
                return jsonify({"status": "error", "message": "Erro ao consultar usuários no SEI"}), 500

    except Exception as e:
        logging.error(f"Erro em listar_usuarios_unidade: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Histórico funcional:
@sistema_de_cadastro_de_processos_blueprint.route("/get_dados_historico_funcional", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_dados_historico_funcional():
    """
    Rota AJAX para o Modal: 
    1. Chama API para pegar o número do vínculo.
    2. Chama serviço local para calcular horas.
    """
    try:
        data = request.get_json()
        
        if not data or not data.get("vinculo_id"):
            return jsonify({"status": "error", "message": "Vínculo não informado"}), 400

        # 1. CHAMA A API PARA PEGAR O NÚMERO DO VÍNCULO
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_vinculo_historico_funcional"
        
        logging.info(f"Chamando API: {url_api} com dados: {data}")
        
        try:
            api_response = requests_session.post(url_api, json=data)
        except requests.exceptions.Timeout:
            logging.error("Timeout ao chamar API de vínculo")
            return jsonify({"status": "error", "message": "Timeout ao consultar vínculo"}), 504
        except requests.exceptions.ConnectionError as conn_err:
            logging.error(f"Erro de conexão com API: {conn_err}")
            return jsonify({"status": "error", "message": "Erro de conexão com API"}), 503
        
        if not api_response.ok:
            error_text = api_response.text[:200] if api_response.text else "Sem resposta"
            logging.error(f"API retornou erro {api_response.status_code}: {error_text}")
            return jsonify({
                "status": "error", 
                "message": f"Erro ao buscar vínculo (HTTP {api_response.status_code})",
                "detail": error_text
            }), api_response.status_code
        
        try:
            api_data = api_response.json()
        except ValueError as json_err:
            logging.error(f"Erro ao parsear resposta da API: {json_err}")
            return jsonify({
                "status": "error",
                "message": "Resposta inválida da API"
            }), 502
        
        if api_data.get("status") != "success":
            msg = api_data.get("message", "Erro desconhecido")
            logging.error(f"API retornou status de erro: {msg}")
            return jsonify({"status": "error", "message": msg}), 400
        
        # Pega o número real (ex: 1)
        numero_vinculo = api_data.get("numero_vinculo")
        if not numero_vinculo:
            logging.error("API não retornou numero_vinculo")
            return jsonify({"status": "error", "message": "Vínculo não encontrado na resposta"}), 400

        # 2. CHAMA O SERVIÇO DE CÁLCULO (Local) PASSANDO O NÚMERO
        logging.info(f"Calculando carga horária para vínculo: {numero_vinculo}")
        cargas_horarias, anos, _, erro = calcular_carga_horaria_service(numero_vinculo)

        if erro:
            logging.error(f"Erro no cálculo de carga horária: {erro}")
            return jsonify({"status": "error", "message": erro}), 400

        logging.info(f"Cálculo realizado com sucesso. Anos: {anos}")
        return jsonify({
            "status": "success",
            "anos": anos,
            "cargas_horarias": cargas_horarias
        }), 200

    except Exception as e:
        error_msg = str(e)
        logging.error(f"Erro ao calcular histórico (Modal): {error_msg}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro interno: {error_msg}"}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/get_dados_vencimento_ch", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_dados_vencimento_ch():
    # 1. CORREÇÃO: Ler JSON vindo do JavaScript (fetch)
    data_input = request.get_json()
    
    # 2. CORREÇÃO: Usar a chave correta enviada pelo JS ('vinculo_id')
    vinculo_id = data_input.get("vinculo_id")
    artigo = data_input.get("artigo")

    if not vinculo_id:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400

    try:
        # Chama a API interna
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_financeiros_planilha_ch",
            json={"vinculo_id": vinculo_id, "artigo": artigo}  
        )
        
        # Pega a resposta da API
        data_resp = response.json()

        # Retorna o JSON completo para o Frontend (JavaScript) usar
        return jsonify(data_resp), response.status_code

    except Exception as e:
        logging.error(f"Erro em get_dados_vencimento_ch: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/atualizar_ch", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def atualizar_ch():
    """
    Rota AJAX para atualizar os dados de carga horária na API.
    Recebe: { "vinculo_id": "...", "anos": [...], "cargas_horarias": {...} }
    """
    try:
        # 1. Captura dados
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Nenhum dado enviado"}), 400
        
        # 2. Define URL da API
        api_base = os.getenv('API_BASE_URL')
        if not api_base:
            return jsonify({"status": "error", "message": "API_BASE_URL não configurada"}), 500
            
        api_url = f"{api_base}/api/sistema_de_cadastro_de_processos/atualizar_carga_horaria"
        
        # 3. Envia para API Interna
        # timeout=30 é bom para garantir que não trave o worker
        response = requests_session.post(api_url, json=data, timeout=30)
        
        # 4. Tratamento de Resposta Vazia
        if not response.content:
            return jsonify({
                "status": "error", 
                "message": f"API retornou vazio (HTTP {response.status_code})"
            }), response.status_code
        
        # 5. Parse do JSON
        try:
            data_resp = response.json()
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "Resposta inválida da API (não é JSON)",
                "detail": response.text[:200]
            }), 502
        
        # 6. Verifica sucesso HTTP
        if not response.ok:
            msg = data_resp.get("message", "Erro desconhecido na API")
            return jsonify({"status": "error", "message": msg}), response.status_code
        
        return jsonify(data_resp), 200

    except requests.exceptions.RequestException as e:
        logging.error(f"Erro de conexão em atualizar_ch: {e}")
        return jsonify({"status": "error", "message": "Falha na comunicação com a API interna"}), 503
    except Exception as e:
        logging.error(f"Erro em atualizar_ch: {e}\n{traceback.format_exc()}")
        logging.error(f"Erro inesperado em atualizar_ch: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("get_dados_mainframe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_get_dados_mainframe():
    try:
        data = request.get_json()
        
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_mainframe",
            json=data
        )
        
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em portal_get_dados_mainframe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# =================================================================================================================================================================
# Alterar Data Envio (ProcessosSEI)
# =================================================================================================================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/atualizar_data_envio", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
# @jwt_required() # Uncomment if your route requires authentication
def atualizar_data_envio():
    data = request.get_json()
    
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_data_envio",
            json=data
        )
        
        # Retorna a resposta da API de volta para o JavaScript do frontend
        return jsonify(response.json()), response.status_code
        
    except Exception as e:
        logging.error(f"Erro em atualizar_data_envio: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro de comunicação com a API: {str(e)}"}), 500

# ======================================================================
# Página GEMOS
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/gemos_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gemos_page():
    
    api_base_url = os.getenv('API_BASE_URL')

    usuario_logado = session["servidor"]["id"]

    # 1. LÓGICA DE REFERÊNCIA PADRÃO
    hoje = datetime.now()
    mes_padrao = hoje.month
    ano_padrao = hoje.year

    # Regra de virada de folha (ajuste o dia conforme sua regra de negócio, ex: 10 ou 19)
    if hoje.day > 10:
        if mes_padrao == 12:
            mes_padrao = 1
            ano_padrao += 1
        else:
            mes_padrao += 1
    
    # Busca os valores da página (filtros da URL)
    mes = request.args.get("mes", default=mes_padrao, type=int)
    ano = request.args.get("ano", default=ano_padrao, type=int)
    query = request.args.get("query", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    usuario = request.args.get("usuario", default=0, type=int)
    status = request.args.get("status", default="todos", type=str) 

    # Monta o payload para enviar para a API
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status,
        "page": page,
        "page_size": 10,
        "usuario_logado": usuario_logado
    }

    # Variáveis padrão para o template (caso a API falhe, a página carrega vazia mas não quebra)
    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        # Chama a API usando requests_session
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gemos",
            json=payload
        )
        
        if response.ok:
            response_data = response.json()
            if response_data.get('status') == 'success':
                lista_processos = response_data.get('data', [])
                templates_dict = response_data.get('templates', {})
                paginas_total = response_data.get('paginas_total', 1)
                total_processos = response_data.get('total_processos', 0)
                usuarios_lista = response_data.get('usuarios', [])

                processos_novos = response_data.get('processos_novos_alert', [])
                tem_processo_novo = len(processos_novos) > 0
            else:
                flash(response_data.get('message', 'Erro ao buscar processos.'), 'error')
                processos_novos = []
                tem_processo_novo = False
        else:
            flash("Erro ao comunicar com a API.", "error")
            processos_novos = []
            tem_processo_novo = False

    except Exception as e:
        logging.error(f"Erro em gemos_page: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    # Retornamos todos os dados para a página HTML
    return render_template(
        "sistema_de_cadastro_de_processos/gemos/gemos.html",
        title="Módulo GEMOS",
        processos=lista_processos,
        mes_padrao=mes_padrao,
        mes=mes,
        ano_padrao=ano_padrao,
        ano=ano,
        now=hoje,
        page=page,
        pages=paginas_total,
        total_consulta=total_processos,
        usuarios=usuarios_lista,
        usuario=usuario,
        status=status,
        query=query,
        templates=templates_dict,

        processos_novos=processos_novos, 
        tem_processo_novo=tem_processo_novo,
        hide_btn_voltar = True
    )

@sistema_de_cadastro_de_processos_blueprint.route("/inserir_ocorrencia_modulacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def inserir_ocorrencia_modulacoes():
    """
    Rota para inserir a ocorrência diretamente no site/sistema.
    """
    try:
        processo = request.json.get("processo")
        cpf = request.json.get("cpf")
        vinculo = request.json.get("vinculo")
        tipo_aposentadoria = request.json.get("tipo_aposentadoria")
        data_publicacao = request.json.get("data_publicacao")
        portaria = request.json.get("portaria")

        # 1. Executa a automação e captura a string de resultado
        resultado_automacao = ocorrencia_modulacoes(processo, cpf, vinculo, tipo_aposentadoria, data_publicacao, portaria)
    
        # 2. Verifica se a automação retornou sucesso ou já cadastrado
        if resultado_automacao in ["sucesso", "ja_cadastrado"]:
            
            # Define qual status vai pro banco de dados
            status_db = "ocorrencia_enviada" if resultado_automacao == "sucesso" else "ja_cadastrado"
            
            api_base_url = os.getenv("API_BASE_URL")
            payload = {
                "processo": processo,
                "status": status_db # <--- ENVIANDO O STATUS PARA A API
            }
            
            response = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_ocorrencia_mdl",
                json=payload
            )
            
            if response.status_code == 200:
                # Mensagem dinâmica baseada no que aconteceu
                msg = "Ocorrência inserida no MDL com sucesso!" if resultado_automacao == "sucesso" else "Aviso: Esta ocorrência já estava cadastrada no MDL."
                return jsonify({"status": "success", "message": msg}), 200
            else:
                return jsonify({"status": "warning", "message": "Ocorrência processada no MDL, mas houve falha ao atualizar o sistema."}), 200
                
        else:
            # 4. Se retornou "erro" ou False
            return jsonify({"status": "error", "message": "A automação não conseguiu inserir a ocorrência no MDL."}), 400

    except Exception as e:
        logging.error(f"Erro em inserir_ocorrencia_modulacoes: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro durante a execução: {str(e)}"}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/inserir_ocorrencias_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def inserir_ocorrencias_lote():
    """
    Rota para inserir múltiplas ocorrências em lote no MDL, buscando todos os registros filtrados via API.
    """
    try:
        # 1. Pega os filtros enviados pelo JavaScript
        mes = request.json.get("mes")
        ano = request.json.get("ano")
        usuario = request.json.get("usuario")
        query = request.json.get("query")
        status = request.json.get("status", "todos")
        
        # 2. Monta o payload para buscar TODOS os processos filtrados (ignorando paginação)
        payload_busca = {
            'mes': int(mes) if mes else None,
            'ano': int(ano) if ano else None,
            'query': query,
            'status': status,
            'page': 1,
            'page_size': 10000 # Um número bem alto para pegar todos de uma vez
        }
        
        api_base_url = os.getenv("API_BASE_URL")
        
        # 3. Chama a API para buscar os processos filtrados
        response_busca = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gemos",
            json=payload_busca
        )
        
        if not response_busca.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API para buscar os processos."}), 500
            
        dados_json = response_busca.json()
        
        if dados_json.get('status') != 'success':
            return jsonify({"status": "error", "message": dados_json.get('message', 'Erro ao buscar processos na API.')}), 400
            
        lista_processos = dados_json.get('data', [])
        
        if not lista_processos:
            return jsonify({"status": "error", "message": "Nenhum processo pendente encontrado com os filtros atuais."}), 400

        # 4. Formata a lista exatamente como o Selenium espera
        ocorrencias = []
        for p in lista_processos:
            # SAFETY LOCK: Only add to the bot's list if it is NOT already sent
            if p.get("status") != "ocorrencia_enviada":
                ocorrencias.append({
                    "processo": p.get("processo"),
                    "cpf": p.get("servidor_cpf"),
                    "vinculo": p.get("vinculo"),
                    "tipo_aposentadoria": p.get("classificacao") if p.get("classificacao") and p.get("classificacao") != 'A inserir' else '',
                    "data_publicacao": p.get("data_publicacao"),
                    "portaria": p.get("portaria")
                })

        # If the list is empty after filtering out the sent ones, stop the execution
        if not ocorrencias:
            return jsonify({"status": "warning", "message": "Todos os processos deste filtro já foram enviados!"}), 400

        # 5. Executa o Selenium em lote (A função do robô)
        resultados = ocorrencia_modulacoes_lote(ocorrencias)

        # =====================================================================
        # 6. Prepara os dados para a API (Verdadeiro Lote)
        # =====================================================================
        payload_api = {"atualizacoes": []}
        qtd_sucesso = 0
        qtd_ja_cadastrado = 0

        for res in resultados:
            processo = res.get("processo")
            
            if res.get("sucesso") == True:
                payload_api["atualizacoes"].append({"processo": processo, "status": "ocorrencia_enviada"})
                qtd_sucesso += 1
            elif res.get("ja_cadastrado") == True:
                payload_api["atualizacoes"].append({"processo": processo, "status": "ja_cadastrado"})
                qtd_ja_cadastrado += 1

        total_atualizados = qtd_sucesso + qtd_ja_cadastrado

        # Se teve pelo menos 1 atualização, envia TUDO de uma vez para a API
        if total_atualizados > 0:
            resp_registro = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_ocorrencia_mdl_lote",
                json=payload_api
            )
            # O robô já lançou no MDL: se o sistema não gravou, avisa em vez de dizer que deu tudo certo
            if not resp_registro.ok:
                logging.error(f"Erro ao gravar o lote do MDL: {resp_registro.status_code} - {resp_registro.text}")
                return jsonify({"status": "warning", "message": f"{total_atualizados} ocorrência(s) processada(s) no MDL, mas houve falha ao atualizar o sistema."}), 200

        # 7. Retorna o feedback final detalhado
        if total_atualizados == len(ocorrencias):
            return jsonify({
                "status": "success", 
                "message": f"Lote concluído! {qtd_sucesso} inseridas, {qtd_ja_cadastrado} já estavam cadastradas."
            }), 200
        elif total_atualizados > 0:
            return jsonify({
                "status": "warning", 
                "message": f"Lote parcial: {total_atualizados} de {len(ocorrencias)} processadas. Verifique os erros."
            }), 200
        else:
            return jsonify({
                "status": "error", 
                "message": "Nenhuma ocorrência pôde ser processada no lote."
            }), 400

    except Exception as e:
        logging.error(f"Erro em inserir_ocorrencias_lote: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro durante a execução do lote: {str(e)}"}), 500
    
# ======================================================================
# Página SUSPE
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/suspe_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def suspe_page():
    
    api_base_url = os.getenv('API_BASE_URL')

    usuario_logado = session["servidor"]["id"]
    
    # 1. LÓGICA DE REFERÊNCIA PADRÃO
    hoje = datetime.now()
    mes_padrao = hoje.month
    ano_padrao = hoje.year

    # Regra de virada de folha (ajuste o dia conforme sua regra de negócio, ex: 10 ou 19)
    if hoje.day > 10:
        if mes_padrao == 12:
            mes_padrao = 1
            ano_padrao += 1
        else:
            mes_padrao += 1
    
    # Busca os valores da página (filtros da URL)
    mes = request.args.get("mes", default=mes_padrao, type=int)
    ano = request.args.get("ano", default=ano_padrao, type=int)
    query = request.args.get("query", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    usuario = request.args.get("usuario", default=0, type=int)
    status = request.args.get("status", default="todos", type=str) 

    # Monta o payload para enviar para a API
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status,
        "page": page,
        "page_size": 10,
        "usuario_logado": usuario_logado
    }

    # Variáveis padrão para o template (caso a API falhe, a página carrega vazia mas não quebra)
    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        # Chama a API usando requests_session
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_suspe",
            json=payload
        )
        
        if response.ok:
            response_data = response.json()
            if response_data.get('status') == 'success':
                lista_processos = response_data.get('data', [])
                templates_dict = response_data.get('templates', {})
                paginas_total = response_data.get('paginas_total', 1)
                total_processos = response_data.get('total_processos', 0)
                usuarios_lista = response_data.get('usuarios', [])

                processos_novos = response_data.get('processos_novos_alert', response_data.get('processos_novos', []))
                if processos_novos is None:
                    processos_novos = []
                tem_processo_novo = len(processos_novos) > 0

            else:
                flash(response_data.get('message', 'Erro ao buscar processos.'), 'error')
                processos_novos = []
                tem_processo_novo = False
        else:
            flash("Erro ao comunicar com a API.", "error")
            processos_novos = []
            tem_processo_novo = False
            
    except Exception as e:
        logging.error(f"Erro em suspe_page: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    # Retornamos todos os dados para a página HTML
    return render_template(
        "sistema_de_cadastro_de_processos/suspe/suspe.html",
        title="Módulo SUSPE",
        processos=lista_processos,
        mes_padrao=mes_padrao,
        mes=mes,
        ano_padrao=ano_padrao,
        ano=ano,
        now=hoje,
        page=page,
        pages=paginas_total,
        total_consulta=total_processos,
        usuarios=usuarios_lista,
        usuario=usuario,
        status=status,
        query=query,
        templates=templates_dict,

        processos_novos=processos_novos, 
        tem_processo_novo=tem_processo_novo,
        hide_btn_voltar = True
    )

@sistema_de_cadastro_de_processos_blueprint.route("/inativar_servidor_suspe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def inativar_servidor_suspe():
    """
    Rota para inativar o servidor diretamente no site/sistema (SUSPE).
    """
    try:
        processo = request.json.get("processo")
        cpf = request.json.get("cpf")
        data_publicacao = request.json.get("data_publicacao")

        # 1. Execute your Selenium bot for SUSPE here
        # Replace 'inativar_servidor_bot' with your actual bot function
        resultado_automacao = inativar_servidor_bot(cpf, data_publicacao)
    
        # 2. Check if automation returned success or already registered
        if resultado_automacao in ["sucesso", "ja_cadastrado"]:
            
            # Define which status goes to the database
            status_db = "cadastrado" if resultado_automacao == "sucesso" else "ja_cadastrado"
            
            api_base_url = os.getenv("API_BASE_URL")
            payload = {
                "processo": processo,
                "status": status_db 
            }
            
            # Send to your API to update the database
            response = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_inativacao_suspe", # Adjust this endpoint to your actual API route
                json=payload
            )
            
            if response.status_code == 200:
                msg = "Servidor inativado com sucesso!" if resultado_automacao == "sucesso" else "Aviso: Este servidor já estava inativado."
                return jsonify({"status": "success", "message": msg}), 200
            else:
                return jsonify({"status": "warning", "message": "Servidor inativado, mas houve falha ao atualizar o sistema."}), 200
                
        else:
            return jsonify({"status": "error", "message": "A automação não conseguiu inativar o servidor."}), 400

    except Exception as e:
        logging.error(f"Erro em inativar_servidor_suspe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro durante a execução: {str(e)}"}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/inativar_servidores_lote_suspe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def inativar_servidores_lote_suspe():
    """
    Rota para inativar múltiplos servidores em lote no SUSPE.
    """
    try:
        # 1. Get filters sent by JavaScript
        mes = request.json.get("mes")
        ano = request.json.get("ano")
        usuario = request.json.get("usuario")
        query = request.json.get("query")
        status = request.json.get("status", "todos")
        
        # 2. Build payload to fetch ALL filtered processes
        payload_busca = {
            'mes': int(mes) if mes else None,
            'ano': int(ano) if ano else None,
            'usuario': int(usuario) if usuario else 0,
            'query': query,
            'status': status,
            'page': 1,
            'page_size': 10000 
        }
        
        api_base_url = os.getenv("API_BASE_URL")
        
        # 3. Call API to fetch filtered processes (Make sure to use your SUSPE listing endpoint)
        response_busca = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_suspe", # Adjust endpoint
            json=payload_busca
        )
        
        if not response_busca.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API para buscar os processos."}), 500
            
        dados_json = response_busca.json()
        
        if dados_json.get('status') != 'success':
            return jsonify({"status": "error", "message": dados_json.get('message', 'Erro ao buscar processos na API.')}), 400
            
        lista_processos = dados_json.get('data', [])
        
        if not lista_processos:
            return jsonify({"status": "error", "message": "Nenhum processo pendente encontrado com os filtros atuais."}), 400

        # 4. Format list for Selenium
        ocorrencias = []
        for p in lista_processos:
            # SAFETY LOCK: Só inativa em lote se o status for 'data_termino_preenchida'
            if p.get("status") == "data_termino_preenchida":
                ocorrencias.append({
                    "processo": p.get("processo"),
                    "cpf": p.get("servidor_cpf"),
                    "data_publicacao": p.get("data_publicacao")
                })

        if not ocorrencias:
            return jsonify({"status": "warning", "message": "Nenhum servidor pronto para inativar! Preencha as datas primeiro."}), 400

        # 5. Execute Selenium batch bot
        # Replace 'inativar_servidores_lote_bot' with your actual bot function
        resultados = inativar_servidores_lote_bot(ocorrencias)

        # 6. Prepare data for API
        payload_api = {"atualizacoes": []}
        qtd_sucesso = 0
        qtd_ja_cadastrado = 0

        for res in resultados:
            processo = res.get("processo")
            
            if res.get("sucesso") == True:
                payload_api["atualizacoes"].append({"processo": processo, "status": "cadastrado"})
                qtd_sucesso += 1
            elif res.get("ja_cadastrado") == True:
                payload_api["atualizacoes"].append({"processo": processo, "status": "ja_cadastrado"})
                qtd_ja_cadastrado += 1

        total_atualizados = qtd_sucesso + qtd_ja_cadastrado

        # If at least 1 update, send to API
        if total_atualizados > 0:
            resp_registro = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_inativacao_suspe_lote",
                json=payload_api
            )
            # O robô já inativou no SFR: se o sistema não gravou, avisa em vez de dizer que deu tudo certo
            if not resp_registro.ok:
                logging.error(f"Erro ao gravar o lote de inativação do SUSPE: {resp_registro.status_code} - {resp_registro.text}")
                return jsonify({"status": "warning", "message": f"{total_atualizados} servidor(es) processado(s) no SFR, mas houve falha ao atualizar o sistema."}), 200

        # 7. Return detailed feedback
        if total_atualizados == len(ocorrencias):
            return jsonify({
                "status": "success", 
                "message": f"Lote concluído! {qtd_sucesso} inativados, {qtd_ja_cadastrado} já estavam inativados."
            }), 200
        elif total_atualizados > 0:
            return jsonify({
                "status": "warning", 
                "message": f"Lote parcial: {total_atualizados} de {len(ocorrencias)} processados. Verifique os erros."
            }), 200
        else:
            return jsonify({
                "status": "error", 
                "message": "Nenhum servidor pôde ser inativado no lote."
            }), 400

    except Exception as e:
        logging.error(f"Erro em inativar_servidores_lote_suspe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro durante a execução do lote: {str(e)}"}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/set_data_termino_suspe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def set_data_termino_suspe():
    try:
        processo = request.json.get("processo")
        cpf = request.json.get("cpf")
        data_publicacao = request.json.get("data_publicacao")

        # Chama o bot passando a acao="data_termino"
        resultado_automacao = inativar_servidor_bot(cpf, data_publicacao, acao="data_termino")
    
        if resultado_automacao == "sucesso" or resultado_automacao == "ja_cadastrado":
            api_base_url = os.getenv("API_BASE_URL")
            payload = {"processo": processo, "status": "data_termino_preenchida"}
            
            response = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_inativacao_suspe", 
                json=payload
            )
            if not response.ok:
                return jsonify({"status": "warning", "message": "Data de término preenchida no SFR, mas houve falha ao atualizar o sistema."}), 200
            return jsonify({"status": "success", "message": "Data de término preenchida com sucesso!"}), 200
        else:
            return jsonify({"status": "error", "message": "A automação não conseguiu preencher a data."}), 400

    except Exception as e:
        logging.error(f"Erro em set_data_termino_suspe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro durante a execução: {str(e)}"}), 500

@sistema_de_cadastro_de_processos_blueprint.route("/set_data_termino_lote_suspe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def set_data_termino_lote_suspe():
    try:
        mes = request.json.get("mes")
        ano = request.json.get("ano")
        usuario = request.json.get("usuario")
        query = request.json.get("query")
        status = request.json.get("status", "todos")
        
        payload_busca = {
            'mes': int(mes) if mes else None,
            'ano': int(ano) if ano else None,
            'usuario': int(usuario) if usuario else 0,
            'query': query,
            'status': status,
            'page': 1,
            'page_size': 10000 
        }
        
        api_base_url = os.getenv("API_BASE_URL")
        response_busca = requests_session.post(f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_suspe", json=payload_busca)
        
        if not response_busca.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar processos."}), 500
            
        lista_processos = response_busca.json().get('data', [])
        
        ocorrencias = []
        for p in lista_processos:
            # Só adiciona se não estiver inativado nem com a data preenchida
            if p.get("status") not in ["cadastrado", "ja_cadastrado", "data_termino_preenchida"]:
                ocorrencias.append({
                    "processo": p.get("processo"),
                    "cpf": p.get("servidor_cpf"),
                    "data_publicacao": p.get("data_publicacao")
                })

        if not ocorrencias:
            return jsonify({"status": "warning", "message": "Todos os servidores deste filtro já possuem data ou estão inativados!"}), 400

        # Chama o bot de lote passando a acao="data_termino"
        resultados = inativar_servidores_lote_bot(ocorrencias, acao="data_termino")

        payload_api = {"atualizacoes": []}
        qtd_sucesso = 0
        qtd_ja_cadastrado = 0

        for res in resultados:
            if res.get("sucesso") == True or res.get("ja_cadastrado") == True:
                payload_api["atualizacoes"].append({"processo": res.get("processo"), "status": "data_termino_preenchida"})

            if res.get("sucesso") == True:
                qtd_sucesso += 1
            elif res.get("ja_cadastrado") == True:
                qtd_ja_cadastrado += 1

        if qtd_sucesso + qtd_ja_cadastrado > 0:
            resp_registro = requests_session.post(f"{api_base_url}/api/sistema_de_cadastro_de_processos/registrar_inativacao_suspe_lote", json=payload_api)
            # O robô já preencheu as datas no SFR: se o sistema não gravou, avisa em vez de dizer que deu tudo certo
            if not resp_registro.ok:
                logging.error(f"Erro ao gravar o lote de data de término do SUSPE: {resp_registro.status_code} - {resp_registro.text}")
                return jsonify({"status": "warning", "message": f"{qtd_sucesso + qtd_ja_cadastrado} data(s) preenchida(s) no SFR, mas houve falha ao atualizar o sistema."}), 200

        total_processados = qtd_sucesso + qtd_ja_cadastrado
        if total_processados == len(ocorrencias):
            return jsonify({"status": "success", "message": f"Lote concluído! {total_processados} datas preenchidas ({qtd_sucesso} sucesso, {qtd_ja_cadastrado} já cadastradas)."}), 200
        else:
            return jsonify({"status": "warning", "message": f"Lote parcial: {total_processados} de {len(ocorrencias)} processados. ({qtd_sucesso} sucesso, {qtd_ja_cadastrado} já cadastradas)."}), 200

    except Exception as e:
        logging.error(f"Erro em set_data_termino_lote_suspe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro no lote: {str(e)}"}), 500
    
# ======================================================================
# Página GEFOP
# ======================================================================
# ======================================================================
# Menu Principal GEFOP (Página Intermediária)
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/gefop_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_page():
    return render_template(
        "sistema_de_cadastro_de_processos/gefop/menu_gefop/menu_gefop.html",
        title="Menu GEFOP",
        hide_btn_voltar=True
    )

# ======================================================================
# Página GEFOP (Lista de Processos - Movida para cá)
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/gefop_processos", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_processos():
    api_base_url = os.getenv('API_BASE_URL')
    usuario_logado = session["servidor"]["id"]
    
    hoje = datetime.now()
    mes_padrao = hoje.month
    ano_padrao = hoje.year

    if hoje.day > 10:
        if mes_padrao == 12:
            mes_padrao = 1
            ano_padrao += 1
        else:
            mes_padrao += 1
    
    mes = request.args.get("mes", default=mes_padrao, type=int)
    ano = request.args.get("ano", default=ano_padrao, type=int)
    query = request.args.get("query", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    usuario = request.args.get("usuario", default=0, type=int)
    status = request.args.getlist("status")
    if not status:
        status = ["todos"]

    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status,
        "page": page,
        "page_size": 10,
        "usuario_logado": usuario_logado
    }

    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gefop",
            json=payload
        )
        
        if response.ok:
            response_data = response.json()
            if response_data.get('status') == 'success':
                lista_processos = response_data.get('data', [])
                templates_dict = response_data.get('templates', {})
                paginas_total = response_data.get('paginas_total', 1)
                total_processos = response_data.get('total_processos', 0)
                usuarios_lista = response_data.get('usuarios', [])
                processos_novos = response_data.get('processos_novos_alert', [])
                tem_processo_novo = len(processos_novos) > 0
            else:
                flash(response_data.get('message', 'Erro ao buscar processos.'), 'error')
                processos_novos = []
                tem_processo_novo = False
        else:
            flash("Erro ao comunicar com a API.", "error")
            processos_novos = []
            tem_processo_novo = False
            
    except Exception as e:
        logging.error(f"Erro em gefop_processos: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/gefop.html",
        title="Módulo GEFOP - Processos",
        processos=lista_processos,
        mes_padrao=mes_padrao,
        mes=mes,
        ano_padrao=ano_padrao,
        ano=ano,
        now=hoje,
        page=page,
        pages=paginas_total,
        total_consulta=total_processos,
        usuarios=usuarios_lista,
        usuario=usuario,
        status=status,
        query=query,
        templates=templates_dict,
        processos_novos=processos_novos, 
        tem_processo_novo=tem_processo_novo,
        hide_btn_voltar=True
    )


# ==============================================================================
# GEFOP: Contracheques
# ==============================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/contracheque", methods=["POST", "GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def contracheque():
    if request.method == "POST":
        request_data = request.get_json()

        response = bot_contracheques_service(request_data=request_data)

    elif request.method == "GET":
        request_data = request.args
        id_registro = request_data.get("id_registro")
        mes_referencia = request_data.get("mes_referencia")
        dt_inicio_vinculo = request_data.get("dt_inicio_vinculo")
        cpf_servidor = request_data.get("cpf_servidor")

        if not id_registro or not mes_referencia or not dt_inicio_vinculo or not cpf_servidor:
            return {"status": "error", "message": "Dados para a consulta não enviados ou inválidos. Consulta não realizada."}, 400

        response = visualizar_pdf_contra_cheques_service(id_registro=id_registro, mes_referencia=mes_referencia, dt_inicio_vinculo=dt_inicio_vinculo, cpf_servidor=cpf_servidor)

    if response.get("status") != "success":
        return response, 500
    return response, 200


# ==============================================================================
# GEFOP: Finalizar Status da Tarefa
# ==============================================================================

@sistema_de_cadastro_de_processos_blueprint.route("/finalizar_status_tarefa_gefop", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def finalizar_status_tarefa_gefop():
    data = request.get_json()
    
    # Dados básicos
    mes = data.get("mes")
    ano = data.get("ano")
    superintendente_id = data.get("superintendente_id")
    tipo_status = data.get("tipo_status", "calculado")

    # Dados para automação
    processo = data.get("processo")
    cpf = data.get("cpf")
    vinculo = data.get("vinculo")
    tipo_aposentadoria = data.get("tipo_aposentadoria")
    portaria = data.get("portaria")
    data_publicacao = data.get("data_publicacao")

    api_base_url = os.getenv("API_BASE_URL")

    # Por padrão, permitimos a atualização do banco (para 'calculado' e 'lancado_rhnet')
    deve_atualizar_banco = True
    resultado_automacao = None

    try:
        # REGRA: Se for o botão de envio final, precisamos rodar o robô primeiro
        if tipo_status == 'enviado_goiasprev':
            resultado_automacao = finalizar_vinculo_rhnet(
                processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano
            )
            
            msg = resultado_automacao.get("message", "")
            
            # Bloqueamos a atualização do banco inicialmente para validar o robô
            deve_atualizar_banco = False

            # Condições onde o banco DEVE ser atualizado mesmo se o robô não "completou"
            if resultado_automacao.get("success") is True:
                deve_atualizar_banco = True
            elif msg == "CPF inválido ou sem acesso":
                deve_atualizar_banco = True
            elif msg == "Vínculo não encontrado":
                deve_atualizar_banco = True
            
            # Se for "Folha bloqueada" ou erro de sistema, deve_atualizar_banco continua False
            # e retornamos o erro do robô para o usuário
            if not deve_atualizar_banco:
                return jsonify(resultado_automacao), 200

        # Se chegou aqui e deve_atualizar_banco é True, chamamos a API
        if deve_atualizar_banco:
            response = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_status_tarefa",
                json={
                    "superintendente_id": superintendente_id,
                    "tipo_status": tipo_status
                }
            )

            if response.ok:
                api_data = response.json()
                # Se viemos de uma automação bem-sucedida, podemos personalizar a mensagem
                if resultado_automacao and resultado_automacao.get("success"):
                    api_data["message"] = f"Automação concluída: {api_data.get('message')}"
                
                return jsonify(api_data)
            else:
                return jsonify({"status": "error", "message": "Erro ao atualizar status no banco."}), 500

    except Exception as e:
        logging.error(f"Erro em finalizar_status_tarefa_gefop: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no fluxo GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ==============================================================================
# GEFOP: Finalizar Status da Tarefa em Lote
# ==============================================================================

@sistema_de_cadastro_de_processos_blueprint.route("/finalizar_status_tarefa_gefop_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def finalizar_status_tarefa_gefop_lote():
    data = request.get_json()
    mes = data.get("mes")
    ano = data.get("ano")
    selected_ids = data.get("selected_ids", []) # Recebe a lista de IDs do JS

    api_base_url = os.getenv("API_BASE_URL")
    
    try:
        # 1. Busca os processos (mantemos o filtro de status para segurança)
        payload = {"mes": mes, "ano": ano, "status": "lancado_rhnet", "per_page": 1000}
        response = requests_session.post(f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gefop_lote", json=payload)
        
        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar processos."}), 500
            
        processos_all = response.json().get("data", [])

        # 2. Lógica de Seleção:
        # Se o usuário marcou checkboxes, filtramos apenas aqueles.
        # Se não marcou nada, usamos todos os 'lancado_rhnet' (comportamento padrão).
        if selected_ids:
            # Converte para string para garantir a comparação correta
            ids_str = [str(i) for i in selected_ids]
            processos_para_lote = [
                {
                    "processo": p["processo"],
                    "cpf": p["servidor_cpf"],
                    "vinculo": p["vinculo"],
                    "superintendente_id": p["superintendente_id"],
                    "tipo_aposentadoria": p.get("classificacao"),
                    "portaria": p.get("portaria"),
                    "data_publicacao": p.get("data_publicacao")
                } 
                for p in processos_all if str(p["superintendente_id"]) in ids_str
            ]
        else:
            # Comportamento padrão: todos com status 'lancado_rhnet'
            processos_para_lote = [
                {
                    "processo": p["processo"],
                    "cpf": p["servidor_cpf"],
                    "vinculo": p["vinculo"],
                    "superintendente_id": p["superintendente_id"],
                    "tipo_aposentadoria": p.get("classificacao"),
                    "portaria": p.get("portaria"),
                    "data_publicacao": p.get("data_publicacao")
                } 
                for p in processos_all if p.get("status") == "lancado_rhnet"
            ]

        if not processos_para_lote:
            return jsonify({"status": "warning", "message": "Nenhum processo selecionado ou apto para o lote."})

        resultados = executar_lote_finalizar(processos_para_lote, mes, ano)

        sucessos = 0
        nao_gravados = []
        for res in resultados:
            msg = res.get("message", "")
            
            # LÓGICA DE ATUALIZAÇÃO DE STATUS:
            # 1. Se deu Sucesso (True)
            # 2. Se deu erro de CPF (False), mas queremos marcar como enviado para tirar da lista
            deve_atualizar_status = False
            
            if res.get("success") is True:
                deve_atualizar_status = True
            elif msg == "CPF inválido ou sem acesso":
                deve_atualizar_status = True
            elif msg == "Vínculo não encontrado":
                deve_atualizar_status = True
            
            # Se for "Folha bloqueada", deve_atualizar_status continua False
            # e o processo permanece como "lancado_rhnet" para a próxima tentativa.

            if deve_atualizar_status:
                sup_id = next(p["superintendente_id"] for p in processos_para_lote if p["processo"] == res["processo"])
                
                # Chamada para atualizar o status na API; só conta se o sistema gravou
                resp_status = requests_session.post(
                    f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_status_tarefa",
                    json={
                        "superintendente_id": sup_id, 
                        "tipo_status": "enviado_goiasprev"
                    }
                )
                if resp_status.ok:
                    sucessos += 1
                else:
                    logging.error(f"Erro ao gravar o status do processo {res['processo']}: {resp_status.status_code} - {resp_status.text}")
                    nao_gravados.append(res["processo"])

        mensagem = f"Lote processado. {sucessos} processos foram movidos para 'Enviado GOIASPREV'."
        if nao_gravados:
            return jsonify({"status": "warning", "message": f"{mensagem} Lançados no RHNet, mas não gravados no sistema: {', '.join(nao_gravados)}."})
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em finalizar_status_tarefa_gefop_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ==============================================================================
# GERAL
# ==============================================================================

@sistema_de_cadastro_de_processos_blueprint.route("/marcar_ciencia_processo_novo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def marcar_ciencia_processo_novo():
    data = request.get_json()
    sup_id = data.get("superintendente_id")
    usuario_logado = session["servidor"]["id"]

    if not sup_id:
        return jsonify({"status": "error", "message": "ID do processo não fornecido."}), 400

    try:
        api_base_url = os.getenv("API_BASE_URL")
        
        # CORREÇÃO: Chama a rota correta da API para ATUALIZAR o status
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/marcar_ciencia_processo_novo",
            json={"id": sup_id,
                  "usuario_id": usuario_logado
            }
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API."}), 500
            
        # Retorna a resposta exata que a API devolveu (success ou error)
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em marcar_ciencia_processo_novo: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("/marcar_ciencia_todos_novos_gemos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def marcar_ciencia_todos_novos_gemos():
    data = request.get_json()
    mes = data.get("mes")
    ano = data.get("ano")

    try:
        api_base_url = os.getenv("API_BASE_URL")
        usuario_logado = session["servidor"]["id"]
        
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/marcar_ciencia_todos_novos_gemos",
            json={
                "mes": mes,
                "ano": ano,
                "usuario_id": usuario_logado
            }
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API."}), 500
            
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em marcar_ciencia_todos_novos_gemos: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("/marcar_ciencia_todos_novos_suspe", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def marcar_ciencia_todos_novos_suspe():
    data = request.get_json()
    mes = data.get("mes")
    ano = data.get("ano")

    try:
        api_base_url = os.getenv("API_BASE_URL")
        usuario_logado = session["servidor"]["id"]
        
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/marcar_ciencia_todos_novos_suspe",
            json={
                "mes": mes,
                "ano": ano,
                "usuario_id": usuario_logado
            }
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API."}), 500
            
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em marcar_ciencia_todos_novos_suspe: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_cadastro_de_processos_blueprint.route("/marcar_ciencia_todos_novos_gefop", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def marcar_ciencia_todos_novos_gefop():
    data = request.get_json()
    mes = data.get("mes")
    ano = data.get("ano")

    try:
        api_base_url = os.getenv("API_BASE_URL")
        usuario_logado = session["servidor"]["id"]
        
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/marcar_ciencia_todos_novos_gefop",
            json={
                "mes": mes,
                "ano": ano,
                "usuario_id": usuario_logado
            }
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao comunicar com a API."}), 500
            
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em marcar_ciencia_todos_novos_gefop: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
# ======================================================================
# Parâmetros SUAP (via API SGDP -> SGDP_PARAMETRO_SISTEMA)
# ======================================================================
ELEMENTOS_PARAMETROS_SUAP = (
    "nomeSGDP",
    "cargoSGDP",
    "blocoInterno",
    "blocoApostila",
)


def _normalizar_parametros_suap(raw: dict) -> dict:
    """Extrai apenas as chaves esperadas do modal SUAP a partir de um dicionário {elemento: valor}."""
    valores = {chave: "" for chave in ELEMENTOS_PARAMETROS_SUAP}
    if not isinstance(raw, dict):
        return valores
    for chave in ELEMENTOS_PARAMETROS_SUAP:
        val = raw.get(chave)
        if val is not None:
            valores[chave] = str(val).strip()
    if not valores.get("blocoApostila") and raw.get("blocoDespacho") is not None:
        valores["blocoApostila"] = str(raw.get("blocoDespacho")).strip()
    return valores


def _carregar_parametros_suap() -> dict:
    """
    Lê os parâmetros do modal SUAP via API SGDP (tabela SGDP_PARAMETRO_SISTEMA).
    Usa a rota dedicada do módulo e faz fallback para /api/sistema_de_documentos_sei/carregar_parametros.
    """
    api_base_url = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not api_base_url:
        logging.error("API_BASE_URL não configurada ao carregar parâmetros SUAP.")
        return {chave: "" for chave in ELEMENTOS_PARAMETROS_SUAP}

    headers_nocache = {"Cache-Control": "no-cache", "Pragma": "no-cache"}
    rotas_get = (
        f"{api_base_url}/api/sistema_de_cadastro_de_processos/suap/parametros_assinatura",
        f"{api_base_url}/api/sistema_de_documentos_sei/carregar_parametros",
    )

    for url in rotas_get:
        try:
            resp = requests_session.get(url, headers=headers_nocache, timeout=15)
            if resp.status_code == 404:
                continue
            if resp.ok:
                data = resp.json() if resp.content else {}
                bruto = data.get("parametros") or data.get("data") or data
                if isinstance(bruto, dict):
                    return _normalizar_parametros_suap(bruto)
        except Exception as e:
            logging.error(f"Erro ao carregar parâmetros SUAP via API ({url}): {e}")

    return {chave: "" for chave in ELEMENTOS_PARAMETROS_SUAP}


def _salvar_parametros_suap(dados: dict, usuario_id: int | None = None) -> dict:
    """
    Salva ou atualiza os parâmetros do modal SUAP via API SGDP (tabela SGDP_PARAMETRO_SISTEMA).
    """
    sgdp = dados.get("sgdp") or {}
    blocos = dados.get("blocos") or {}

    mapa_novos = {
        "nomeSGDP": dados.get("nomeSGDP") if "nomeSGDP" in dados else sgdp.get("nome"),
        "cargoSGDP": dados.get("cargoSGDP") if "cargoSGDP" in dados else sgdp.get("cargo"),
        "blocoInterno": dados.get("blocoInterno") if "blocoInterno" in dados else blocos.get("interno"),
        "blocoApostila": (
            dados.get("blocoApostila")
            if "blocoApostila" in dados
            else (blocos.get("apostila") or blocos.get("assinatura"))
        ),
    }
    parametros_limpos = {
        k: str(v).strip() for k, v in mapa_novos.items() if v is not None
    }

    api_base_url = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not api_base_url:
        raise RuntimeError("API_BASE_URL não configurada ao salvar parâmetros SUAP.")

    payload_api = {
        "parametros": parametros_limpos,
        "usuario_id": usuario_id,
    }

    rotas_post = (
        f"{api_base_url}/api/sistema_de_cadastro_de_processos/suap/parametros_assinatura",
        f"{api_base_url}/api/sistema_de_documentos_sei/salvar_parametros",
    )

    ultimo_erro = "Erro ao salvar parâmetros SUAP na API."
    for url in rotas_post:
        try:
            resp = requests_session.post(url, json=payload_api, timeout=15)
            if resp.status_code == 404:
                continue
            data = resp.json() if resp.content else {}
            if resp.ok:
                bruto = data.get("parametros")
                if isinstance(bruto, dict):
                    return _normalizar_parametros_suap(bruto)
                return _carregar_parametros_suap()
            ultimo_erro = data.get("message") or data.get("error") or f"HTTP {resp.status_code}"
        except Exception as e:
            logging.error(f"Erro ao salvar parâmetros SUAP via API ({url}): {e}")
            ultimo_erro = str(e)

    raise RuntimeError(ultimo_erro)


@sistema_de_cadastro_de_processos_blueprint.route("/suap/parametros_assinatura", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def parametros_assinatura_suap():
    try:
        if request.method == "POST":
            dados = request.get_json(silent=True) or {}
            usuario_id = (session.get("usuario") or {}).get("id")
            parametros = _salvar_parametros_suap(dados, usuario_id=usuario_id)
            return jsonify({"status": "success", "parametros": parametros}), 200

        parametros = _carregar_parametros_suap()
        return jsonify({"status": "success", "parametros": parametros}), 200
    except Exception as e:
        logging.error(f"Erro em parametros_assinatura_suap: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ======================================================================
# Página SUAP
# ======================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/suap_page", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def suap_page():

    api_base_url = os.getenv('API_BASE_URL')

    usuario_logado = session["servidor"]["id"]
    
    # 1. LÓGICA DE REFERÊNCIA PADRÃO
    hoje = datetime.now()
    mes_padrao = hoje.month
    ano_padrao = hoje.year

    # Regra de virada de folha (ajuste o dia conforme sua regra de negócio, ex: 10 ou 19)
    if hoje.day > 10:
        if mes_padrao == 12:
            mes_padrao = 1
            ano_padrao += 1
        else:
            mes_padrao += 1
    
    # Busca os valores da página (filtros da URL)
    mes = request.args.get("mes", default=mes_padrao, type=int)
    ano = request.args.get("ano", default=ano_padrao, type=int)
    query = request.args.get("query", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    page_size = request.args.get("page_size", default=15, type=int)
    usuario = request.args.get("usuario", default=0, type=int)
    status = request.args.getlist("status")
    if not status:
        status = ["todos"]

    # Monta o payload para enviar para a API
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status,
        "page": page,
        "page_size": page_size,
        "usuario_logado": usuario_logado
    }

    # Variáveis padrão para o template (caso a API falhe, a página carrega vazia mas não quebra)
    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        # Chama a API usando requests_session
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_suap",
            json=payload
        )

        # A API manda o motivo no "message" também quando responde erro (ex.: SEI recusou a consulta ao bloco)
        response_data = response.json()
        if response.ok and response_data.get('status') == 'success':
            lista_processos = response_data.get('data', [])
            templates_dict = response_data.get('templates', {})
            paginas_total = response_data.get('paginas_total', 1)
            total_processos = response_data.get('total_processos', 0)
            usuarios_lista = response_data.get('usuarios', [])

            processos_novos = response_data.get('processos_novos_alert', [])
            tem_processo_novo = len(processos_novos) > 0
        else:
            flash(response_data.get('message', 'Erro ao buscar processos.'), 'error')
            processos_novos = []
            tem_processo_novo = False
            
    except Exception as e:
        logging.error(f"Erro em suap_page: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    parametros_suap = _carregar_parametros_suap()

    # Retornamos todos os dados para a página HTML
    return render_template(
        "sistema_de_cadastro_de_processos/suap/suap.html",
        title="Módulo SUAP",
        processos=lista_processos,
        mes_padrao=mes_padrao,
        mes=mes,
        ano_padrao=ano_padrao,
        ano=ano,
        now=hoje,
        page=page,
        page_size=page_size,
        pages=paginas_total,
        total_consulta=total_processos,
        usuarios=usuarios_lista,
        usuario=usuario,
        status=status,
        query=query,
        templates=templates_dict,
        parametros_suap=parametros_suap,

        processos_novos=processos_novos, 
        tem_processo_novo=tem_processo_novo,
        hide_btn_voltar = True
    )

# ==============================================================================
# SUAP: Executar Automação Apostilamento (individual e retificado)
# ==============================================================================
def _executar_automacao_individual(gerar, **extras):
    """
    Roda a automação de um processo com o service recebido (gerar_docs ou gerar_docs_retificados)
    e devolve a resposta que a tela espera. Os `extras` vão para o service (a apostila editada do retificado).
    """
    try:
        data = request.get_json()
        vinculo = data.get("vinculo")

        # Sem o ano de início do vínculo não dá para saber se precisa de edital: para antes de tocar no SEI
        match = re.search(r'/(\d{4})', vinculo or "")
        if not match:
            return jsonify({"status": "error", "message": "Processo sem vínculo com data de início. Vincule o servidor antes de gerar os documentos."}), 400
        ano_vinculo = int(match.group(1))

        # Cargo: o que está entre o primeiro " - " e o " ["
        match_cargo = re.search(r' - (.*?) \s*\[', vinculo)
        cargo_vinculo = match_cargo.group(1).strip() if match_cargo else ""

        resultado = gerar(
            process_number=data.get("processo"),
            cpf=data.get("cpf"),
            vinculo=vinculo,
            assinaturas=data.get("assinaturas"),
            ano_vinculo=ano_vinculo,
            cargo_vinculo=cargo_vinculo,
            **extras
        )

        # Login do SEI ou do RHNet falhou: a tela pede as senhas de novo e repete o processo
        if resultado.get('login_failed'):
            return jsonify({"status": "error", "message": "LOGIN_FAILED: Credenciais inválidas ou sessão expirada."}), 400

        if not resultado.get('success'):
            return jsonify({"status": "error", "message": resultado.get('message', "Nenhuma ocorrência pôde ser processada.")}), 400

        # Com aviso, os documentos foram gerados mas falta um passo no SEI: a tela mostra qual
        return jsonify({
            "status": "success",
            "aviso": resultado.get('aviso', False),
            "message": resultado['message'] if resultado.get('aviso') else "Apostilamento concluído!"
        }), 200

    except Exception as e:
        logging.error(f"Erro na automação individual da SUAP ({gerar.__name__}): {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/automacao/apostilamento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def automacao_apostilamento():
    return _executar_automacao_individual(gerar_docs)


@sistema_de_cadastro_de_processos_blueprint.route("/automacao/apostilamento/retificado", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def automacao_apostilamento_retificado():
    # A apostila vem do editor do modal. Ela só falta quando já está no SEI (o service confere);
    # quando vem, tem que estar completa, para parar antes de abrir o Chrome
    apostila = (request.get_json() or {}).get("apostila")
    if apostila is not None:
        erro = validar_apostila_retificada(apostila)
        if erro:
            return jsonify({"status": "error", "message": erro}), 400

    return _executar_automacao_individual(gerar_docs_retificados, apostila=apostila)

# ==============================================================================
# SUAP: Apostila retificada (modelo do editor e referências do SEI)
# ==============================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/suap/apostila_retificada/modelo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def modelo_apostila_retificada_suap():
    """
    Modelo da apostila retificada (apostila_suap.html, em Z:) preenchido com os dados da linha da tela e o
    assinante escolhido no modal de Assinatura, que a tela abre antes do editor (sem ele, vale o salvo).
    Diz também se a apostila do processo já está no SEI.
    """
    try:
        data = request.get_json() or {}
        processo = str(data.get("processo") or "").strip()
        if not processo:
            return jsonify({"status": "error", "message": "Processo não informado."}), 400

        nome_sgdp = str(data.get("nome_sgdp") or "").strip()
        cargo_sgdp = str(data.get("cargo_sgdp") or "").strip()
        if not nome_sgdp or not cargo_sgdp:
            parametros = _carregar_parametros_suap()
            nome_sgdp = nome_sgdp or parametros.get("nomeSGDP")
            cargo_sgdp = cargo_sgdp or parametros.get("cargoSGDP")

        secoes = montar_modelo_apostila_retificada(
            processo=processo,
            cpf=data.get("cpf"),
            vinculo=data.get("vinculo"),
            nome_servidor=data.get("nome"),
            nome_sgdp=nome_sgdp,
            cargo_sgdp=cargo_sgdp
        )

        return jsonify({"status": "success", "secoes": secoes, "apostila_existente": apostila_ja_gerada(processo)}), 200

    except Exception as e:
        logging.error(f"Erro ao montar a apostila retificada: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/suap/referencia_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def referencia_sei_suap():
    """Link do SEI para o nº de processo ou de documento digitado no editor da apostila."""
    try:
        protocolo = (request.get_json() or {}).get("protocolo")
        return jsonify({"status": "success", "data": consultar_referencia_sei(protocolo)}), 200

    except ReferenciaSeiErro as e:
        return jsonify({"status": "error", "message": str(e)}), e.status

    except Exception as e:
        logging.error(f"Erro ao consultar referência do SEI: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Não foi possível consultar o SEI."}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/suap/documentos_processo_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def documentos_processo_sei_suap():
    """Documentos do processo, com os links do SEI, para a lista de referências do editor da apostila."""
    try:
        processo = (request.get_json() or {}).get("processo")
        return jsonify({"status": "success", "data": listar_documentos_processo_sei(processo)}), 200

    except ReferenciaSeiErro as e:
        return jsonify({"status": "error", "message": str(e)}), e.status

    except Exception as e:
        logging.error(f"Erro ao listar os documentos do processo no SEI: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Não foi possível listar os documentos do processo no SEI."}), 500

# ==============================================================================
# SUAP: Executar Automação em Lote
# ==============================================================================
def _executar_automacao_lote(executar):
    """
    Roda o lote com a função recebida (executar_lote): os processos selecionados na tela ou, sem seleção,
    todos os do bloco que a API devolve com os filtros da página.
    """
    try:
        data = request.get_json()
        assinaturas = data.get('assinaturas', {})

        if data.get('mode') == 'selected':
            processos_para_executar = data.get('processos', [])
        else:  # mode == 'all'
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/obter_lista_completa_sei",
                json={"filters": data.get('filters', {})}
            )

            # Lista do bloco; se a API recusar, mostra o motivo que ela mandou
            resp_json = response.json()
            if not response.ok:
                return jsonify({"status": "error", "message": resp_json.get("message", "Falha ao obter lista total da API.")}), 500
            processos_para_executar = resp_json.get('data', [])

        if not processos_para_executar:
            return jsonify({"status": "error", "message": "Nenhum processo encontrado para execução."}), 400

        # Executa o lote com a lista completa (ex: 200 processos)
        results, restantes = executar(processos_para_executar, assinaturas)

        # Login do SEI/RHNet falhou no meio: devolve o que já foi feito e o que falta, para a tela pedir a senha e continuar daí
        if restantes:
            return jsonify({
                "status": "error",
                "message": "LOGIN_FAILED: Credenciais inválidas ou sessão do SEI/RHNet expirada.",
                "results": results,
                "restantes": restantes
            }), 400

        # O resumo (concluídos e falhas) é montado pela tela, que junta os resultados de antes e de depois de um novo login
        return jsonify({"status": "success", "results": results}), 200

    except Exception as e:
        logging.error(f"Erro no lote da SUAP ({executar.__name__}): {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/executar_automacao_apostilamento_lote_suap", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def executar_automacao_apostilamento_lote_suap():
    return _executar_automacao_lote(executar_lote)

# ==============================================================================
# SUAP: Concluir Processos (apostilas do bloco de assinatura)
# ==============================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/concluir_processo_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def concluir_processo_lote():
    try:
        data = request.get_json()
        # Sem o 0 inicial: o SEI recusa concluir processo com a unidade "06631"
        id_unidade = "6631"
        id_bloco_apostila = data.get("id_bloco_apostila")

        # 1. Consultar o bloco de apostilas
        resp_bloco = requests_session.post(
            f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_bloco",
            json={"IdUnidade": id_unidade, "IdBloco": id_bloco_apostila, "SinRetornarProtocolos": "S"}
        )

        if not resp_bloco.ok:
            return jsonify({"status": "error", "message": "Erro ao consultar bloco de apostilas."}), 400

        todos_documentos = resp_bloco.json().get("data", {}).get("Protocolos", [])
        if not todos_documentos:
            return jsonify({"status": "warning", "message": "Bloco vazio."}), 200

        sucessos = 0
        falhas = 0
        # Processos concluídos cuja apostila não saiu do bloco (precisa ser retirada à mão no SEI)
        apostilas_no_bloco = []

        # 2. Mapeamos os documentos para identificar os processos pai
        # mapa_processos = { "num_processo": "id_apostila" }
        mapa_processos = {}

        for doc in todos_documentos:
            id_doc = doc.get("ProtocoloFormatado")
            identificacao = doc.get("Identificacao", "").upper()

            # Filtramos apenas o que for de fato Apostila (segurança extra)
            if "APOSTILA" in identificacao:
                # Consultamos o documento para saber a qual processo ele pertence
                resp_doc = requests_session.post(
                    f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento",
                    json={"IdUnidade": id_unidade, "ProtocoloDocumento": id_doc}
                )

                if resp_doc.ok:
                    num_processo = resp_doc.json().get("data", {}).get("ProcedimentoFormatado")
                    if num_processo:
                        mapa_processos[num_processo] = id_doc

        # 3. Processamos a conclusão por PROCESSO
        for num_processo, id_apostila in mapa_processos.items():
            # Concluir o processo pai no SEI
            resp_concluir = requests_session.post(
                f"https://sgdp.educacao.go.gov.br/api/sei_api/concluir_processo",
                json={"IdUnidade": id_unidade, "ProtocoloProcedimento": num_processo}
            )

            if resp_concluir.ok:
                # Retira a apostila do bloco após concluir o processo
                resp_retirar = requests_session.post(
                    f"https://sgdp.educacao.go.gov.br/api/sei_api/retirar_documento_bloco",
                    json={
                        "IdUnidade": id_unidade,
                        "IdBloco": id_bloco_apostila,
                        "ProtocoloDocumento": id_apostila
                    }
                )
                if resp_retirar.ok:
                    sucessos += 1
                else:
                    apostilas_no_bloco.append(f"{num_processo} (apostila {id_apostila})")
            else:
                falhas += 1

        message = f"Processamento concluído. Processos finalizados: {sucessos + len(apostilas_no_bloco)}, Falhas: {falhas}."
        # Com aviso, a tela mostra quais apostilas ficaram no bloco
        if apostilas_no_bloco:
            message += f" Em {len(apostilas_no_bloco)} deles a apostila não saiu do bloco {id_bloco_apostila}; retire pelo SEI: {', '.join(apostilas_no_bloco)}."

        return jsonify({
            "status": "success",
            "aviso": bool(apostilas_no_bloco),
            "message": message
        }), 200

    except Exception as e:
        logging.error(f"Erro em concluir_processo_lote: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Erro interno: {str(e)}"}), 500

# ==============================================================================
# SUAP: Vínculo e tipo de aposentadoria do processo
# ==============================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/get_vinculos_by_cpf_suap", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_vinculos_by_cpf_suap():
    try:
        cpf = request.get_json().get("cpf")
        if not cpf:
            return jsonify({"status": "error", "message": "CPF não informado."}), 400

        # A API devolve os vínculos do CPF e o nome do servidor
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_vinculos_by_cpf_suap",
            json={"cpf": cpf}
        )
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em get_vinculos_by_cpf_suap: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_cadastro_de_processos_blueprint.route("/vincular_processo_suap", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def vincular_processo_suap():
    try:
        # A API grava o vínculo e o tipo de aposentadoria do processo na tabela RegistroInteressados
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/salvar_vinculo_suap",
            json=request.get_json()
        )
        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em vincular_processo_suap: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ==============================================================================
# SUAP: Senhas do SEI e do Expresso (modal duplo)
# ==============================================================================
@sistema_de_cadastro_de_processos_blueprint.route("/verificar_login_duplo")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def verificar_login_duplo():
    # As senhas ficam nas variáveis de ambiente do Portal (as mesmas que as outras telas usam), e não na sessão
    logado = all(os.getenv(chave) for chave in ("usuario_SEI", "senha_SEI", "usuario_Expresso", "senha_Expresso"))
    return jsonify({"logado": logado})


@sistema_de_cadastro_de_processos_blueprint.route("/set_login_duplo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def set_login_duplo():
    # As senhas não são testadas aqui: a automação testa no login, antes de gravar qualquer coisa no SEI
    try:
        data = request.get_json()

        # 1. Guarda nas variáveis de ambiente, que a automação lê
        os.environ["usuario_SEI"] = data['sei_user']
        os.environ["senha_SEI"] = data['sei_pass']
        os.environ["usuario_Expresso"] = data['exp_user']
        os.environ["senha_Expresso"] = data['exp_pass']
    except Exception as e:
        logging.error(f"Erro em set_login_duplo: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": f"Não foi possível salvar as senhas do SEI e do Expresso: {e}"}), 500

    # 2. Grava no arquivo local (tmp/.user); se falhar, as senhas valem até fechar o Portal
    try:
        save_user_data()
    except Exception as e:
        logging.error(f"Erro em set_login_duplo: {e}\n{traceback.format_exc()}")

    return jsonify({"status": "success"})
