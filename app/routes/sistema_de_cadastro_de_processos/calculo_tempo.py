# Imports padrões
import logging
import os
import traceback
import requests
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for
from selenium.common.exceptions import TimeoutException, WebDriverException
from datetime import date, datetime
import json
import re
import secrets
import threading
from sqlalchemy import or_

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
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

def _buscar_historico_salvo_api(processo: str, vinculo_id: int) -> dict:
    """Busca via API o JSON mais recente salvo para processo/vinculo para preservar campos entre telas."""
    if not processo or not vinculo_id:
        return {}
    try:
        resp = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/get_dados_calculo_tempo",
            json={"vinculo_id": vinculo_id, "processo": processo},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json() or {}
            salvo = data.get("historico_json_salvo")
            if isinstance(salvo, dict):
                return salvo
    except Exception as e:
        logging.warning(f"Falha ao buscar histórico anterior para merge ({processo}/{vinculo_id}): {e}")
    return {}


@calculo_tempo_blueprint.route("/salvar_historico", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def salvar_historico_portal():
    try:
        dados = request.get_json() or {}
        usuario_id = session["usuario"]["id"]
        origem = dados.pop("_origem_salvamento", None)

        processo = str(dados.get("processo") or "").strip()
        try:
            vinculo_id = int(dados.get("vinculo_id") or 0)
        except (TypeError, ValueError):
            vinculo_id = 0

        existente = _buscar_historico_salvo_api(processo, vinculo_id)
        if existente:
            if origem == "historico_funcional":
                # Salvo pelo Histórico Funcional: preserva dados mais recentes do Cálculo de Tempo
                # (incluindo mes/ano/data_simulacao para atualizar o mesmo registro) e aplica o HF novo.
                dados_finais = {**dados, **existente}
                if processo:
                    dados_finais["processo"] = processo
                if vinculo_id:
                    dados_finais["vinculo_id"] = vinculo_id
                if "evolucao_funcional" in dados:
                    dados_finais["evolucao_funcional"] = dados["evolucao_funcional"]
                if "historico_funcional_doc" in dados:
                    dados_finais["historico_funcional_doc"] = dados["historico_funcional_doc"]
                if dados.get("hf_salvo_em"):
                    dados_finais["hf_salvo_em"] = dados["hf_salvo_em"]
            else:
                # Salvo pelo Cálculo de Tempo: sempre prioriza historico_funcional_doc e evolucao_funcional
                # mais recentes do banco (evita que uma aba antiga do Cálculo sobrescreva edições novas do HF).
                dados_finais = dict(dados)
                if existente.get("historico_funcional_doc"):
                    dados_finais["historico_funcional_doc"] = existente["historico_funcional_doc"]
                if existente.get("evolucao_funcional"):
                    dados_finais["evolucao_funcional"] = existente["evolucao_funcional"]
                if existente.get("hf_salvo_em"):
                    dados_finais["hf_salvo_em"] = existente["hf_salvo_em"]
        else:
            dados_finais = dados

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/salvar_historico",
            json={**dados_finais, "usuario_id": usuario_id},
            timeout=20,
        )
        try:
            resp_json = response.json()
        except Exception:
            logging.error(f"Resposta não-JSON da API em salvar_historico (HTTP {response.status_code}): {response.text[:400]}")
            return jsonify({"status": "error", "message": f"Resposta inválida da API (HTTP {response.status_code})."}), 502

        return jsonify(resp_json), response.status_code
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
    ("historicoFuncionalSupervisora", "historicoFuncionalSupervisoraCargo", "Elisangela Silva Moreira", "Supervisora de Aposentadoria"),
    ("historicoFuncionalGerente", "cargoGEVAN", "Jaqueline Batista Lago", "Gerente de Direitos e Vantagens"),
    ("historicoFuncionalSuperintendente", "cargoSGDP", "Hudson Amarau de Oliveira", "Superintendente de Gestão e Desenvolvimento de Pessoas"),
)


