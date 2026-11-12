"""
Invalida no SQL Server os ProcessoLP vigentes que o SEI (SUPLIC 12479)
não enxerga — soft-delete (invalidado=True), reverte meses_usufruidos no
RankingLP e registra histórico.

Escopo padrão: data_inicial_gozo no ano 2027 (mesmo filtro do import Access).
Não apaga linha; não mexe no Access.

SIMULACAO = True → flush + rollback (nada commitado).
"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from typing import Literal

from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout
from sqlalchemy import extract, or_

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP

ANO_FILTRO = 2027
ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
ACAO_HISTORICO = "invalidar_sei_inexistente"
MOTIVO = "Processo inexistente ou invisível para SUPLIC (12479) na validação SEI."
SIMULACAO = False

ResultadoSei = Literal["ok", "inexistente", "erro"]


def api_base_url_sei() -> str:
    base = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not base:
        return URL_API_SEI_PRODUCAO
    host = base.lower()
    if "127.0.0.1" in host or "localhost" in host:
        return URL_API_SEI_PRODUCAO
    return base


def autenticar_api() -> None:
    if requests_session.headers.get("Authorization"):
        return
    usuario = os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR")
    senha = os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")
    if not usuario or not senha:
        raise RuntimeError(
            "Defina USUARIO_PORTAL_SGDP_DESENVOLVEDOR e "
            "SENHA_PORTAL_SGDP_DESENVOLVEDOR no .env"
        )
    base = api_base_url_sei()
    response = requests_session.post(
        f"{base}/api/login_api/autenticacao",
        json={"username": usuario, "password": senha},
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT_SEI_SEGUNDOS,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("status") == "error" or not data.get("jwt"):
        raise RuntimeError(data.get("message", "Falha na autenticação da API"))
    requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})
    print(f"Autenticado na API (JWT): {base}")


def _consultar_uma_vez(numero: str) -> ResultadoSei:
    payload = {
        "IdUnidade": ID_UNIDADE_SEI,
        "ProtocoloProcedimento": numero,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "N",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N",
    }
    try:
        resp = requests_session.post(
            f"{api_base_url_sei()}/api/sei_api/consultar_procedimento",
            json=payload,
            timeout=TIMEOUT_SEI_SEGUNDOS,
        )
    except (RequestException, Timeout) as exc:
        print(f"  [sei_erro] {numero}: {exc}", flush=True)
        return "erro"

    try:
        body = resp.json() if resp.content else {}
    except ValueError:
        body = {}

    if resp.status_code in (401, 403):
        print(f"  [sei_erro] {numero}: auth HTTP {resp.status_code}", flush=True)
        return "erro"

    if resp.status_code >= 500:
        tb = str(body.get("traceback") or "") if isinstance(body, dict) else ""
        if "Acesso negado" in tb:
            print(f"  [sei_erro] {numero}: Acesso negado (IP)", flush=True)
            return "erro"
        if isinstance(body, dict) and body.get("status") == "error":
            return "inexistente"
        print(f"  [sei_erro] {numero}: HTTP {resp.status_code}", flush=True)
        return "erro"

    if not isinstance(body, dict) or body.get("status") != "success":
        return "inexistente"

    dados = body.get("data") or {}
    if not isinstance(dados, dict):
        return "inexistente"
    if (
        dados.get("IdProcedimento")
        or dados.get("ProtocoloProcedimento")
        or dados.get("ProcedimentoFormatado")
        or dados.get("LinkAcesso")
    ):
        return "ok"
    return "inexistente"


def consultar_processo_sei(numero: str, cache: dict[str, ResultadoSei]) -> ResultadoSei:
    if numero in cache:
        return cache[numero]
    resultado = _consultar_uma_vez(numero)
    if resultado == "erro":
        resultado = _consultar_uma_vez(numero)
    cache[numero] = resultado
    return resultado


def buscar_candidatos() -> list[ProcessoLP]:
    """Processos vigentes com gozo em ANO_FILTRO (ou data nula + histórico import_access)."""
    com_gozo_ano = (
        db.session.query(ProcessoLP)
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            extract("year", ProcessoLP.data_inicial_gozo) == ANO_FILTRO,
        )
        .order_by(ProcessoLP.id)
        .all()
    )

    ids_ja = {p.id for p in com_gozo_ano}
    # Import com data_inicio só textual às vezes grava gozo nulo — pega via histórico
    via_historico = (
        db.session.query(ProcessoLP)
        .join(ProcessoLpHistorico, ProcessoLpHistorico.processo_lp_id == ProcessoLP.id)
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            ProcessoLpHistorico.acao == "import_access",
            or_(
                ProcessoLP.data_inicial_gozo.is_(None),
                extract("year", ProcessoLP.data_inicial_gozo) != ANO_FILTRO,
            ),
        )
        .order_by(ProcessoLP.id)
        .all()
    )
    extras = [p for p in via_historico if p.id not in ids_ja]
    return list(com_gozo_ano) + extras


def reverter_ranking(processo: ProcessoLP, contadores: dict) -> None:
    if processo.vinculo_id is None:
        contadores["ranking_sem_vinculo"] += 1
        return
    ranking = (
        db.session.query(RankingLP)
        .filter(RankingLP.vinculo_id == processo.vinculo_id)
        .first()
    )
    if ranking is None:
        contadores["ranking_sem_linha"] += 1
        return
    meses = int(processo.qtd_meses_concedido or 0)
    if meses == 0:
        contadores["ranking_delta_zero"] += 1
        return
    atual = int(ranking.meses_usufruidos or 0)
    ranking.meses_usufruidos = max(0, atual - meses)
    contadores["ranking_revertido"] += 1
    contadores["soma_meses_revertidos"] += min(meses, atual)


def invalidar(processo: ProcessoLP, contadores: dict) -> None:
    antes = {
        "invalidado": False,
        "qtd_meses_concedido": processo.qtd_meses_concedido,
        "vinculo_id": processo.vinculo_id,
    }
    reverter_ranking(processo, contadores)
    agora = datetime.now()
    processo.invalidado = True
    processo.data_invalidacao = agora
    processo.motivo_invalidacao = MOTIVO
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=processo.status_id,
            status_id_novo=None,
            dado_anterior=antes,
            dado_novo={
                "invalidado": True,
                "motivo_invalidacao": MOTIVO,
                "data_invalidacao": agora.isoformat(sep=" "),
            },
            processo_lp=processo,
        )
    )
    contadores["invalidados"] += 1


def main() -> None:
    load_dotenv()
    autenticar_api()

    contadores = {
        "candidatos": 0,
        "sei_ok": 0,
        "sei_inexistente": 0,
        "sei_erro": 0,
        "invalidados": 0,
        "ranking_revertido": 0,
        "ranking_sem_vinculo": 0,
        "ranking_sem_linha": 0,
        "ranking_delta_zero": 0,
        "soma_meses_revertidos": 0,
    }
    cache_sei: dict[str, ResultadoSei] = {}

    candidatos = buscar_candidatos()
    contadores["candidatos"] = len(candidatos)
    print(
        f"Candidatos vigentes (gozo {ANO_FILTRO} / import_access): "
        f"{contadores['candidatos']}"
    )
    print(
        f"SEI IdUnidade={ID_UNIDADE_SEI} @ {api_base_url_sei()} | "
        f"SIMULACAO={SIMULACAO}",
        flush=True,
    )

    try:
        for idx, processo in enumerate(candidatos, start=1):
            numero = (processo.processo or "").strip()
            print(f"  [{idx}/{contadores['candidatos']}] id={processo.id} {numero} ...", flush=True)
            if not numero:
                contadores["sei_erro"] += 1
                continue

            resultado = consultar_processo_sei(numero, cache_sei)
            if resultado == "ok":
                contadores["sei_ok"] += 1
                print("      → sei_ok (mantém)", flush=True)
                continue
            if resultado == "erro":
                contadores["sei_erro"] += 1
                print("      → sei_erro (não invalida)", flush=True)
                continue

            contadores["sei_inexistente"] += 1
            invalidar(processo, contadores)
            print("      → sei_inexistente → invalidado + ranking revertido", flush=True)

        if SIMULACAO:
            db.session.rollback()
            print("\nSIMULACAO=True — rollback (nada gravado).")
        else:
            db.session.commit()
            print("\nCommit realizado.")
    except Exception:
        db.session.rollback()
        raise

    print("\n=== Resumo ===")
    for chave, valor in contadores.items():
        print(f"{chave}: {valor}")
    print(f"SIMULACAO: {SIMULACAO}")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
