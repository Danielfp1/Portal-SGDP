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
import calendar
from datetime import timedelta
from app.services.sistema_de_cadastro_de_processos.gefop.lancar_acerto.lancar_acerto import (
    bot_lancar_acerto_rhnet,
    bot_lancar_acerto_rhnet_lote,
)
from app.services.sistema_de_cadastro_de_processos.gefop.lancar_acerto.verificar_bloqueio import (
    bot_verificar_bloqueio_rhnet,
)
from app.services.sistema_de_cadastro_de_processos.gefop.lancar_acerto.verificar_bloqueio_lote import (
    bot_verificar_bloqueio_rhnet_lote,
)
from app.services.sistema_de_cadastro_de_processos.gefop.finalizar_ocorrencia.finalizar_ocorrencia import (
    bot_finalizar_ocorrencia_rhnet,
    bot_finalizar_ocorrencia_rhnet_lote,
)
from app.services.sistema_de_cadastro_de_processos.gefop.finalizar_ocorrencia_mseguinte.finalizar_ocorrencia_mseguinte import (
    bot_finalizar_ocorrencia_mseguinte_rhnet,
    bot_finalizar_ocorrencia_mseguinte_rhnet_lote,
)

ajustar_lp_blueprint = Blueprint(
	"sistema_de_cadastro_de_processos_ajustar_lp",
	__name__,
)

@ajustar_lp_blueprint.route("/ajustar_lp", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def ajustar_lp():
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

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/ajustar_lp/ajustar_lp.html",
        title="Ajustar Licença-Prêmio",
        mes_padrao=mes_padrao,
        mes=mes,
        ano_padrao=ano_padrao,
        ano=ano,
        hide_btn_voltar=True
    )

@ajustar_lp_blueprint.route("/ajustar_lp/dados", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def dados_licenca_premio():
    try:
        referencia_id = request.args.get('referencia_id', type=int)
        mes = request.args.get('mes', type=int)
        ano = request.args.get('ano', type=int)
        api_base_url = os.getenv('API_BASE_URL')
        
        # Faz a chamada para a API validando o token JWT integrado na requests_session
        response = requests_session.get(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/dados_licenca_premio",
            params={"referencia_id": referencia_id} if referencia_id else {}
        )
        
        if response.status_code == 200:
            dados = response.json()
            if isinstance(dados, list) and dados:
                usuario_logado = (session.get("servidor") or {}).get("id")
                mapa_sit = _obter_mapa_situacao_pagamento_gefop(api_base_url, mes, ano, usuario_logado)
                for item in dados:
                    if isinstance(item, dict):
                        _preencher_situacao_pagamento_item(item, mapa_sit)
            return jsonify(dados)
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
                # Para cada processo exibido na página, consulta diretamente ler_acertos_api pelo vínculo
                acertos_por_vinculo = {}
                for p in lista_processos:
                    vinc = p.get("vinculo")
                    if vinc is None:
                        p["acertos_cadastrados"] = {}
                        continue

                    chave_vinc = str(vinc)
                    if chave_vinc not in acertos_por_vinculo:
                        acertos_por_vinculo[chave_vinc] = {}
                        try:
                            resp_oc = requests_session.post(
                                f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_acertos_api",
                                json={"vinculo": vinc}
                            )
                            if resp_oc.ok:
                                oc_json = resp_oc.json()
                                itens_oc = oc_json.get("data", []) if isinstance(oc_json, dict) else oc_json
                                if isinstance(itens_oc, list):
                                    for item in itens_oc:
                                        _adicionar_item_mapa_acertos(acertos_por_vinculo, item, vinculo_padrao=vinc)
                        except Exception as oc_err:
                            logging.warning(f"Não foi possível consultar ler_acertos_api para vínculo {vinc}: {oc_err}")

                    p["acertos_cadastrados"] = acertos_por_vinculo.get(chave_vinc, {})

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

CODIGO_OCORRENCIA_CATEGORIA = {
    "510": "13_salario",
    "587": "13_salario",
    "404": "ferias",
    "613": "ferias",
    "146": "devolucao",
    "1656": "bonus",
}

RUBRICA_PARA_CODIGO = {
    "100138": "510",
    "100162": "587",
    "100020": "404",
    "100172": "613",
    "100584": "1656",
}


def _adicionar_item_mapa_acertos(mapa, item, vinculo_padrao=""):
    """Normaliza um registro retornado por listar_acertos_efetivos ou ler_dados_ocorrencia_api no mapa por vínculo."""
    if not isinstance(item, dict):
        return
    chave_vinc = str(item.get("vinculo") or vinculo_padrao or "")
    if not chave_vinc:
        return

    raw_detalhes = item.get("detalhes")
    if isinstance(raw_detalhes, str):
        try:
            raw_detalhes = json.loads(raw_detalhes)
        except Exception:
            raw_detalhes = {}
    detalhes = dict(raw_detalhes) if isinstance(raw_detalhes, dict) else {}
    rubrica_val = str(item.get("rubrica") or detalhes.get("rubrica_id") or detalhes.get("rubrica") or "").strip()
    tipo_ocorrencia_raw = str(item.get("tipo_de_ocorrencia") or "").strip()

    cod_str = str(
        item.get("codigo_ocorrencia")
        or item.get("codigo_de_ocorrencia")
        or detalhes.get("codigo_de_ocorrencia")
        or RUBRICA_PARA_CODIGO.get(rubrica_val)
        or (tipo_ocorrencia_raw if tipo_ocorrencia_raw in CODIGO_OCORRENCIA_CATEGORIA else "")
        or ("146" if rubrica_val.startswith("110") and len(rubrica_val) == 7 else "")
        or ""
    ).strip()

    desc_tipo = item.get("descricao") or tipo_ocorrencia_raw or ""
    tipo_chave = _categoria_por_codigo_ocorrencia(cod_str, desc_tipo)
    if not tipo_chave and tipo_ocorrencia_raw in ("13_salario", "ferias", "devolucao", "bonus"):
        tipo_chave = tipo_ocorrencia_raw
    if not tipo_chave:
        return

    if rubrica_val:
        detalhes.setdefault("rubrica", rubrica_val)
        detalhes.setdefault("rubrica_id", rubrica_val)
    if item.get("observacao") and not detalhes.get("historico"):
        detalhes["historico"] = item.get("observacao")

    status_raw = str(detalhes.get("status") or item.get("status") or "cadastrado").strip().lower()
    status_ocorrencia = "lançado_rhnet" if status_raw in ("lançado_rhnet", "lancado_rhnet") else status_raw
    detalhes["status"] = status_ocorrencia

    mapa.setdefault(chave_vinc, {}).setdefault(tipo_chave, []).append({
        "id": item.get("id"),
        "referencia": item.get("referencia"),
        "acerto_tipo_id": item.get("acerto_tipo_id"),
        "tipo_de_ocorrencia": tipo_chave,
        "codigo_de_ocorrencia": cod_str,
        "descricao": desc_tipo,
        "status": status_ocorrencia,
        "detalhes": detalhes,
    })


def _buscar_acertos_categoria(api_base_url, vinculo, categoria):
    """Busca os registros persistidos para disponibilizar seus IDs após salvar."""
    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_acertos_api",
            json={"vinculo": vinculo}
        )
        if not response.ok:
            logging.warning(
                "Não foi possível atualizar os acertos do vínculo %s após salvar (HTTP %s).",
                vinculo,
                response.status_code,
            )
            return None

        response_data = response.json()
        itens = response_data.get("data", []) if isinstance(response_data, dict) else response_data
        mapa = {}
        if isinstance(itens, list):
            for item in itens:
                _adicionar_item_mapa_acertos(mapa, item, vinculo_padrao=vinculo)
        return mapa.get(str(vinculo), {}).get(categoria, [])
    except Exception as e:
        logging.warning(
            "Não foi possível atualizar os acertos do vínculo %s após salvar: %s",
            vinculo,
            e,
        )
        return None


