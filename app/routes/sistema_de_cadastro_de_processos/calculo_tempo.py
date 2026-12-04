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
from app.config.db import db
from app.models.sistema_de_documentos_sei.ParametroSistema import ParametroSistema
from app.models.sistema_de_cadastro_de_processos.RegistroInteressados import RegistroInteressados
from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev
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
from app.services.sistema_de_cadastro_de_processos.suap.geral import *
from app.utils.acessos_utils import save_user_data
from app.services.sistema_de_cadastro_de_processos.suap.lote import executar_lote
from app.services.sistema_de_cadastro_de_processos.gefop.etapa_final import finalizar_vinculo_rhnet
from app.services.sistema_de_cadastro_de_processos.gefop.lote_finalizar import executar_lote_finalizar
from app.services.sistema_de_cadastro_de_processos.suap.retificados.geral_retificado import gerar_docs_retificados
from app.services.sistema_de_cadastro_de_processos.suap.retificados.lote_retificado import executar_lote_retificados
from app.services.sistema_de_documentos_sei.sgdp.processos_sei_sgdp import listar_processos_por_unidade_e_atribuicao_sgdp

calculo_tempo_blueprint = Blueprint(
	"sistema_de_cadastro_de_processos_calculo_tempo",
	__name__,
)

@calculo_tempo_blueprint.route("/calculo_tempo/<processo>/<int:vinculo_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_calculo_tempo(processo, vinculo_id):
    servidor = {}
    hist_raw = {"remunerados": [], "sem_remuneracao": [], "averbacoes": []}
    historico_salvo = None
    
    if vinculo_id > 0:
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
                json={"vinculo_id": vinculo_id, "processo": processo},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json() or {}
                servidor = data.get("servidor") or {}
                
                if "evolucao_funcional" not in servidor:
                    servidor["evolucao_funcional"] = []

                historico = data.get("historico") or {}
                if isinstance(historico, dict):
                    hist_raw = historico
                
                # Se for primeira análise, retorna None/Null. Se já foi analisado, traz o JSON salvo.
                historico_salvo = data.get("historico_json_salvo")
            else:
                print(f"Erro na rota portal: resposta {response.status_code}")
        except Exception as e:
            logging.error(f"Erro em portal_calculo_tempo: {e}\n{traceback.format_exc()}")

    return render_template(
        "sistema_de_cadastro_de_processos/calculo_tempo/calculo_tempo.html",
        hide_btn_voltar=True,
        servidor=servidor,
        hist_raw=hist_raw,
        historico=hist_raw,
        historico_json=json.dumps(historico_salvo) if historico_salvo else 'null',
        processo=processo,
        vinculo_id=vinculo_id,
    )

@calculo_tempo_blueprint.route("/salvar_historico", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def salvar_historico_portal():
    try:
        dados = request.get_json()
        usuario_id = session["usuario"]["id"]
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/salvar_historico",
            json={**dados, "usuario_id": usuario_id}
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em salvar_historico_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@calculo_tempo_blueprint.route("/get_evolucao_funcional", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def portal_get_evolucao_funcional():
    try:
        data = request.get_json() or {}
        vinculo_id = data.get('vinculo_id')

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_evolucao_funcional",
            json={"vinculo_id": vinculo_id}
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em portal_get_evolucao_funcional: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

@calculo_tempo_blueprint.route("/get_dados_calculo_tempo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_dados_calculo_tempo_portal():
    try:
        dados = request.get_json()
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
            json=dados
        )
        return jsonify(response.json()), response.status_code
    except Exception as e:
        logging.error(f"Erro em get_dados_calculo_tempo_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

ELEMENTOS_ASSINATURA_HF = (
    ("historicoFuncionalSupervisora", "Elisangela Silva Moreira", "Supervisora de Aposentadoria"),
    ("historicoFuncionalGerente", "Jaqueline Batista Lago", "Gerente de Direitos e Vantagens"),
    ("historicoFuncionalSuperintendente", "Hudson Amarau de Oliveira", "Superintendente de Gestão e Desenvolvimento de Pessoas"),
)


def _carregar_assinaturas_historico_funcional() -> list:
    """Lê os nomes/cargos de assinatura do Histórico Funcional na tabela SGDP_PARAMETRO_SISTEMA."""
    chaves = [item[0] for item in ELEMENTOS_ASSINATURA_HF]
    valores_db = {}
    try:
        registros = (
            db.session.query(ParametroSistema)
            .filter(ParametroSistema.elemento.in_(chaves))
            .order_by(ParametroSistema.id.asc())
            .all()
        )
        for reg in registros:
            el = str(reg.elemento or "").strip()
            val = str(reg.valor).strip() if reg.valor is not None else ""
            if el:
                valores_db[el] = val
    except Exception as e:
        logging.error(f"Erro ao carregar assinaturas HF de ParametroSistema: {e}")

    resultado = []
    for elemento, nome_padrao, cargo_padrao in ELEMENTOS_ASSINATURA_HF:
        bruto = valores_db.get(elemento, "")
        if bruto:
            linhas = [ln.strip() for ln in bruto.splitlines() if ln.strip()]
            nome_val = linhas[0] if linhas else nome_padrao
            cargo_val = linhas[1] if len(linhas) > 1 else cargo_padrao
        else:
            nome_val = nome_padrao
            cargo_val = cargo_padrao
        resultado.append({
            "elemento": elemento,
            "nome": nome_val,
            "cargo": cargo_val,
        })
    return resultado


def _salvar_assinaturas_historico_funcional(dados: dict, usuario_id=None) -> list:
    """Salva/atualiza os 3 parâmetros de assinatura do Histórico Funcional em SGDP_PARAMETRO_SISTEMA."""
    chaves_validas = {item[0] for item in ELEMENTOS_ASSINATURA_HF}
    try:
        for elemento in chaves_validas:
            if elemento not in dados or dados[elemento] is None:
                continue
            valor_str = str(dados[elemento]).strip()
            registro = (
                db.session.query(ParametroSistema)
                .filter(ParametroSistema.elemento == elemento)
                .order_by(ParametroSistema.id.desc())
                .first()
            )
            if registro:
                registro.valor = valor_str
                if usuario_id:
                    registro.usuario_id = usuario_id
                registro.atualizado_em = datetime.now()
            else:
                db.session.add(ParametroSistema(
                    elemento=elemento,
                    valor=valor_str,
                    usuario_id=usuario_id,
                ))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Erro ao salvar assinaturas HF em ParametroSistema: {e}")
        raise
    return _carregar_assinaturas_historico_funcional()


def _buscar_tipo_aposentadoria_processo(processo: str, vinculo_id: int) -> str:
    """
    Busca o tipo de aposentadoria (Voluntária, Compulsória, Incapacidade, Invalidez, Judicial,
    Abono de Permanência) a partir de RegistroInteressados, com fallback em ProcessosGoiasprev.
    """
    proc_limpo = str(processo or "").strip()
    proc_valido = bool(proc_limpo and proc_limpo.upper() != "GERAL")

    try:
        # 1. RegistroInteressados (processo + vinculo_id)
        if proc_valido and vinculo_id:
            reg = (
                db.session.query(RegistroInteressados)
                .filter(
                    RegistroInteressados.processo == proc_limpo,
                    RegistroInteressados.vinculo_id == vinculo_id,
                )
                .order_by(RegistroInteressados.id.desc())
                .first()
            )
            if reg and (reg.tipo_aposentadoria or "").strip():
                return str(reg.tipo_aposentadoria).strip()

        # 2. RegistroInteressados (somente processo)
        if proc_valido:
            reg = (
                db.session.query(RegistroInteressados)
                .filter(RegistroInteressados.processo == proc_limpo)
                .order_by(RegistroInteressados.id.desc())
                .first()
            )
            if reg and (reg.tipo_aposentadoria or "").strip():
                return str(reg.tipo_aposentadoria).strip()

        # 3. RegistroInteressados (somente vinculo_id)
        if vinculo_id:
            reg = (
                db.session.query(RegistroInteressados)
                .filter(RegistroInteressados.vinculo_id == vinculo_id)
                .order_by(RegistroInteressados.id.desc())
                .first()
            )
            if reg and (reg.tipo_aposentadoria or "").strip():
                return str(reg.tipo_aposentadoria).strip()

        # 4. Fallback: ProcessosGoiasprev.classficacao
        filtros_gp = []
        if proc_valido and vinculo_id:
            filtros_gp.append((ProcessosGoiasprev.processo == proc_limpo, ProcessosGoiasprev.vinculo_id == vinculo_id))
        if proc_valido:
            filtros_gp.append((ProcessosGoiasprev.processo == proc_limpo,))
        if vinculo_id:
            filtros_gp.append((ProcessosGoiasprev.vinculo_id == vinculo_id,))

        for conds in filtros_gp:
            gp = (
                db.session.query(ProcessosGoiasprev)
                .filter(*conds)
                .order_by(ProcessosGoiasprev.id.desc())
                .first()
            )
            val_gp = str(gp.classficacao or "").strip() if gp else ""
            if val_gp and val_gp.lower() != "a inserir":
                return val_gp
    except Exception as e:
        logging.warning(f"Erro ao buscar tipo_aposentadoria (proc={processo}, vinc={vinculo_id}): {e}")

    return ""


@calculo_tempo_blueprint.route("/historico_funcional/<processo>/<int:vinculo_id>")
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def historico_funcional(processo, vinculo_id):
    servidor = {}
    historico_salvo = {}
    hist_raw = {"remunerados": [], "sem_remuneracao": [], "averbacoes": []}
    
    if vinculo_id > 0:
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
                json={"vinculo_id": vinculo_id, "processo": processo},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json() or {}
                servidor = data.get("servidor") or {}
                if "evolucao_funcional" not in servidor:
                    servidor["evolucao_funcional"] = []

                historico_bruto = data.get("historico") or {}
                if isinstance(historico_bruto, dict):
                    hist_raw = historico_bruto

                salvo = data.get("historico_json_salvo")
                if isinstance(salvo, dict):
                    historico_salvo = salvo
                elif isinstance(historico_bruto, dict) and isinstance(historico_bruto.get("dados"), dict):
                    historico_salvo = historico_bruto.get("dados") or {}
        except Exception as e:
            logging.error(f"Erro em historico_funcional: {e}\n{traceback.format_exc()}")

        # Busca Evolução Funcional automática do RHNet (Seção II)
        if not servidor.get("evolucao_funcional"):
            try:
                resp_ev = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_evolucao_funcional",
                    json={"vinculo_id": vinculo_id},
                    timeout=10,
                )
                if resp_ev.status_code == 200:
                    data_ev = resp_ev.json() or {}
                    if isinstance(data_ev.get("evolucao"), list):
                        servidor["evolucao_funcional"] = data_ev["evolucao"]
            except Exception as e_ev:
                logging.warning(f"Erro ao buscar evolucao_funcional: {e_ev}")

    usuario_nome = (session.get("usuario") or {}).get("nome", "")
    assinaturas_padrao = _carregar_assinaturas_historico_funcional()
    tipo_aposentadoria = _buscar_tipo_aposentadoria_processo(processo, vinculo_id)

    return render_template(
        "sistema_de_cadastro_de_processos/historico_funcional/historico_funcional.html",
        hide_btn_voltar=True,
        processo=processo,
        vinculo_id=vinculo_id,
        servidor=servidor,
        hist_raw=hist_raw,
        historico_json=json.dumps(historico_salvo),
        usuario_nome=usuario_nome,
        assinaturas_padrao=assinaturas_padrao,
        tipo_aposentadoria=tipo_aposentadoria,
    )


@calculo_tempo_blueprint.route("/historico_funcional/parametros_assinatura", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def parametros_assinatura_historico_funcional():
    try:
        if request.method == "POST":
            dados = request.get_json(silent=True) or {}
            usuario_id = (session.get("usuario") or {}).get("id")
            assinaturas = _salvar_assinaturas_historico_funcional(dados, usuario_id=usuario_id)
            return jsonify({"status": "success", "message": "Assinaturas padrão atualizadas com sucesso!", "assinaturas": assinaturas}), 200
        return jsonify({"status": "success", "assinaturas": _carregar_assinaturas_historico_funcional()}), 200
    except Exception as e:
        logging.error(f"Erro em parametros_assinatura_historico_funcional: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@calculo_tempo_blueprint.route("/gerar_historico_funcional_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def gerar_historico_funcional_sei_portal():
    try:
        payload = request.get_json() or {}
        acao = payload.get("acao", "preview")
        dados_doc = payload.get("dados") or {}
        processo = payload.get("processo") or ""
        nome_servidor = payload.get("nome_servidor") or ""
        id_unidade = payload.get("id_unidade") or "06631"

        if acao == "enviar_sei":
            resp_dict, status_code = enviar_historico_funcional_sei_service(
                processo=processo,
                nome_servidor=nome_servidor,
                dados=dados_doc,
                id_unidade=id_unidade,
            )
            return jsonify(resp_dict), status_code

        html_doc = gerar_html_historico_funcional_sei(dados_doc)
        return jsonify({"status": "success", "html": html_doc}), 200
    except Exception as e:
        logging.error(f"Erro em gerar_historico_funcional_sei_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500