def _montar_lista_assinaturas_hf(valores_db: dict) -> list:
    resultado = []
    for elemento_nome, elemento_cargo, nome_padrao, cargo_padrao in ELEMENTOS_ASSINATURA_HF:
        bruto_nome = str((valores_db or {}).get(elemento_nome) or "").strip()
        bruto_cargo = str((valores_db or {}).get(elemento_cargo) or "").strip()

        if bruto_nome:
            linhas = [ln.strip() for ln in bruto_nome.splitlines() if ln.strip()]
            nome_val = linhas[0] if linhas else nome_padrao
            cargo_linha2 = linhas[1] if len(linhas) > 1 else ""
        else:
            nome_val = nome_padrao
            cargo_linha2 = ""

        cargo_val = bruto_cargo or cargo_linha2 or cargo_padrao
        resultado.append({
            "elemento": elemento_nome,
            "elemento_cargo": elemento_cargo,
            "nome": nome_val,
            "cargo": cargo_val,
        })
    return resultado


_PREPOSICOES_NOME_PTBR = {"da", "das", "de", "do", "dos", "e"}


def _formatar_nome_informante_padrao(nome: str) -> str:
    """Formata nomes em CAIXA ALTA vindos da sessão (ex.: 'MARIA DA SILVA' -> 'Maria da Silva')."""
    s = " ".join(str(nome or "").strip().split())
    if not s:
        return ""
    if s != s.upper():
        return s
    partes = s.lower().split(" ")
    return " ".join(
        p if (idx > 0 and p in _PREPOSICOES_NOME_PTBR) else p.capitalize()
        for idx, p in enumerate(partes)
    )


def _chave_informante_usuario(usuario_id) -> str:
    return f"historicoFuncionalInformante_{usuario_id}"


def _buscar_parametros_sistema_hf_api() -> dict:
    """Lê os parâmetros do sistema (SGDP_PARAMETRO_SISTEMA) via API SGDP."""
    api_base_url = (os.getenv("API_BASE_URL") or "").rstrip("/")
    valores_db = {}
    if api_base_url:
        headers_nocache = {"Cache-Control": "no-cache", "Pragma": "no-cache"}
        rotas_get = (
            f"{api_base_url}/api/sistema_de_documentos_sei/carregar_parametros",
            f"{api_base_url}/api/sistema_de_cadastro_de_processos/historico_funcional/parametros_assinatura",
        )
        for url in rotas_get:
            try:
                resp = requests_session.get(url, headers=headers_nocache, timeout=15)
                if resp.status_code == 404:
                    continue
                if resp.ok:
                    data = resp.json() if resp.content else {}
                    bruto = data.get("parametros") or data.get("data") or data
                    if isinstance(bruto, dict) and not isinstance(data.get("assinaturas"), list):
                        valores_db.update(bruto)
                        break
                    if isinstance(data.get("assinaturas"), list):
                        for item in data["assinaturas"]:
                            el = item.get("elemento")
                            if el and item.get("nome") and not valores_db.get(el):
                                valores_db[el] = item.get("nome")
            except Exception as e:
                logging.error(f"Erro ao carregar parâmetros HF via API ({url}): {e}")
    return valores_db


def _carregar_assinaturas_historico_funcional() -> list:
    """Lê os nomes e cargos de assinatura do Histórico Funcional via API SGDP (SGDP_PARAMETRO_SISTEMA)."""
    return _montar_lista_assinaturas_hf(_buscar_parametros_sistema_hf_api())


def _salvar_assinaturas_historico_funcional(dados: dict, usuario_id=None) -> list:
    """Salva/atualiza os parâmetros de nome/cargo das assinaturas e o Informante padrão do usuário logado via API."""
    chaves_validas = {k for item in ELEMENTOS_ASSINATURA_HF for k in (item[0], item[1])}
    parametros_limpos = {
        elemento: str(dados[elemento]).strip()
        for elemento in chaves_validas
        if elemento in dados and dados[elemento] is not None
    }
    if usuario_id and "informante" in dados and dados["informante"] is not None:
        informante_limpo = re.sub(r"<[^>]+>", "", str(dados["informante"])).strip()
        if informante_limpo:
            parametros_limpos[_chave_informante_usuario(usuario_id)] = informante_limpo

    api_base_url = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not api_base_url:
        raise RuntimeError("API_BASE_URL não configurada ao salvar assinaturas HF.")

    payload_api = {
        "parametros": parametros_limpos,
        "usuario_id": usuario_id,
    }
    rotas_post = (
        f"{api_base_url}/api/sistema_de_documentos_sei/salvar_parametros",
        f"{api_base_url}/api/sistema_de_cadastro_de_processos/historico_funcional/parametros_assinatura",
    )

    ultimo_erro = "Erro ao salvar assinaturas do Histórico Funcional na API."
    for url in rotas_post:
        try:
            resp = requests_session.post(url, json=payload_api, timeout=15)
            if resp.status_code == 404:
                continue
            data = resp.json() if resp.content else {}
            if resp.ok:
                return _carregar_assinaturas_historico_funcional()
            ultimo_erro = data.get("message") or data.get("error") or f"HTTP {resp.status_code}"
        except Exception as e:
            logging.error(f"Erro ao salvar assinaturas HF via API ({url}): {e}")
            ultimo_erro = str(e)

    raise RuntimeError(ultimo_erro)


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