def _categoria_por_codigo_ocorrencia(codigo_ocorrencia, descricao=""):
    """Mapeia codigo_ocorrencia (e fallback por descrição) de SGDP_ACERTOS_TIPOS para a coluna da tela."""
    cod = str(codigo_ocorrencia or "").strip()
    if cod in CODIGO_OCORRENCIA_CATEGORIA:
        return CODIGO_OCORRENCIA_CATEGORIA[cod]
    desc = str(descricao or "").lower()
    if "13" in desc or "décimo" in desc or "decimo" in desc:
        return "13_salario"
    if "férias" in desc or "ferias" in desc:
        return "ferias"
    if "devolu" in desc:
        return "devolucao"
    if "bônus" in desc or "bonus" in desc:
        return "bonus"
    return ""


def _montar_registros_ocorrencia(data, usuario_id):
    """Monta a lista de registros e payload padrão para cadastro/edição na API."""
    referencia = data.get("referencia")
    vinculo = data.get("vinculo")
    tipo_de_ocorrencia = data.get("tipo_de_ocorrencia") or data.get("categoria")
    rubricas = data.get("rubricas", [])

    registros = []
    for item in rubricas:
        detalhes = item.get("detalhes") or item.get("dados_ocorrencia") or {}
        rubrica_id = item.get("rubrica_id") or detalhes.get("rubrica_id") or detalhes.get("rubrica")
        if rubrica_id:
            detalhes["rubrica_id"] = str(rubrica_id)

        codigo_de_ocorrencia = str(
            item.get("codigo_de_ocorrencia")
            or item.get("rubrica_codigo")
            or detalhes.get("codigo_de_ocorrencia")
            or ""
        ).strip()
        if codigo_de_ocorrencia:
            detalhes["codigo_de_ocorrencia"] = codigo_de_ocorrencia

        detalhes["status"] = detalhes.get("status") or "cadastrado"

        reg = {
            "referencia": referencia,
            "vinculo": vinculo,
            "rubrica_id": str(rubrica_id) if rubrica_id else None,
            "codigo_ocorrencia": codigo_de_ocorrencia,
            "tipo_de_ocorrencia": tipo_de_ocorrencia,
            "usuario_id": usuario_id,
            "detalhes": detalhes,
        }
        if item.get("acerto_id"):
            reg["id"] = item.get("acerto_id")
            reg["acerto_id"] = item.get("acerto_id")
        registros.append(reg)

    payload_api = {
        **data,
        "referencia": referencia,
        "vinculo": vinculo,
        "tipo_de_ocorrencia": tipo_de_ocorrencia,
        "usuario_id": usuario_id,
        "registros": registros,
    }
    return payload_api


