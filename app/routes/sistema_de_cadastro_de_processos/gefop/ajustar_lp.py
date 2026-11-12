# Imports padrões
import logging
import os
import re
import traceback
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_cadastro_de_processos.historico_funcional import *
from app.services.sistema_de_cadastro_de_processos.gefop.ajustar_lp.bot_ajustar_lp import bot_ajustar_lp_rhnet
from app.services.sistema_de_cadastro_de_processos.gefop.ajustar_lp.bot_ajustar_lp_lote import bot_ajustar_lp_rhnet_lote
from app.services.sistema_de_cadastro_de_processos.gefop.analisar_ocorrencia.bot_analisar_ocorrencia import bot_analisar_ocorrencia_rhnet
from app.services.sistema_de_cadastro_de_processos.gefop.analisar_ocorrencia.bot_analisar_ocorrencia_lote import bot_analisar_ocorrencia_rhnet_lote

ajustar_lp_blueprint = Blueprint(
	"sistema_de_cadastro_de_processos_ajustar_lp",
	__name__,
)

@ajustar_lp_blueprint.route("/ajustar_lp", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ajustar_lp():
    # Lógica ou renderização da página de listagem / ajuste de licença-prêmio
    return render_template(
        "sistema_de_cadastro_de_processos/gefop/ajustar_lp/ajustar_lp.html",
        title="Ajustar Licença-Prêmio",
        hide_btn_voltar=True
    )

@ajustar_lp_blueprint.route("/ajustar_lp/dados", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def dados_licenca_premio():
    try:
        referencia_id = request.args.get('referencia_id', type=int)
        api_base_url = os.getenv('API_BASE_URL')
        
        # Faz a chamada para a API validando o token JWT integrado na requests_session
        response = requests_session.get(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/dados_licenca_premio",
            params={"referencia_id": referencia_id} if referencia_id else {}
        )
        
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            logging.error(f"Erro na API dados_licenca_premio: {response.status_code} - {response.text}")
            return jsonify({"error": "Erro ao buscar dados da licença-prêmio"}), 500
            
    except Exception as e:
        logging.error(f"Erro ao buscar dados da licença-prêmio: {str(e)}\n{traceback.format_exc()}")
        return jsonify({"error": "Erro interno do servidor"}), 500

# ==============================================================================
# GEFOP: Finalizar Status da Tarefa
# ==============================================================================

@ajustar_lp_blueprint.route("/ajustar_lp_rhnet", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ajustar_lp_rhnet():
    data = request.get_json()
    
    # Dados básicos
    mes = data.get("mes")
    ano = data.get("ano")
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
            resultado_automacao = bot_ajustar_lp_rhnet(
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
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/atualizar_status_lp",
                json={
                    "processo": processo,
                    "status_lp": "lp_ajustada"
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
        logging.error(f"Erro em ajustar_lp_rhnet: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no fluxo GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ==============================================================================
# GEFOP: Finalizar Status da Tarefa em Lote
# ==============================================================================

@ajustar_lp_blueprint.route("/ajustar_lp_rhnet_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ajustar_lp_rhnet_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    referencia_id = data.get("referencia_id")
    selected_ids = data.get("selected_ids", [])

    api_base_url = os.getenv("API_BASE_URL")
    
    try:
        # 1. Busca os processos (mantemos o filtro de status para segurança)
        payload = {
            "mes": mes,
            "ano": ano,
            "referencia_id": referencia_id,
            "status": "",
        }
        response = requests_session.post(f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gefop_lp_lote", json=payload)
        
        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar processos."}), 500
            
        processos_all = response.json().get("data", [])

        # A referência normalmente vem no formato MM/YYYY. Use-a como
        # fallback para clientes antigos que ainda não enviam mes/ano.
        if not mes or not ano:
            for processo in processos_all:
                referencia_texto = processo.get("referencia_texto") or processo.get("referencia")
                correspondencia = re.search(r"\b(\d{1,2})/(\d{4})\b", str(referencia_texto or ""))
                if correspondencia:
                    mes = correspondencia.group(1).zfill(2)
                    ano = correspondencia.group(2)
                    break

        # 2. Lógica de Seleção:
        # Se o usuário marcou checkboxes, filtramos apenas aqueles.
        # Se não marcou nada, usamos todos os 'lancado_rhnet' (comportamento padrão).
        ids_str = {str(item) for item in selected_ids}
        processos_para_lote = []
        for processo in processos_all:
            processo_referencia = processo.get("referencia_id")
            if (
                referencia_id is not None
                and processo_referencia is not None
                and str(processo_referencia) != str(referencia_id)
            ):
                continue
            if ids_str and (
                str(processo.get("superintendente_id")) not in ids_str
                and str(processo.get("processo")) not in ids_str
            ):
                continue
            processos_para_lote.append({
                "processo": processo.get("processo"),
                "cpf": processo.get("servidor_cpf"),
                "vinculo": processo.get("vinculo"),
                "superintendente_id": processo.get("superintendente_id"),
                "tipo_aposentadoria": processo.get("classificacao"),
                "portaria": processo.get("portaria"),
                "data_publicacao": processo.get("data_publicacao"),
            })

        if not processos_para_lote:
            return jsonify({"status": "warning", "message": "Nenhum processo selecionado ou apto para o lote."})

        resultados = bot_ajustar_lp_rhnet_lote(processos_para_lote, mes, ano)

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
            elif "CPF" in msg or "inválido" in msg or "sem acesso" in msg:
                deve_atualizar_status = True
            elif msg == "Vínculo não encontrado":
                deve_atualizar_status = True
            
            # Se for "Folha bloqueada", deve_atualizar_status continua False
            # e o processo permanece como "lancado_rhnet" para a próxima tentativa.

            if deve_atualizar_status:
                processo_lote = next(
                    (p for p in processos_para_lote if p["processo"] == res.get("processo")),
                    None,
                )
                if not processo_lote:
                    logging.error(
                        "Processo retornado pelo lote não foi encontrado: %s",
                        res.get("processo"),
                    )
                    nao_gravados.append(res.get("processo", "desconhecido"))
                    continue

                num_proc = processo_lote["processo"]
                
                # Chamada para atualizar o status_lp na nova API dedicada
                resp_status = requests_session.post(
                    f"{api_base_url}/api/sistema_de_cadastro_de_processos/atualizar_status_lp",
                    json={
                        "processo": num_proc, 
                        "status_lp": "lp_ajustada"
                    }
                )
                if resp_status.ok:
                    sucessos += 1
                else:
                    logging.error(f"Erro ao gravar o status_lp do processo {res['processo']}: {resp_status.status_code}\n{resp_status.text}")
                    nao_gravados.append(res["processo"])

        mensagem = f"Lote processado. {sucessos} processos foram movidos para 'Enviado GOIASPREV'."
        if nao_gravados:
            return jsonify({"status": "warning", "message": f"{mensagem} Lançados no RHNet, mas não gravados no sistema: {', '.join(nao_gravados)}."})
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em ajustar_lp_rhnet_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@ajustar_lp_blueprint.route("/gefop_analisar_acerto", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_analisar_acerto():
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

    # Na tela Analisar Acerto exibimos apenas 'pendentes' e 'calculado'
    status_api = ["pendentes", "calculado"] if "todos" in status else [
        s for s in status if s in ("pendentes", "calculado", "novos")
    ]
    if not status_api:
        status_api = ["pendentes", "calculado"]

    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status_api,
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
                lista_processos = [
                    p for p in response_data.get('data', [])
                    if p.get('status') not in ('lancado_rhnet', 'enviado_goiasprev', 'concluido')
                ]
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
        logging.error(f"Erro em gefop_finalizar_ocorrencias: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/analisar_acerto/analisar_acerto.html",
        title="Módulo GEFOP - Analisar Acerto",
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

@ajustar_lp_blueprint.route("/analisar_ocorrencia_gefop", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def analisar_ocorrencia_gefop():
    data = request.get_json() or {}
    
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

    # Por padrão, permitimos a atualização do banco
    deve_atualizar_banco = True
    resultado_automacao = None

    try:
        # Executa o robô de análise de ocorrências no RHNet
        if tipo_status in ('calculado', 'enviado_goiasprev'):
            resultado_automacao = bot_analisar_ocorrencia_rhnet(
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
                resultado_automacao.setdefault("status", "error")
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
        logging.error(f"Erro em analisar_ocorrencia_gefop: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no fluxo GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@ajustar_lp_blueprint.route("/analisar_ocorrencia_gefop_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def analisar_ocorrencia_gefop_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    selected_ids = data.get("selected_ids", [])

    api_base_url = os.getenv("API_BASE_URL")
    usuario_logado = session["servidor"]["id"]

    try:
        # 1. Busca processos pendentes da referência informada
        payload = {
            "mes": int(mes) if mes else None,
            "ano": int(ano) if ano else None,
            "query": None,
            "usuario": 0,
            "status": ["pendentes"],
            "page": 1,
            "page_size": 1000,
            "usuario_logado": usuario_logado,
        }

        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gefop",
            json=payload,
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar processos na API."}), 500

        res_data = response.json()
        processos_all = res_data.get("data", [])

        # 2. Filtra apenas os processos com status 'pendente' (exclui calculado, lancado_rhnet, enviado_goiasprev, concluido)
        ids_str = {str(item) for item in selected_ids if item is not None}
        processos_para_lote = []

        for p in processos_all:
            status_atual = (p.get("status") or "").strip().lower()
            if status_atual in ("calculado", "lancado_rhnet", "enviado_goiasprev", "concluido"):
                continue

            if ids_str and (
                str(p.get("superintendente_id")) not in ids_str
                and str(p.get("processo")) not in ids_str
            ):
                continue

            processos_para_lote.append({
                "processo": p.get("processo"),
                "cpf": p.get("servidor_cpf"),
                "vinculo": p.get("vinculo"),
                "superintendente_id": p.get("superintendente_id"),
                "tipo_aposentadoria": p.get("classificacao"),
                "portaria": p.get("portaria"),
                "data_publicacao": p.get("data_publicacao"),
            })

        if not processos_para_lote:
            return jsonify({
                "status": "warning",
                "message": "Nenhum processo pendente selecionado ou apto para o lote nesta referência."
            })

        # 3. Executa o robô em lote usando uma única sessão do navegador
        resultados = bot_analisar_ocorrencia_rhnet_lote(processos_para_lote, mes, ano)

        if isinstance(resultados, dict) and not resultados.get("success", True):
            return jsonify({
                "status": "error",
                "message": resultados.get("message", "Falha ao executar lote no RHNet.")
            }), 400

        # 4. Atualiza o status de cada processo analisado com sucesso para 'calculado'
        sucessos = 0
        nao_gravados = []

        for res in resultados:
            msg = res.get("message", "")
            deve_atualizar_status = False

            if res.get("success") is True:
                deve_atualizar_status = True
            elif "CPF" in msg or "inválido" in msg or "sem acesso" in msg:
                deve_atualizar_status = True
            elif msg == "Vínculo não encontrado" or "Vínculo" in msg and "não encontrado" in msg:
                deve_atualizar_status = True

            if deve_atualizar_status:
                sup_id = res.get("superintendente_id")
                if not sup_id:
                    processo_lote = next(
                        (p for p in processos_para_lote if p["processo"] == res.get("processo")),
                        None,
                    )
                    sup_id = processo_lote.get("superintendente_id") if processo_lote else None

                if not sup_id:
                    logging.error("superintendente_id não encontrado para o processo %s", res.get("processo"))
                    nao_gravados.append(str(res.get("processo", "desconhecido")))
                    continue

                resp_status = requests_session.post(
                    f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_status_tarefa",
                    json={
                        "superintendente_id": sup_id,
                        "tipo_status": "calculado",
                    },
                )
                if resp_status.ok:
                    sucessos += 1
                else:
                    logging.error(
                        "Erro ao gravar status 'calculado' do processo %s: %s\n%s",
                        res.get("processo"),
                        resp_status.status_code,
                        resp_status.text,
                    )
                    nao_gravados.append(str(res.get("processo", "desconhecido")))

        mensagem = f"Lote processado. {sucessos} processo(s) foram movidos para 'Calculado'."
        if nao_gravados:
            return jsonify({
                "status": "warning",
                "message": f"{mensagem} Analisados no RHNet, mas não gravados no sistema: {', '.join(nao_gravados)}."
            })
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em analisar_ocorrencia_gefop_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote Analisar Ocorrência GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500


@ajustar_lp_blueprint.route("/ler_dados_devolucao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ler_dados_devolucao():
    data = request.get_json() or {}
    vinculo = data.get("vinculo")
    api_base_url = os.getenv("API_BASE_URL")

    if not vinculo:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_dados_devolucao_api",
            json={"vinculo": vinculo}
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar dados de devolução na API."}), response.status_code

        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em ler_dados_devolucao: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@ajustar_lp_blueprint.route("/ler_dados_ocorrencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ler_dados_ocorrencia():
    data = request.get_json() or {}
    vinculo = data.get("vinculo")
    api_base_url = os.getenv("API_BASE_URL")

    if not vinculo:
        return jsonify({"status": "error", "message": "Vínculo não informado."}), 400

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_dados_ocorrencia_api",
            json={"vinculo": vinculo}
        )

        if not response.ok:
            return jsonify({"status": "error", "message": "Erro ao buscar dados de ocorrência na API."}), response.status_code

        return jsonify(response.json()), response.status_code

    except Exception as e:
        logging.error(f"Erro em ler_dados_ocorrencia: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@ajustar_lp_blueprint.route("/gefop_cadastrar_acerto", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_cadastrar_acerto():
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
        status = ["calculado"]

    status_api = [s for s in status if s in ("calculado", "novos")]
    if not status_api:
        status_api = ["calculado"]

    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status_api,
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
                lista_processos = [
                    p for p in response_data.get('data', [])
                    if p.get('status') == 'calculado'
                ]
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
        logging.error(f"Erro em gefop_finalizar_ocorrencias: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/cadastrar_acerto/cadastrar_acerto.html",
        title="Módulo GEFOP - Cadastrar Acerto",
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

@ajustar_lp_blueprint.route("/gefop_executar_cadastro_ocorrencia", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_executar_cadastro_ocorrencia():
    pass