_PREVIEW_HF_CACHE = {}
_PREVIEW_HF_LOCK = threading.Lock()
_JANELA_PREVIEW_HF = None


def _webview_esta_ativo() -> bool:
    """Retorna True somente quando o Portal está rodando dentro do app desktop PyWebView."""
    try:
        import webview
        return bool(getattr(webview, "windows", None))
    except Exception:
        return False


def _salvar_cache_preview_hf(token: str, processo: str, nome_servidor: str, dados_doc: dict, html_doc: str) -> None:
    with _PREVIEW_HF_LOCK:
        _PREVIEW_HF_CACHE[token] = {
            "processo": processo,
            "nome_servidor": nome_servidor,
            "dados": dados_doc,
            "html": html_doc,
            "atualizado_em": datetime.now(),
        }
        if len(_PREVIEW_HF_CACHE) > 50:
            chaves_antigas = sorted(
                _PREVIEW_HF_CACHE.keys(),
                key=lambda k: _PREVIEW_HF_CACHE[k]["atualizado_em"],
            )[:-40]
            for k in chaves_antigas:
                _PREVIEW_HF_CACHE.pop(k, None)


def _proteger_cookies_webview_janela_filha() -> None:
    """
    Evita que o PyWebView (EdgeChromium/WebView2) chame CookieManager.DeleteAllCookies()
    ao abrir uma janela secundária em private_mode=True, o que apagava o cookie de sessão
    Flask da janela principal (deslogando o usuário e quebrando a 2ª pré-visualização).
    """
    try:
        from webview.platforms import edgechromium as _ec

        if getattr(_ec.EdgeChrome, "_hf_cookie_guard", False):
            return

        _orig_on_webview_ready = _ec.EdgeChrome.on_webview_ready

        def _on_webview_ready_sem_limpar_cookies(self, sender, args):
            is_child = getattr(getattr(self, "pywebview_window", None), "uid", "master") != "master"
            if is_child:
                prev = _ec._settings.get("private_mode", True)
                _ec._settings["private_mode"] = False
                try:
                    return _orig_on_webview_ready(self, sender, args)
                finally:
                    _ec._settings["private_mode"] = prev
            return _orig_on_webview_ready(self, sender, args)

        _ec.EdgeChrome.on_webview_ready = _on_webview_ready_sem_limpar_cookies
        _ec.EdgeChrome._hf_cookie_guard = True
    except Exception as e_guard:
        logging.warning(f"Não foi possível aplicar proteção de cookies PyWebView: {e_guard}")


def _abrir_ou_atualizar_janela_preview_webview(url_completa: str, titulo: str) -> bool:
    """
    Abre (maximizada) ou recarrega a janela nativa de pré-visualização no PyWebView.
    Evita window.open('', ...) que fazia o WebView2 acionar o diálogo 'about' da Microsoft Store.
    """
    global _JANELA_PREVIEW_HF
    try:
        import webview
        if not getattr(webview, "windows", None):
            return False

        _proteger_cookies_webview_janela_filha()

        janela_ativa = _JANELA_PREVIEW_HF
        if janela_ativa is not None and janela_ativa in webview.windows:
            try:
                janela_ativa.load_url(url_completa)
                return True
            except Exception as e_load:
                logging.warning(f"Falha ao recarregar janela preview existente, abrindo nova: {e_load}")
                _JANELA_PREVIEW_HF = None

        nova_janela = webview.create_window(
            titulo,
            url=url_completa,
            maximized=True,
            text_select=True,
            confirm_close=False,
        )

        def _limpar_ref_janela():
            global _JANELA_PREVIEW_HF
            if _JANELA_PREVIEW_HF is nova_janela:
                _JANELA_PREVIEW_HF = None

        try:
            nova_janela.events.closed += _limpar_ref_janela
        except Exception:
            pass

        _JANELA_PREVIEW_HF = nova_janela
        return True
    except Exception as e:
        logging.error(f"Erro ao abrir janela nativa PyWebView de pré-visualização: {e}\n{traceback.format_exc()}")
        return False