@ajustar_lp_blueprint.route("/gefop_cadastrar_ocorrencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_cadastrar_ocorrencia():
    data = request.get_json() or {}
    api_base_url = os.getenv('API_BASE_URL')
    usuario_id = (session.get("usuario") or {}).get("id") or (session.get("servidor") or {}).get("id")

    if not data.get("vinculo") or not data.get("rubricas"):
        return jsonify({
            "status": "error",
            "message": "Vínculo e dados da rubrica são obrigatórios."
        }), 400

    payload_api = _montar_registros_ocorrencia(data, usuario_id)

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/gefop_cadastrar_ocorrencia_api",
            json=payload_api
        )

        if response.ok:
            response_data = response.json()
            acertos_categoria = _buscar_acertos_categoria(
                api_base_url,
                data.get("vinculo"),
                payload_api.get("tipo_de_ocorrencia"),
            )
            if isinstance(response_data, dict) and acertos_categoria is not None:
                response_data["acertos_categoria"] = acertos_categoria
            return jsonify(response_data), response.status_code

        try:
            err_json = response.json()
            return jsonify(err_json), response.status_code
        except Exception:
            return jsonify({
                "status": "error",
                "message": f"Erro ao cadastrar ocorrência na API (HTTP {response.status_code})."
            }), response.status_code

    except Exception as e:
        logging.error(f"Erro em gefop_cadastrar_ocorrencia: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao cadastrar ocorrência de acerto GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_editar_ocorrencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_editar_ocorrencia():
    data = request.get_json() or {}
    api_base_url = os.getenv('API_BASE_URL')
    usuario_id = (session.get("usuario") or {}).get("id") or (session.get("servidor") or {}).get("id")

    if not data.get("vinculo") or not data.get("rubricas"):
        return jsonify({
            "status": "error",
            "message": "Vínculo e dados da rubrica são obrigatórios."
        }), 400

    rubricas = data.get("rubricas") or []
    rubricas_existentes = [r for r in rubricas if r.get("acerto_id")]
    rubricas_novas = [r for r in rubricas if not r.get("acerto_id")]

    tipo_de_ocorrencia = data.get("tipo_de_ocorrencia") or data.get("categoria")

    try:
        ultima_resposta = None

        # 1. Atualiza individualmente cada ocorrência que já possui acerto_id no banco
        for rub_existente in rubricas_existentes:
            ac_id = rub_existente.get("acerto_id")
            dados_unitarios = {
                **data,
                "id": ac_id,
                "acerto_id": ac_id,
                "acerto_ids": [ac_id],
                "rubricas": [rub_existente],
            }
            payload_edit = _montar_registros_ocorrencia(dados_unitarios, usuario_id)
            ultima_resposta = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/gefop_editar_ocorrencia_api",
                json=payload_edit
            )
            if not ultima_resposta.ok:
                try:
                    return jsonify(ultima_resposta.json()), ultima_resposta.status_code
                except Exception:
                    return jsonify({
                        "status": "error",
                        "message": f"Erro ao editar ocorrência na API (HTTP {ultima_resposta.status_code})."
                    }), ultima_resposta.status_code

        # 2. Cadastra (insere) as novas ocorrências adicionadas no modal (sem acerto_id)
        if rubricas_novas:
            dados_novos = {
                **data,
                "acerto_ids": [],
                "rubricas": rubricas_novas,
            }
            dados_novos.pop("acerto_id", None)
            dados_novos.pop("id", None)
            payload_cad = _montar_registros_ocorrencia(dados_novos, usuario_id)
            ultima_resposta = requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/gefop_cadastrar_ocorrencia_api",
                json=payload_cad
            )
            if not ultima_resposta.ok:
                try:
                    return jsonify(ultima_resposta.json()), ultima_resposta.status_code
                except Exception:
                    return jsonify({
                        "status": "error",
                        "message": f"Erro ao cadastrar nova ocorrência na API (HTTP {ultima_resposta.status_code})."
                    }), ultima_resposta.status_code

        acertos_categoria = _buscar_acertos_categoria(
            api_base_url,
            data.get("vinculo"),
            tipo_de_ocorrencia,
        )

        response_data = {"status": "success", "message": "Dados da ocorrência salvos com sucesso."}
        if ultima_resposta is not None:
            try:
                parsed = ultima_resposta.json()
                if isinstance(parsed, dict):
                    response_data = parsed
            except Exception:
                pass

        if acertos_categoria is not None:
            response_data["acertos_categoria"] = acertos_categoria

        return jsonify(response_data), 200

    except Exception as e:
        logging.error(f"Erro em gefop_editar_ocorrencia: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao editar ocorrência de acerto GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_excluir_ocorrencia", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_excluir_ocorrencia():
    data = request.get_json() or {}
    api_base_url = os.getenv('API_BASE_URL')
    usuario_id = (session.get("usuario") or {}).get("id") or (session.get("servidor") or {}).get("id")

    acerto_ids = data.get("acerto_ids") or []
    vinculo = data.get("vinculo")

    if not acerto_ids and not vinculo:
        return jsonify({
            "status": "error",
            "message": "Informe os IDs ou o vínculo da ocorrência para exclusão."
        }), 400

    payload_api = {
        **data,
        "usuario_id": usuario_id,
    }

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/gefop_excluir_ocorrencia_api",
            json=payload_api
        )

        if response.ok:
            return jsonify(response.json()), response.status_code

        try:
            return jsonify(response.json()), response.status_code
        except Exception:
            return jsonify({
                "status": "error",
                "message": f"Erro ao excluir ocorrência na API (HTTP {response.status_code})."
            }), response.status_code

    except Exception as e:
        logging.error(f"Erro em gefop_excluir_ocorrencia: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao excluir ocorrência de acerto GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

def _is_lancado_rhnet(oc):
    """Retorna True se a ocorrência já possui status 'lançado_rhnet'."""
    if not isinstance(oc, dict):
        return False
    st = str((oc.get("detalhes") or {}).get("status") or oc.get("status") or "cadastrado").strip().lower()
    return st in ("lançado_rhnet", "lancado_rhnet")


def _marcar_acertos_como_lancados_rhnet(api_base_url, vinculo, categoria, referencia, acertos_categoria, usuario_id):
    """Atualiza detalhes.status para 'lançado_rhnet' nas ocorrências da categoria via API."""
    if not acertos_categoria:
        return None

    for ac in acertos_categoria:
        det = dict(ac.get("detalhes") or {})
        det["status"] = "lançado_rhnet"
        cod = str(ac.get("codigo_de_ocorrencia") or det.get("codigo_de_ocorrencia") or "").strip()
        if cod:
            det["codigo_de_ocorrencia"] = cod
        rub_id = det.get("rubrica_id") or det.get("rubrica")
        if rub_id:
            det["rubrica_id"] = str(rub_id)

        ac_id = ac.get("id")
        acerto_ids = [ac_id] if ac_id else []

        reg = {
            "referencia": ac.get("referencia") or referencia,
            "vinculo": vinculo,
            "rubrica_id": str(rub_id) if rub_id else None,
            "codigo_ocorrencia": cod,
            "tipo_de_ocorrencia": categoria,
            "usuario_id": usuario_id,
            "detalhes": det,
        }
        if ac_id:
            reg["id"] = ac_id
            reg["acerto_id"] = ac_id

        rub_item = {
            "id": ac_id,
            "acerto_id": ac_id,
            "rubrica_id": str(rub_id) if rub_id else None,
            "codigo_de_ocorrencia": cod,
            "rubrica_codigo": cod,
            "detalhes": det,
            "dados_ocorrencia": det,
        }

        payload_edit = {
            "id": ac_id,
            "acerto_id": ac_id,
            "referencia": ac.get("referencia") or referencia,
            "vinculo": vinculo,
            "tipo_de_ocorrencia": categoria,
            "categoria": categoria,
            "usuario_id": usuario_id,
            "acerto_ids": acerto_ids,
            "rubricas": [rub_item],
            "registros": [reg],
        }

        try:
            requests_session.post(
                f"{api_base_url}/api/sistema_de_cadastro_de_processos/gefop_editar_ocorrencia_api",
                json=payload_edit,
            )
        except Exception as e:
            logging.warning("Não foi possível marcar acerto %s como lançado_rhnet para vínculo %s: %s", ac_id, vinculo, e)

    return _buscar_acertos_categoria(api_base_url, vinculo, categoria)


def _atualizar_status_tarefa_lancado_rhnet(api_base_url, vinculo, superintendente_id):
    """
    Verifica se todas as ocorrências cadastradas do vínculo estão com status 'lançado_rhnet'.
    Caso positivo, atualiza o status do processo na tabela superintendente para 'lancado_rhnet'
    via verificar_status_tarefa (mesmo fluxo do Analisar Acerto).
    """
    if not superintendente_id or not vinculo:
        return False

    try:
        resp_oc = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_acertos_api",
            json={"vinculo": vinculo},
        )
        if not resp_oc.ok:
            return False

        oc_json = resp_oc.json()
        itens_oc = oc_json.get("data", []) if isinstance(oc_json, dict) else oc_json
        mapa = {}
        if isinstance(itens_oc, list):
            for item in itens_oc:
                _adicionar_item_mapa_acertos(mapa, item, vinculo_padrao=vinculo)

        mapa_vinc = mapa.get(str(vinculo), {})
        todas_ocorrencias = []
        for lista_cat in mapa_vinc.values():
            todas_ocorrencias.extend(lista_cat)

        if not todas_ocorrencias:
            return False

        tem_pendente = any(not _is_lancado_rhnet(oc) for oc in todas_ocorrencias)
        if tem_pendente:
            return False

        resp_status = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_status_tarefa",
            json={
                "superintendente_id": superintendente_id,
                "tipo_status": "lancado_rhnet",
            },
        )
        return resp_status.ok
    except Exception as e:
        logging.warning(
            "Não foi possível atualizar status da tarefa para lancado_rhnet (superintendente_id=%s): %s",
            superintendente_id,
            e,
        )
        return False


@ajustar_lp_blueprint.route("/gefop_lancar_acerto", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_lancar_acerto():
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
        status = ["calculado", "lancado_rhnet"]

    status_api = [s for s in status if s in ("calculado", "lancado_rhnet", "novos")]
    if not status_api:
        status_api = ["calculado", "lancado_rhnet"]

    page_size = 10
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "status": status_api,
        "page": 1,
        "page_size": 1000,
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
                processos_calculados = [
                    p for p in response_data.get('data', [])
                    if p.get('status') in ('calculado', 'lancado_rhnet', 'lançado_rhnet')
                ]
                # Consulta ler_acertos_api pelo vínculo e mantém apenas processos com ocorrências 'cadastrado' ou 'lançado_rhnet'
                acertos_por_vinculo = {}
                processos_com_acertos = []
                status_validos = {"cadastrado", "lançado_rhnet", "lancado_rhnet"}

                for p in processos_calculados:
                    vinc = p.get("vinculo")
                    if vinc is None:
                        continue

                    chave_vinc = str(vinc)
                    if chave_vinc not in acertos_por_vinculo:
                        acertos_por_vinculo[chave_vinc] = {}
                        try:
                            resp_oc = requests_session.post(
                                f"{api_base_url}/api/sistema_de_cadastro_de_processos/ler_acertos_api",
                                json={"vinculo": vinc}
                            )
                            if resp_oc.ok:
                                oc_json = resp_oc.json()
                                itens_oc = oc_json.get("data", []) if isinstance(oc_json, dict) else oc_json
                                if isinstance(itens_oc, list):
                                    for item in itens_oc:
                                        _adicionar_item_mapa_acertos(acertos_por_vinculo, item, vinculo_padrao=vinc)
                        except Exception as oc_err:
                            logging.warning(f"Não foi possível consultar ler_acertos_api para vínculo {vinc}: {oc_err}")

                    mapa_vinc = acertos_por_vinculo.get(chave_vinc, {})
                    acertos_filtrados = {}
                    todas_ocorrencias = []

                    for cat, lista_cat in mapa_vinc.items():
                        filtradas = [
                            oc for oc in lista_cat
                            if str((oc.get("detalhes") or {}).get("status") or oc.get("status") or "cadastrado").lower() in status_validos
                        ]
                        if filtradas:
                            acertos_filtrados[cat] = filtradas
                            todas_ocorrencias.extend(filtradas)

                    # Exibe apenas processos que possuem ao menos uma ocorrência (cadastrado ou lançado_rhnet)
                    if not todas_ocorrencias:
                        continue

                    tem_pendente = any(not _is_lancado_rhnet(oc) for oc in todas_ocorrencias)
                    p["acertos_cadastrados"] = acertos_filtrados
                    p["status_lancamento"] = "cadastrado" if tem_pendente else "lançado_rhnet"

                    # Se todas as ocorrências do processo já estão com status 'lançado_rhnet',
                    # garante que o status na tabela superintendente seja 'lancado_rhnet'
                    if not tem_pendente and p.get("status") != "lancado_rhnet" and p.get("superintendente_id"):
                        try:
                            resp_st = requests_session.post(
                                f"{api_base_url}/api/sistema_de_cadastro_de_processos/verificar_status_tarefa",
                                json={
                                    "superintendente_id": p.get("superintendente_id"),
                                    "tipo_status": "lancado_rhnet",
                                },
                            )
                            if resp_st.ok:
                                p["status"] = "lancado_rhnet"
                        except Exception as st_err:
                            logging.warning(
                                "Não foi possível sincronizar status lancado_rhnet para superintendente_id=%s: %s",
                                p.get("superintendente_id"),
                                st_err,
                            )

                    processos_com_acertos.append(p)

                total_processos = len(processos_com_acertos)
                paginas_total = max(1, (total_processos + page_size - 1) // page_size)
                if page > paginas_total:
                    page = paginas_total
                inicio = (max(1, page) - 1) * page_size
                lista_processos = processos_com_acertos[inicio:inicio + page_size]

                templates_dict = response_data.get('templates', {})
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
        "sistema_de_cadastro_de_processos/gefop/lancar_acerto/lancar_acerto.html",
        title="Módulo GEFOP - Lançar Acerto",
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

@ajustar_lp_blueprint.route("/gefop_lancar_acerto_individual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_lancar_acerto_individual():
    data = request.get_json() or {}
    api_base_url = os.getenv("API_BASE_URL")
    usuario_id = (session.get("usuario") or {}).get("id") or (session.get("servidor") or {}).get("id")

    processo = data.get("processo")
    superintendente_id = data.get("superintendente_id")
    cpf = data.get("cpf") or data.get("servidor_cpf")
    vinculo = data.get("vinculo")
    tipo_aposentadoria = data.get("tipo_aposentadoria") or data.get("classificacao")
    portaria = data.get("portaria")
    data_publicacao = data.get("data_publicacao")
    referencia = data.get("referencia")
    mes = data.get("mes")
    ano = data.get("ano")
    categoria = data.get("categoria") or data.get("tipo_de_ocorrencia")
    acertos = data.get("acertos")

    if not vinculo or not categoria:
        return jsonify({
            "status": "error",
            "success": False,
            "message": "Vínculo e categoria da ocorrência são obrigatórios."
        }), 400

    try:
        acertos_atuais = _buscar_acertos_categoria(api_base_url, vinculo, categoria)
        if not acertos_atuais and isinstance(acertos, list):
            acertos_atuais = acertos
        acertos_atuais = acertos_atuais or []

        if not acertos_atuais:
            return jsonify({
                "status": "warning",
                "success": False,
                "message": "Nenhuma ocorrência cadastrada nesta categoria para lançar no RHNet."
            }), 200

        acertos_pendentes = [
            oc for oc in acertos_atuais
            if not _is_lancado_rhnet(oc)
        ]

        if not acertos_pendentes:
            return jsonify({
                "status": "warning",
                "success": False,
                "message": "Todas as ocorrências desta coluna já estão com status 'lançado_rhnet'."
            }), 200

        resultado = bot_lancar_acerto_rhnet(
            processo=processo,
            cpf=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_publicacao=data_publicacao,
            mes=mes,
            ano=ano,
            acertos=acertos_pendentes,
        )

        acertos_atualizados = None
        if resultado.get("success"):
            acertos_atualizados = _marcar_acertos_como_lancados_rhnet(
                api_base_url,
                vinculo,
                categoria,
                referencia,
                acertos_atuais,
                usuario_id,
            )
            _atualizar_status_tarefa_lancado_rhnet(api_base_url, vinculo, superintendente_id)

        status_resp = "success" if resultado.get("success") else "error"
        resp_payload = {
            "status": status_resp,
            **resultado,
        }
        if acertos_atualizados is not None:
            resp_payload["acertos_categoria"] = acertos_atualizados
        return jsonify(resp_payload), 200

    except Exception as e:
        logging.error(f"Erro em gefop_lancar_acerto_individual: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao lançar acerto individual GEFOP: {str(e)}")
        return jsonify({"status": "error", "success": False, "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_lancar_acerto_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_lancar_acerto_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    categoria = data.get("categoria") or data.get("tipo_de_ocorrencia")
    selected_ids = data.get("selected_ids", [])

    api_base_url = os.getenv("API_BASE_URL")
    usuario_logado = session["servidor"]["id"]
    usuario_id = (session.get("usuario") or {}).get("id") or usuario_logado

    if categoria not in ("13_salario", "ferias", "devolucao", "bonus"):
        return jsonify({
            "status": "error",
            "message": "Categoria de ocorrência inválida para lançamento em lote."
        }), 400

    try:
        payload = {
            "mes": int(mes) if mes else None,
            "ano": int(ano) if ano else None,
            "query": None,
            "usuario": 0,
            "status": ["calculado"],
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

        ids_str = {str(item) for item in selected_ids if item is not None}
        processos_para_lote = []
        cache_acertos_vinc = {}

        for p in processos_all:
            if p.get("status") != "calculado":
                continue

            if ids_str and (
                str(p.get("superintendente_id")) not in ids_str
                and str(p.get("processo")) not in ids_str
            ):
                continue

            vinc = p.get("vinculo")
            if vinc is None:
                continue

            chave_vinc = str(vinc)
            if chave_vinc not in cache_acertos_vinc:
                cache_acertos_vinc[chave_vinc] = _buscar_acertos_categoria(api_base_url, vinc, categoria) or []

            acertos_cat = cache_acertos_vinc[chave_vinc]
            acertos_pendentes = [
                oc for oc in acertos_cat
                if not _is_lancado_rhnet(oc)
            ]
            if not acertos_pendentes:
                continue

            processos_para_lote.append({
                "processo": p.get("processo"),
                "cpf": p.get("servidor_cpf"),
                "vinculo": vinc,
                "superintendente_id": p.get("superintendente_id"),
                "tipo_aposentadoria": p.get("classificacao"),
                "portaria": p.get("portaria"),
                "data_publicacao": p.get("data_publicacao"),
                "referencia": p.get("referencia"),
                "acertos": acertos_pendentes,
                "acertos_todos": acertos_cat,
            })

        if not processos_para_lote:
            return jsonify({
                "status": "warning",
                "message": "Nenhum processo selecionado possui ocorrência pendente ('cadastrado') nesta coluna."
            })

        resultados = bot_lancar_acerto_rhnet_lote(processos_para_lote, mes, ano)

        if isinstance(resultados, dict) and not resultados.get("success", True):
            return jsonify({
                "status": "error",
                "message": resultados.get("message", "Falha ao executar lote no RHNet.")
            }), 400

        sucessos = 0
        falhas = []
        for idx, r in enumerate(resultados):
            if r.get("success"):
                sucessos += 1
                proc_info = processos_para_lote[idx] if idx < len(processos_para_lote) else None
                if proc_info:
                    _marcar_acertos_como_lancados_rhnet(
                        api_base_url,
                        proc_info.get("vinculo"),
                        categoria,
                        proc_info.get("referencia"),
                        proc_info.get("acertos_todos") or proc_info.get("acertos"),
                        usuario_id,
                    )
                    _atualizar_status_tarefa_lancado_rhnet(
                        api_base_url,
                        proc_info.get("vinculo"),
                        proc_info.get("superintendente_id"),
                    )
            else:
                falhas.append(f"{r.get('processo')} ({r.get('message')})")

        mensagem = f"Lote processado: {sucessos}/{len(resultados)} processo(s) lançado(s) com sucesso no RHNet."
        if falhas:
            return jsonify({
                "status": "warning",
                "message": f"{mensagem} Falhas: {', '.join(falhas)}."
            })
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em gefop_lancar_acerto_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote Lançar Acerto GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500


def _enviar_atualizacao_situacao_pagamento_api(api_base_url, payload_bloqueio):
    """Chama /api/sistema_de_cadastro_de_processos/atualizar_gefop_situacao_pagamento (POST com fallback GET)."""
    url = f"{api_base_url}/api/sistema_de_cadastro_de_processos/atualizar_gefop_situacao_pagamento"
    resp = requests_session.post(url, json=payload_bloqueio)
    if resp.status_code == 405:
        resp = requests_session.get(url, params=payload_bloqueio)
    return resp


@ajustar_lp_blueprint.route("/gefop_verificar_bloqueio_individual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_verificar_bloqueio_individual():
    data = request.get_json() or {}
    api_base_url = os.getenv("API_BASE_URL")

    processo = data.get("processo")
    superintendente_id = data.get("superintendente_id")
    cpf = data.get("cpf") or data.get("servidor_cpf")
    vinculo = data.get("vinculo")
    vinculo_id = data.get("vinculo_id") or vinculo
    mes = data.get("mes")
    ano = data.get("ano")

    if not cpf or not mes or not ano:
        return jsonify({
            "status": "error",
            "success": False,
            "message": "CPF, mês e ano são obrigatórios para verificar bloqueio."
        }), 400

    try:
        resultado = bot_verificar_bloqueio_rhnet(
            processo=processo,
            cpf=cpf,
            vinculo=vinculo,
            superintendente_id=superintendente_id,
            mes=mes,
            ano=ano,
        )

        if not resultado.get("success"):
            return jsonify({
                "status": "error",
                "success": False,
                "message": resultado.get("message", "Erro ao verificar bloqueio no RHNet.")
            }), 200

        if resultado.get("bloqueado"):
            payload_api = {
                "superintendente_id": superintendente_id,
                "processo": processo,
                "vinculo": vinculo,
                "vinculo_id": vinculo_id,
                "cpf": cpf,
                "situacao_pagamento": "Bloqueado",
                "mes": mes,
                "ano": ano,
                "dados_bloqueio": resultado.get("dados_bloqueio"),
            }
            resp_api = _enviar_atualizacao_situacao_pagamento_api(api_base_url, payload_api)
            if not resp_api.ok:
                logging.error(
                    "Erro na API atualizar_gefop_situacao_pagamento para processo %s: %s - %s",
                    processo,
                    resp_api.status_code,
                    resp_api.text,
                )
                return jsonify({
                    "status": "warning",
                    "success": True,
                    "bloqueado": True,
                    "message": f"{resultado.get('message')} Porém houve erro ao gravar na API (HTTP {resp_api.status_code})."
                }), 200

        return jsonify({
            "status": "success",
            "success": True,
            "bloqueado": resultado.get("bloqueado", False),
            "situacao_pagamento": resultado.get("situacao_pagamento"),
            "message": resultado.get("message"),
        }), 200

    except Exception as e:
        logging.error(f"Erro em gefop_verificar_bloqueio_individual: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao verificar bloqueio individual GEFOP: {str(e)}")
        return jsonify({"status": "error", "success": False, "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_verificar_bloqueio_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_verificar_bloqueio_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    selected_ids = data.get("selected_ids", [])

    api_base_url = os.getenv("API_BASE_URL")
    usuario_logado = session["servidor"]["id"]

    if not mes or not ano:
        return jsonify({
            "status": "error",
            "message": "Mês e ano são obrigatórios para verificar bloqueio em lote."
        }), 400

    try:
        payload = {
            "mes": int(mes),
            "ano": int(ano),
            "query": None,
            "usuario": 0,
            "status": ["calculado", "lancado_rhnet"],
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

        processos_all = response.json().get("data", []) or []
        ids_str = {str(item) for item in selected_ids if item is not None}

        processos_para_lote = []
        for p in processos_all:
            if p.get("status") not in ("calculado", "lancado_rhnet", "lançado_rhnet"):
                continue
            if ids_str and (
                str(p.get("superintendente_id")) not in ids_str
                and str(p.get("processo")) not in ids_str
            ):
                continue

            processos_para_lote.append({
                "processo": p.get("processo"),
                "cpf": p.get("servidor_cpf") or p.get("cpf"),
                "vinculo": p.get("vinculo"),
                "vinculo_id": p.get("vinculo_id") or p.get("vinculo"),
                "superintendente_id": p.get("superintendente_id"),
            })

        if not processos_para_lote:
            return jsonify({
                "status": "warning",
                "message": "Nenhum processo selecionado ou disponível nesta referência para verificar bloqueio."
            }), 200

        resultado_lote = bot_verificar_bloqueio_rhnet_lote(processos_para_lote, mes, ano)
        if not resultado_lote.get("success"):
            return jsonify({
                "status": "error",
                "message": resultado_lote.get("message", "Falha ao verificar bloqueio em lote no RHNet.")
            }), 200

        resultados = resultado_lote.get("resultados") or []
        bloqueados = [r for r in resultados if r.get("bloqueado")]
        atualizados_api = 0
        erros_api = []

        for item_bloq in bloqueados:
            payload_api = {
                "superintendente_id": item_bloq.get("superintendente_id"),
                "processo": item_bloq.get("processo"),
                "vinculo": item_bloq.get("vinculo"),
                "vinculo_id": item_bloq.get("vinculo_id"),
                "cpf": item_bloq.get("cpf"),
                "situacao_pagamento": "Bloqueado",
                "mes": mes,
                "ano": ano,
                "dados_bloqueio": item_bloq.get("dados_bloqueio"),
            }
            resp_api = _enviar_atualizacao_situacao_pagamento_api(api_base_url, payload_api)
            if resp_api.ok:
                atualizados_api += 1
            else:
                erros_api.append(str(item_bloq.get("processo") or item_bloq.get("vinculo")))

        total_bloqueados_orgao = resultado_lote.get("total_bloqueados_orgao", 0)
        mensagem = (
            f"Verificação concluída ({len(resultados)} processo(s) verificado(s) contra {total_bloqueados_orgao} bloqueado(s) na planilha): "
            f"{len(bloqueados)} bloqueado(s) encontrado(s), {atualizados_api} atualizado(s) no banco."
        )
        if erros_api:
            return jsonify({
                "status": "warning",
                "message": f"{mensagem} Falha ao gravar na API para: {', '.join(erros_api)}."
            }), 200

        return jsonify({
            "status": "success",
            "message": mensagem,
            "bloqueados_ids": [r.get("superintendente_id") for r in bloqueados],
        }), 200

    except Exception as e:
        logging.error(f"Erro em gefop_verificar_bloqueio_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote Verificar Bloqueio GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

def _obter_mapa_situacao_pagamento_gefop(api_base_url, mes, ano, usuario_logado):
    """
    Busca situacao_pagamento em listar_processos_gefop para cruzar por superintendente_id, processo ou vínculo
    nas rotas que consomem outros endpoints da API (como listar_ocorrencias_normais, listar_ocorrencias_mes_seguinte e dados_licenca_premio).
    """
    mapa = {"por_sup_id": {}, "por_processo": {}, "por_vinculo": {}, "por_cpf": {}}
    try:
        resp = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_processos_gefop",
            json={
                "mes": mes,
                "ano": ano,
                "query": None,
                "usuario": 0,
                "status": ["todos"],
                "page": 1,
                "page_size": 2000,
                "usuario_logado": usuario_logado,
            },
        )
        if resp.ok:
            for item in resp.json().get("data", []) or []:
                sit = item.get("situacao_pagamento")
                if not sit:
                    continue
                if item.get("superintendente_id") is not None:
                    mapa["por_sup_id"][str(item.get("superintendente_id"))] = sit
                if item.get("processo"):
                    mapa["por_processo"][str(item.get("processo")).strip()] = sit
                if item.get("vinculo") is not None:
                    mapa["por_vinculo"][str(item.get("vinculo")).strip()] = sit
                cpf_num = re.sub(r"\D", "", str(item.get("servidor_cpf") or item.get("cpf") or ""))
                if cpf_num:
                    mapa["por_cpf"][cpf_num] = sit
    except Exception as e:
        logging.warning(f"Não foi possível obter mapa de situacao_pagamento: {e}")
    return mapa


def _preencher_situacao_pagamento_item(p, mapa):
    """Preenche p['situacao_pagamento'] usando o mapa de listar_processos_gefop caso ainda não esteja presente."""
    if p.get("situacao_pagamento"):
        return p["situacao_pagamento"]
    sup_id = p.get("superintendente_id")
    proc = str(p.get("processo") or "").strip()
    vinc = str(p.get("vinculo") if p.get("vinculo") is not None else (p.get("matricula") or "")).strip()
    cpf_num = re.sub(r"\D", "", str(p.get("servidor_cpf") or p.get("cpf") or ""))

    sit = (
        (mapa["por_sup_id"].get(str(sup_id)) if sup_id is not None else None)
        or (mapa["por_processo"].get(proc) if proc else None)
        or (mapa["por_vinculo"].get(vinc) if vinc else None)
        or (mapa["por_cpf"].get(cpf_num) if cpf_num else None)
    )
    if sit:
        p["situacao_pagamento"] = sit
    return sit


@ajustar_lp_blueprint.route("/gefop_finalizar_ocorrencia_normal", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_finalizar_ocorrencia_normal():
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

    page_size = 10
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "page": 1,
        "page_size": 1000,
        "usuario_logado": usuario_logado
    }

    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_ocorrencias_normais",
            json=payload
        )

        if response.ok:
            response_data = response.json()
            if response_data.get('status') == 'success':
                dados_brutos = response_data.get('data', []) or []
                mapa_sit = _obter_mapa_situacao_pagamento_gefop(api_base_url, mes, ano, usuario_logado)
                for p in dados_brutos:
                    _preencher_situacao_pagamento_item(p, mapa_sit)
                    cpf_val = p.get("servidor_cpf") or p.get("cpf") or ""
                    nome_val = p.get("servidor_nome") or p.get("nome") or ""
                    tipo_apos = str(p.get("classificacao") or p.get("tipo_aposentadoria") or "").strip()
                    vinculo_val = p.get("vinculo") if p.get("vinculo") is not None else ""
                    cargo_val = p.get("cargo") or ""
                    portaria_val = p.get("portaria") or ""
                    data_pub_val = p.get("data_publicacao") or ""
                    ref_val = p.get("referencia") or ""
                    tipo_ocorr_val = p.get("tipo_de_ocorrencia") or ""
                    identificador_val = p.get("identificador") if p.get("identificador") is not None else ""

                    p["servidor_cpf"] = cpf_val
                    p["cpf"] = cpf_val
                    p["servidor_nome"] = nome_val
                    p["nome"] = nome_val
                    p["vinculo"] = vinculo_val
                    p["cargo"] = cargo_val
                    p["portaria"] = portaria_val
                    p["data_publicacao"] = data_pub_val
                    p["referencia"] = ref_val
                    p["classificacao"] = tipo_apos
                    p["tipo_aposentadoria"] = tipo_apos
                    p["tipo_de_ocorrencia"] = tipo_ocorr_val
                    p["identificador"] = identificador_val

                    # Para aposentadoria Voluntária, Data Fim padrão = data_publicacao - 1 dia; demais ficam em branco
                    data_fim_iso = ""
                    data_fim_br = ""
                    if "volunt" in tipo_apos.lower():
                        data_pub_raw = str(data_pub_val).strip()
                        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
                            try:
                                dt_pub = datetime.strptime(data_pub_raw, fmt).date()
                                dt_fim = dt_pub - timedelta(days=1)
                                data_fim_iso = dt_fim.strftime("%Y-%m-%d")
                                data_fim_br = dt_fim.strftime("%d/%m/%Y")
                                break
                            except ValueError:
                                continue
                    p["data_fim_iso"] = data_fim_iso
                    p["data_fim"] = data_fim_br
                    p["proc_payload"] = {
                        "superintendente_id": p.get("superintendente_id"),
                        "ocorrencia_id": p.get("ocorrencia_id"),
                        "identificador": identificador_val,
                        "processo": p.get("processo") or "",
                        "servidor_nome": nome_val,
                        "servidor_cpf": cpf_val,
                        "cpf": cpf_val,
                        "vinculo": vinculo_val,
                        "classificacao": tipo_apos,
                        "tipo_aposentadoria": tipo_apos,
                        "portaria": portaria_val,
                        "data_publicacao": data_pub_val,
                        "referencia": ref_val,
                        "tipo_de_ocorrencia": tipo_ocorr_val,
                    }

                total_processos = len(dados_brutos)
                paginas_total = max(1, (total_processos + page_size - 1) // page_size)
                if page > paginas_total:
                    page = paginas_total
                inicio = (max(1, page) - 1) * page_size
                lista_processos = dados_brutos[inicio:inicio + page_size]

                templates_dict = response_data.get('templates', {})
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
        logging.error(f"Erro em gefop_finalizar_ocorrencia_normal: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/finalizar_ocorrencias/finalizar_ocorrencias.html",
        title="Módulo GEFOP - Finalizar Ocorrências",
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

@ajustar_lp_blueprint.route("/gefop_executar_finalizar_ocorrencia_individual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_executar_finalizar_ocorrencia_individual():
    data = request.get_json() or {}

    processo = data.get("processo")
    superintendente_id = data.get("superintendente_id")
    cpf = data.get("cpf") or data.get("servidor_cpf")
    vinculo = data.get("vinculo")
    tipo_aposentadoria = data.get("tipo_aposentadoria") or data.get("classificacao")
    portaria = data.get("portaria")
    data_fim = str(data.get("data_fim") or "").strip()
    identificador = data.get("identificador")
    mes = data.get("mes")
    ano = data.get("ano")

    if not vinculo or not cpf:
        return jsonify({
            "status": "error",
            "success": False,
            "message": "CPF e vínculo são obrigatórios para finalizar a ocorrência."
        }), 400

    if not data_fim:
        return jsonify({
            "status": "warning",
            "success": False,
            "message": "Informe a Data Fim antes de executar o robô."
        }), 200

    try:
        resultado = bot_finalizar_ocorrencia_rhnet(
            processo=processo,
            cpf=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_fim=data_fim,
            mes=mes,
            ano=ano,
            identificador=identificador,
        )

        status_resp = "success" if resultado.get("success") else "error"
        return jsonify({
            "status": status_resp,
            **resultado,
        }), 200

    except Exception as e:
        logging.error(f"Erro em gefop_executar_finalizar_ocorrencia_individual: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao finalizar ocorrência individual GEFOP: {str(e)}")
        return jsonify({"status": "error", "success": False, "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_executar_finalizar_ocorrencia_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_executar_finalizar_ocorrencia_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    itens = data.get("itens") or []

    if not itens:
        return jsonify({
            "status": "warning",
            "message": "Nenhum processo apto para finalizar em lote."
        }), 200

    sem_data_fim = [
        str(item.get("processo") or item.get("vinculo") or "-")
        for item in itens
        if not str(item.get("data_fim") or "").strip()
    ]
    if sem_data_fim:
        return jsonify({
            "status": "warning",
            "message": f"Informe a Data Fim para todos os processos antes de executar o lote. Pendente(s): {', '.join(sem_data_fim)}."
        }), 200

    try:
        processos_para_lote = [
            {
                "superintendente_id": item.get("superintendente_id"),
                "processo": item.get("processo"),
                "cpf": item.get("cpf") or item.get("servidor_cpf"),
                "vinculo": item.get("vinculo"),
                "tipo_aposentadoria": item.get("tipo_aposentadoria") or item.get("classificacao"),
                "portaria": item.get("portaria"),
                "data_fim": str(item.get("data_fim") or "").strip(),
                "identificador": item.get("identificador"),
            }
            for item in itens
        ]

        resultados = bot_finalizar_ocorrencia_rhnet_lote(processos_para_lote, mes, ano)

        if isinstance(resultados, dict) and not resultados.get("success", True):
            return jsonify({
                "status": "error",
                "message": resultados.get("message", "Falha ao executar lote no RHNet.")
            }), 400

        sucessos = 0
        falhas = []
        for r in resultados:
            if r.get("success"):
                sucessos += 1
            else:
                falhas.append(f"{r.get('processo')} ({r.get('message')})")

        mensagem = f"Lote processado: {sucessos}/{len(resultados)} processo(s) finalizado(s) com sucesso no RHNet."
        if falhas:
            return jsonify({
                "status": "warning",
                "message": f"{mensagem} Falhas: {', '.join(falhas)}."
            })
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em gefop_executar_finalizar_ocorrencia_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote Finalizar Ocorrência GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@ajustar_lp_blueprint.route("/gefop_finalizar_ocorrencia_mes_seguinte", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_finalizar_ocorrencia_mes_seguinte():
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

    page_size = 10
    payload = {
        "mes": mes,
        "ano": ano,
        "query": query,
        "usuario": usuario,
        "page": 1,
        "page_size": 1000,
        "usuario_logado": usuario_logado
    }

    lista_processos = []
    templates_dict = {}
    paginas_total = 1
    total_processos = 0
    usuarios_lista = []

    try:
        response = requests_session.post(
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/listar_ocorrencias_mes_seguinte",
            json=payload
        )

        if response.ok:
            response_data = response.json()
            if response_data.get('status') == 'success':
                dados_brutos = response_data.get('data', []) or []
                mapa_sit = _obter_mapa_situacao_pagamento_gefop(api_base_url, mes, ano, usuario_logado)
                for p in dados_brutos:
                    _preencher_situacao_pagamento_item(p, mapa_sit)
                    cpf_val = p.get("servidor_cpf") or p.get("cpf") or ""
                    nome_val = p.get("servidor_nome") or p.get("nome") or ""
                    tipo_apos = str(p.get("classificacao") or p.get("tipo_aposentadoria") or "").strip()
                    vinculo_val = p.get("vinculo") if p.get("vinculo") is not None else ""
                    cargo_val = p.get("cargo") or ""
                    portaria_val = p.get("portaria") or ""
                    data_pub_val = p.get("data_publicacao") or ""
                    ref_val = p.get("referencia") or f"{mes:02d}/{ano}"
                    tipo_ocorr_val = p.get("tipo_de_ocorrencia") or ""
                    identificador_val = p.get("identificador") if p.get("identificador") is not None else ""

                    p["servidor_cpf"] = cpf_val
                    p["cpf"] = cpf_val
                    p["servidor_nome"] = nome_val
                    p["nome"] = nome_val
                    p["vinculo"] = vinculo_val
                    p["cargo"] = cargo_val
                    p["portaria"] = portaria_val
                    p["data_publicacao"] = data_pub_val
                    p["referencia"] = ref_val
                    p["classificacao"] = tipo_apos
                    p["tipo_aposentadoria"] = tipo_apos
                    p["tipo_de_ocorrencia"] = tipo_ocorr_val
                    p["identificador"] = identificador_val

                    # Data Fim padrão = último dia do mês da respectiva referência
                    ref_mes = mes
                    ref_ano = ano
                    m_ref = re.search(r"(\d{1,2})\s*/\s*(\d{4})", str(ref_val))
                    if m_ref:
                        try:
                            ref_mes = int(m_ref.group(1))
                            ref_ano = int(m_ref.group(2))
                        except ValueError:
                            pass
                    if not (1 <= ref_mes <= 12):
                        ref_mes = mes_padrao
                    ultimo_dia = calendar.monthrange(ref_ano, ref_mes)[1]
                    data_fim_iso = f"{ref_ano:04d}-{ref_mes:02d}-{ultimo_dia:02d}"
                    data_fim_br = f"{ultimo_dia:02d}/{ref_mes:02d}/{ref_ano:04d}"

                    p["data_fim_iso"] = data_fim_iso
                    p["data_fim"] = data_fim_br
                    p["proc_payload"] = {
                        "superintendente_id": p.get("superintendente_id"),
                        "ocorrencia_id": p.get("ocorrencia_id"),
                        "identificador": identificador_val,
                        "processo": p.get("processo") or "",
                        "servidor_nome": nome_val,
                        "servidor_cpf": cpf_val,
                        "cpf": cpf_val,
                        "vinculo": vinculo_val,
                        "classificacao": tipo_apos,
                        "tipo_aposentadoria": tipo_apos,
                        "portaria": portaria_val,
                        "data_publicacao": data_pub_val,
                        "referencia": ref_val,
                        "tipo_de_ocorrencia": tipo_ocorr_val,
                    }

                total_processos = len(dados_brutos)
                paginas_total = max(1, (total_processos + page_size - 1) // page_size)
                if page > paginas_total:
                    page = paginas_total
                inicio = (max(1, page) - 1) * page_size
                lista_processos = dados_brutos[inicio:inicio + page_size]

                templates_dict = response_data.get('templates', {})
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
        logging.error(f"Erro em gefop_finalizar_ocorrencia_mes_seguinte: {e}\n{traceback.format_exc()}")
        flash(f"Erro de conexão com a API: {str(e)}", "error")
        processos_novos = []
        tem_processo_novo = False

    return render_template(
        "sistema_de_cadastro_de_processos/gefop/finalizar_ocorrencias_mseguinte/finalizar_ocorrencias_mseguinte.html",
        title="Módulo GEFOP - Finalizar Ocorrências (Mês Seguinte)",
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


@ajustar_lp_blueprint.route("/gefop_executar_finalizar_ocorrencia_mes_seguinte_normal", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_executar_finalizar_ocorrencia_mes_seguinte_normal():
    data = request.get_json() or {}

    processo = data.get("processo")
    superintendente_id = data.get("superintendente_id")
    cpf = data.get("cpf") or data.get("servidor_cpf")
    vinculo = data.get("vinculo")
    tipo_aposentadoria = data.get("tipo_aposentadoria") or data.get("classificacao")
    portaria = data.get("portaria")
    data_fim = str(data.get("data_fim") or "").strip()
    identificador = data.get("identificador")
    mes = data.get("mes")
    ano = data.get("ano")

    if not vinculo or not cpf:
        return jsonify({
            "status": "error",
            "success": False,
            "message": "CPF e vínculo são obrigatórios para finalizar a ocorrência."
        }), 400

    if not data_fim:
        return jsonify({
            "status": "warning",
            "success": False,
            "message": "Informe a Data Fim antes de executar o robô."
        }), 200

    try:
        resultado = bot_finalizar_ocorrencia_mseguinte_rhnet(
            processo=processo,
            cpf=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_fim=data_fim,
            mes=mes,
            ano=ano,
            identificador=identificador,
        )

        status_resp = "success" if resultado.get("success") else "error"
        return jsonify({
            "status": status_resp,
            **resultado,
        }), 200

    except Exception as e:
        logging.error(f"Erro em gefop_executar_finalizar_ocorrencia_mes_seguinte_normal: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro ao finalizar ocorrência individual (mês seguinte) GEFOP: {str(e)}")
        return jsonify({"status": "error", "success": False, "message": str(e)}), 500


@ajustar_lp_blueprint.route("/gefop_executar_finalizar_ocorrencia_mes_seguinte_lote", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gefop_executar_finalizar_ocorrencia_mes_seguinte_lote():
    data = request.get_json() or {}
    mes = data.get("mes")
    ano = data.get("ano")
    itens = data.get("itens") or []

    if not itens:
        return jsonify({
            "status": "warning",
            "message": "Nenhum processo apto para finalizar em lote."
        }), 200

    sem_data_fim = [
        str(item.get("processo") or item.get("vinculo") or "-")
        for item in itens
        if not str(item.get("data_fim") or "").strip()
    ]
    if sem_data_fim:
        return jsonify({
            "status": "warning",
            "message": f"Informe a Data Fim para todos os processos antes de executar o lote. Pendente(s): {', '.join(sem_data_fim)}."
        }), 200

    try:
        processos_para_lote = [
            {
                "superintendente_id": item.get("superintendente_id"),
                "processo": item.get("processo"),
                "cpf": item.get("cpf") or item.get("servidor_cpf"),
                "vinculo": item.get("vinculo"),
                "tipo_aposentadoria": item.get("tipo_aposentadoria") or item.get("classificacao"),
                "portaria": item.get("portaria"),
                "data_fim": str(item.get("data_fim") or "").strip(),
                "identificador": item.get("identificador"),
            }
            for item in itens
        ]

        resultados = bot_finalizar_ocorrencia_mseguinte_rhnet_lote(processos_para_lote, mes, ano)

        if isinstance(resultados, dict) and not resultados.get("success", True):
            return jsonify({
                "status": "error",
                "message": resultados.get("message", "Falha ao executar lote no RHNet.")
            }), 400

        sucessos = 0
        falhas = []
        for r in resultados:
            if r.get("success"):
                sucessos += 1
            else:
                falhas.append(f"{r.get('processo')} ({r.get('message')})")

        mensagem = f"Lote processado: {sucessos}/{len(resultados)} processo(s) finalizado(s) com sucesso no RHNet."
        if falhas:
            return jsonify({
                "status": "warning",
                "message": f"{mensagem} Falhas: {', '.join(falhas)}."
            })
        return jsonify({"status": "success", "message": mensagem})

    except Exception as e:
        logging.error(f"Erro em gefop_executar_finalizar_ocorrencia_mes_seguinte_lote: {e}\n{traceback.format_exc()}")
        registrar_log("error", f"Erro no lote Finalizar Ocorrência (Mês Seguinte) GEFOP: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