def _resolver_rotulo_vinculo_cpf(vinculo_id: int, cpf_raw: str = "") -> str:
    """
    Verifica pelo CPF/servidor se existem mais de 1 vínculo ativo.
    - Se houver apenas 1 vínculo ativo -> 'Vínculo'
    - Se houver > 1 vínculos ativos -> ordena por data_inicio crescente (mais antigo primeiro)
      e retorna 'Vínculo 1', 'Vínculo 2', 'Vínculo 3', etc. conforme a posição do vínculo atual.
    """
    try:
        servidor_id = None
        if vinculo_id and vinculo_id > 0:
            vinc_atual = db.session.query(Vinculo).filter(Vinculo.id == vinculo_id).first()
            if vinc_atual:
                servidor_id = vinc_atual.servidor_id

        if not servidor_id and cpf_raw:
            cpf_limpo = str(cpf_raw).strip()
            cpf_digitos = re.sub(r"\D", "", cpf_limpo)
            cpf_fmt = (
                f"{cpf_digitos[:3]}.{cpf_digitos[3:6]}.{cpf_digitos[6:9]}-{cpf_digitos[9:]}"
                if len(cpf_digitos) == 11
                else cpf_limpo
            )
            srv = (
                db.session.query(Servidor)
                .filter(or_(Servidor.cpf == cpf_limpo, Servidor.cpf == cpf_fmt, Servidor.cpf == cpf_digitos))
                .first()
            )
            if srv:
                servidor_id = srv.id

        if not servidor_id:
            return "Vínculo"

        hoje = datetime.now().date()
        ativos = (
            db.session.query(Vinculo)
            .filter(
                Vinculo.servidor_id == servidor_id,
                or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > hoje),
            )
            .all()
        )
        if len(ativos) <= 1:
            return "Vínculo"

        ativos_ordenados = sorted(ativos, key=lambda v: (v.data_inicio or date.max, v.id))
        for idx, v in enumerate(ativos_ordenados, start=1):
            if v.id == vinculo_id:
                return f"Vínculo {idx}"
    except Exception as e:
        logging.warning(f"Erro ao resolver rótulo do vínculo (vinculo_id={vinculo_id}): {e}")

    return "Vínculo"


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

    usuario_id = (session.get("usuario") or {}).get("id")
    valores_param_hf = _buscar_parametros_sistema_hf_api()
    assinaturas_padrao = _montar_lista_assinaturas_hf(valores_param_hf)

    informante_salvo_user = str(
        valores_param_hf.get(_chave_informante_usuario(usuario_id)) or ""
    ).strip() if usuario_id else ""
    nome_sessao = (session.get("servidor") or {}).get("nome") or (session.get("usuario") or {}).get("nome") or ""
    usuario_nome = informante_salvo_user or _formatar_nome_informante_padrao(nome_sessao)
    tipo_aposentadoria = _buscar_tipo_aposentadoria_processo(processo, vinculo_id)
    vinculo_label = _resolver_rotulo_vinculo_cpf(vinculo_id, servidor.get("cpf") or "")
    preview_token = secrets.token_urlsafe(16)
    webview_ativo = _webview_esta_ativo()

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
        vinculo_label=vinculo_label,
        preview_token=preview_token,
        webview_ativo=webview_ativo,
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
        preview_token = (payload.get("preview_token") or "").strip() or secrets.token_urlsafe(16)

        if acao == "enviar_sei":
            resp_dict, status_code = enviar_historico_funcional_sei_service(
                processo=processo,
                nome_servidor=nome_servidor,
                dados=dados_doc,
                id_unidade=id_unidade,
            )
            return jsonify(resp_dict), status_code

        html_doc = gerar_html_historico_funcional_sei(dados_doc)
        _salvar_cache_preview_hf(preview_token, processo, nome_servidor, dados_doc, html_doc)

        preview_url = url_for(
            "sistema_de_cadastro_de_processos_calculo_tempo.visualizar_preview_historico_funcional",
            preview_token=preview_token,
            _external=True,
        )
        preview_url_nocache = f"{preview_url}?t={int(datetime.now().timestamp() * 1000)}"

        janela_nativa_aberta = False
        if acao == "preview" and _webview_esta_ativo():
            titulo_win = f"Pré-Visualização SEI — Histórico Funcional ({processo})"
            janela_nativa_aberta = _abrir_ou_atualizar_janela_preview_webview(preview_url_nocache, titulo_win)

        return jsonify({
            "status": "success",
            "html": html_doc,
            "preview_token": preview_token,
            "preview_url": preview_url_nocache,
            "janela_nativa_aberta": janela_nativa_aberta,
        }), 200
    except Exception as e:
        logging.error(f"Erro em gerar_historico_funcional_sei_portal: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@calculo_tempo_blueprint.route("/historico_funcional/preview/<preview_token>", methods=["GET"])
def visualizar_preview_historico_funcional(preview_token):
    aguardando = request.args.get("aguardando") == "1"
    with _PREVIEW_HF_LOCK:
        item = _PREVIEW_HF_CACHE.get(preview_token)

    if not item:
        return render_template(
            "sistema_de_cadastro_de_processos/historico_funcional/preview_sei.html",
            preview_token=preview_token,
            aguardando=aguardando,
            processo="",
            nome_servidor="",
            html_corpo="",
        )

    return render_template(
        "sistema_de_cadastro_de_processos/historico_funcional/preview_sei.html",
        preview_token=preview_token,
        aguardando=False,
        processo=item.get("processo") or "",
        nome_servidor=item.get("nome_servidor") or "",
        html_corpo=item.get("html") or "",
    )


@calculo_tempo_blueprint.route("/historico_funcional/preview/<preview_token>/enviar_sei", methods=["POST"])
def enviar_preview_historico_funcional_sei(preview_token):
    try:
        with _PREVIEW_HF_LOCK:
            item = _PREVIEW_HF_CACHE.get(preview_token)

        if not item:
            return jsonify({
                "status": "error",
                "message": "Pré-visualização expirada. Clique em 'Pré-visualizar (Janela)' no Histórico Funcional para atualizar.",
            }), 404

        resp_dict, status_code = enviar_historico_funcional_sei_service(
            processo=item.get("processo") or "",
            nome_servidor=item.get("nome_servidor") or "",
            dados=item.get("dados") or {},
        )
        return jsonify(resp_dict), status_code
    except Exception as e:
        logging.error(f"Erro em enviar_preview_historico_funcional_sei: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500


@calculo_tempo_blueprint.route("/get_link_processo_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_link_processo_sei():
    """Proxy: obtém LinkAcesso do processo SEI para abrir diretamente no navegador."""
    dados = request.get_json(silent=True) or {}
    processo = (dados.get("processo") or "").strip()
    if not processo:
        return jsonify({"status": "error", "message": "Número do processo não informado."}), 400
    try:
        resultado = get_link_processo_sei_service(processo)
        if resultado.get("status") == "success" and resultado.get("link"):
            return jsonify({"status": "success", "link": resultado["link"]}), 200
        return jsonify({"status": "error", "message": resultado.get("message") or "Link do processo não encontrado."}), 404
    except Exception as e:
        logging.error(f"Erro em get_link_processo_sei: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro ao recuperar o link do processo no SEI."}), 500


@calculo_tempo_blueprint.route("/get_link_documento_sei", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Aposentadoria", descricao_nivel_minimo="Usuário")
def get_link_documento_sei():
    """Proxy: obtém LinkAcesso de um documento SEI pelo número do documento."""
    dados = request.get_json(silent=True) or {}
    protocolo_documento = (dados.get("protocolo_documento") or dados.get("documento") or "").strip()
    if not protocolo_documento:
        return jsonify({"status": "error", "message": "Número do documento não informado."}), 400
    try:
        resultado = get_link_documento_sei_service(protocolo_documento)
        if resultado.get("status") == "success" and resultado.get("link"):
            return jsonify({"status": "success", "link": resultado["link"]}), 200
        return jsonify({"status": "error", "message": resultado.get("message") or "Link do documento não encontrado."}), 404
    except Exception as e:
        logging.error(f"Erro em get_link_documento_sei: {e}\n{traceback.format_exc()}")
        return jsonify({"status": "error", "message": "Erro ao recuperar o link do documento no SEI."}), 500