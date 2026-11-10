"""
Popula ProcessoLP com processos de LP que estão na SUPLIC (SEI) e ainda
não têm linha vigente em SGDP_SISTEMA_LP_PROCESSOS.

Antes do SEI, lê o CSV e grava status 0 onde nao_lp é S ou 1.
Universo = listar_processos na unidade 12479, sem vigente e sem linha
status 0. Filtro LP: ≥2 docs cuja Sigla contém GEMOS e ≥1 CORSET
(GEMORF não entra no aceite). Insert mínimo status 8; não mexe em RankingLP.

SIMULACAO = True → chama SEI; SQL flush + rollback (nada commitado).
Ao final sobrescreve rejeitados_filtro_gemos_corset.csv (só rejeitados_filtro).
"""

from __future__ import annotations

import csv
import os
import re
import sys
import time
from datetime import date, datetime
from typing import Any, Optional

from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

DIR_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROJETO = os.path.abspath(os.path.join(DIR_SCRIPT, "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
DELAY_SEI_SEGUNDOS = 0
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
STATUS_CONCESSAO = 8
STATUS_NAO_LP = 0
ACAO_HISTORICO = "popular_sei_restantes"
ACAO_MARCAR_NAO_LP = "marcar_nao_lp"
MIN_GEMOS = 2
MIN_CORSET = 1
SIMULACAO = False
ARQUIVO_CSV_REJEITADOS = os.path.join(DIR_SCRIPT, "rejeitados_filtro_gemos_corset.csv")
CAMPOS_CSV_REJEITADOS = ("processo", "gemos", "corset", "suplic", "link", "nao_lp")


def api_base_url_sei() -> str:
    """
    Base da API para login + SEI.
    Se API_BASE_URL for localhost, usa produção — SOAP SEI na API local
    da estação responde Acesso negado (IP não cadastrado).
    """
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


def esperar_sei() -> None:
    time.sleep(DELAY_SEI_SEGUNDOS)


def _corpo_resposta(resp) -> dict:
    try:
        body = resp.json() if resp.content else {}
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def post_sei(caminho: str, payload: dict) -> tuple[Optional[dict], Optional[str]]:
    """
    POST autenticado na API SEI. Retorna (body, None) em sucesso de rede,
    ou (None, mensagem) em erro técnico.
    """
    esperar_sei()
    url = f"{api_base_url_sei()}{caminho}"
    try:
        resp = requests_session.post(url, json=payload, timeout=TIMEOUT_SEI_SEGUNDOS)
    except (RequestException, Timeout) as exc:
        return None, str(exc)

    body = _corpo_resposta(resp)
    if resp.status_code in (401, 403):
        return None, f"auth HTTP {resp.status_code}"
    if resp.status_code >= 500:
        tb = str(body.get("traceback") or "")
        if "Acesso negado" in tb:
            return None, "Acesso negado (IP)"
        if body.get("status") == "error":
            return None, str(body.get("message") or f"HTTP {resp.status_code}")
        return None, f"HTTP {resp.status_code}"
    if body.get("status") != "success":
        return None, str(body.get("message") or f"HTTP {resp.status_code}")
    return body, None


def listar_protocolos_suplic() -> list[str]:
    """Lista ProtocoloFormatado atuais na SUPLIC (DataFinal = hoje)."""
    hoje = date.today().strftime("%d/%m/%Y")
    body, erro = post_sei(
        "/api/sei_api/listar_processos",
        {"IdUnidade": ID_UNIDADE_SEI, "DataFinal": hoje},
    )
    if erro:
        raise RuntimeError(f"listar_processos falhou: {erro}")
    dados = body.get("data") if body else None
    if not isinstance(dados, list):
        raise RuntimeError("listar_processos: data não é lista")
    vistos: set[str] = set()
    protocolos: list[str] = []
    for item in dados:
        numero = str(item or "").strip()
        if not numero or numero in vistos:
            continue
        vistos.add(numero)
        protocolos.append(numero)
    return protocolos


def numeros_vigentes() -> set[str]:
    rows = (
        db.session.query(ProcessoLP.processo)
        .filter(ProcessoLP.invalidado == False)  # noqa: E712
        .all()
    )
    return {(r[0] or "").strip() for r in rows if r[0]}


def numeros_status_nao_lp() -> set[str]:
    """Qualquer linha status 0, inclusive invalidada."""
    rows = (
        db.session.query(ProcessoLP.processo)
        .filter(ProcessoLP.status_id == STATUS_NAO_LP)
        .all()
    )
    return {(r[0] or "").strip() for r in rows if r[0]}


def nao_lp_marcado(valor: Any) -> bool:
    """CSV: S ou 1, sem diferenciar maiúsculas. Vazio não marca."""
    return str(valor or "").strip().upper() in {"S", "1"}


def listar_documentos(processo: str) -> tuple[list[str], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/listar_documentos",
        {"IdUnidade": ID_UNIDADE_SEI, "ProtocoloFormatado": processo},
    )
    if erro:
        return [], erro
    dados = body.get("data") if body else None
    if not isinstance(dados, list):
        return [], "listar_documentos: data inválida"
    docs: list[str] = []
    for item in dados:
        numero = str(item or "").strip()
        if numero:
            docs.append(numero)
    return docs, None


def sigla_unidade_documento(protocolo_documento: str) -> tuple[Optional[str], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/consultar_documento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloDocumento": protocolo_documento,
            "SinRetornarAndamentoGeracao": "S",
            "SinRetornarAssinaturas": "N",
            "SinRetornarPublicacao": "N",
            "SinRetornarCampos": "N",
            "SinRetornarBlocos": "N",
        },
    )
    if erro:
        return None, erro
    dados = body.get("data") if body else None
    if not isinstance(dados, dict):
        return None, "consultar_documento: data inválida"
    andamento = dados.get("AndamentoGeracao")
    if not isinstance(andamento, dict):
        return None, None
    unidade = andamento.get("Unidade")
    if not isinstance(unidade, dict):
        return None, None
    sigla = str(unidade.get("Sigla") or "").strip()
    return (sigla or None), None


def processo_passa_filtro_gemos_corset(
    processo: str,
) -> tuple[bool, int, int, int, Optional[str]]:
    """
    True se ≥2 docs com GEMOS na Sigla e ≥1 CORSET. GEMORF não entra no aceite.

    O inteiro gemos devolvido é a coluna do CSV: Sigla contém GEMOS ou GEMORF.
    Early exit ao atingir o aceite (a contagem do CSV fica incompleta; aceito
    não vai para o CSV). Conta também SUPLIC. Qualquer tipo de documento conta.
    """
    docs, erro = listar_documentos(processo)
    if erro:
        return False, 0, 0, 0, erro

    gemos_aceite = 0
    gemos_csv = 0
    corset = 0
    suplic = 0
    for doc in docs:
        sigla, erro_doc = sigla_unidade_documento(doc)
        if erro_doc:
            return False, gemos_csv, corset, suplic, erro_doc
        texto = (sigla or "").upper()
        if "GEMOS" in texto or "GEMORF" in texto:
            gemos_csv += 1
        if "GEMOS" in texto:
            gemos_aceite += 1
        if "CORSET" in texto:
            corset += 1
        if "SUPLIC" in texto:
            suplic += 1
        if gemos_aceite >= MIN_GEMOS and corset >= MIN_CORSET:
            return True, gemos_csv, corset, suplic, None
    return False, gemos_csv, corset, suplic, None


def ler_csv_rejeitados() -> list[dict[str, Any]]:
    """Lê o CSV da revisão anterior. Arquivo ausente devolve lista vazia."""
    if not os.path.isfile(ARQUIVO_CSV_REJEITADOS):
        return []
    with open(ARQUIVO_CSV_REJEITADOS, newline="", encoding="utf-8-sig") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def gravar_csv_rejeitados(linhas: list[dict[str, Any]]) -> str:
    """Sobrescreve o CSV dos rejeitados_filtro. nao_lp sai vazio."""
    with open(ARQUIVO_CSV_REJEITADOS, "w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(
            arquivo,
            fieldnames=list(CAMPOS_CSV_REJEITADOS),
            delimiter=";",
        )
        writer.writeheader()
        for linha in linhas:
            writer.writerow(
                {
                    "processo": linha.get("processo") or "",
                    "gemos": linha.get("gemos", 0),
                    "corset": linha.get("corset", 0),
                    "suplic": linha.get("suplic", 0),
                    "link": linha.get("link") or "",
                    "nao_lp": "",
                }
            )
    return ARQUIVO_CSV_REJEITADOS


def formatar_e_validar_cpf(cpf_raw: Any) -> Optional[str]:
    if not cpf_raw:
        return None
    cpf = re.sub(r"\D", "", str(cpf_raw))
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return None

    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[9]):
        return None

    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[10]):
        return None

    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def cpf_primeiro_interessado(processo: str) -> tuple[Optional[str], Optional[str]]:
    body, erro = post_sei(
        "/api/sei_api/consultar_procedimento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloProcedimento": processo,
            "SinRetornarAssuntos": "N",
            "SinRetornarInteressados": "S",
            "SinRetornarObservacoes": "N",
            "SinRetornarAndamentoGeracao": "N",
            "SinRetornarAndamentoConclusao": "N",
            "SinRetornarUltimoAndamento": "N",
            "SinRetornarUnidadesProcedimentoAberto": "N",
            "SinRetornarProcedimentosRelacionados": "N",
            "SinRetornarProcedimentosAnexados": "N",
        },
    )
    if erro:
        return None, erro
    dados = body.get("data") if body else None
    if not isinstance(dados, dict):
        return None, "consultar_procedimento: data inválida"
    interessados = dados.get("Interessados") or []
    if not isinstance(interessados, list) or not interessados:
        return None, None
    primeiro = interessados[0] if isinstance(interessados[0], dict) else {}
    return formatar_e_validar_cpf(primeiro.get("Sigla")), None


def resolver_vinculo_id(cpf: Optional[str]) -> Optional[int]:
    """Só grava vinculo_id se o CPF tiver exatamente um vínculo no cadastro."""
    if not cpf:
        return None
    servidor = db.session.query(Servidor).filter(Servidor.cpf == cpf).first()
    if servidor is None:
        return None
    ids = (
        db.session.query(Vinculo.id)
        .filter(Vinculo.servidor_id == servidor.id)
        .order_by(Vinculo.id)
        .all()
    )
    if len(ids) != 1:
        return None
    return ids[0][0]


def link_acesso_procedimento(processo: str) -> tuple[str, Optional[str]]:
    """LinkAcesso de consultar_procedimento. Só usado nos rejeitados_filtro."""
    body, erro = post_sei(
        "/api/sei_api/consultar_procedimento",
        {
            "IdUnidade": ID_UNIDADE_SEI,
            "ProtocoloProcedimento": processo,
            "SinRetornarAssuntos": "N",
            "SinRetornarInteressados": "N",
            "SinRetornarObservacoes": "N",
            "SinRetornarAndamentoGeracao": "N",
            "SinRetornarAndamentoConclusao": "N",
            "SinRetornarUltimoAndamento": "N",
            "SinRetornarUnidadesProcedimentoAberto": "N",
            "SinRetornarProcedimentosRelacionados": "N",
            "SinRetornarProcedimentosAnexados": "N",
        },
    )
    if erro:
        return "", erro
    dados = body.get("data") if body else None
    if not isinstance(dados, dict):
        return "", "consultar_procedimento: data inválida"
    return str(dados.get("LinkAcesso") or "").strip(), None


def inserir_nao_lp(numero: str) -> ProcessoLP:
    """Linha status 0 já invalidada. Não mexe em ranking nem em vigente."""
    agora = datetime.now()
    processo = ProcessoLP(
        processo=numero,
        vinculo_id=None,
        analista_id=None,
        status_id=STATUS_NAO_LP,
        invalidado=True,
        data_invalidacao=agora,
        motivo_invalidacao="Não é LP",
    )
    db.session.add(processo)
    db.session.flush()
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_MARCAR_NAO_LP,
            status_id_anterior=None,
            status_id_novo=STATUS_NAO_LP,
            dado_anterior=None,
            dado_novo={
                "processo": numero,
                "status_id": STATUS_NAO_LP,
                "analista_id": None,
                "invalidado": True,
                "motivo_invalidacao": "Não é LP",
            },
            processo_lp=processo,
        )
    )
    return processo


def aplicar_marcas_nao_lp(linhas: list[dict[str, Any]]) -> int:
    """
    Grava status 0 onde o CSV traz nao_lp marcado.
    Pula número que já tem status 0 ou ProcessoLP vigente.
    """
    ja_zero = numeros_status_nao_lp()
    vigentes = numeros_vigentes()
    gravados = 0
    for linha in linhas:
        if not nao_lp_marcado(linha.get("nao_lp")):
            continue
        numero = str(linha.get("processo") or "").strip()
        if not numero or numero in ja_zero or numero in vigentes:
            continue
        inserir_nao_lp(numero)
        ja_zero.add(numero)
        gravados += 1
    return gravados


def inserir_processo(numero: str, vinculo_id: Optional[int]) -> ProcessoLP:
    processo = ProcessoLP(
        processo=numero,
        vinculo_id=vinculo_id,
        analista_id=None,
        status_id=STATUS_CONCESSAO,
        invalidado=False,
    )
    db.session.add(processo)
    db.session.flush()
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=None,
            status_id_novo=STATUS_CONCESSAO,
            dado_anterior=None,
            dado_novo={
                "processo": numero,
                "vinculo_id": vinculo_id,
                "status_id": STATUS_CONCESSAO,
                "analista_id": None,
                "invalidado": False,
            },
            processo_lp=processo,
        )
    )
    return processo


def main() -> None:
    load_dotenv()
    autenticar_api()

    contadores = {
        "protocolos_suplic": 0,
        "ja_vigentes": 0,
        "pulados_nao_lp": 0,
        "marcados_nao_lp": 0,
        "candidatos": 0,
        "aceitos": 0,
        "rejeitados_filtro": 0,
        "erro_sei": 0,
        "vinculo_preenchido": 0,
        "vinculo_null": 0,
    }

    print(
        f"SEI IdUnidade={ID_UNIDADE_SEI} @ {api_base_url_sei()} | "
        f"SIMULACAO={SIMULACAO} | delay={DELAY_SEI_SEGUNDOS}s",
        flush=True,
    )

    linhas_csv = ler_csv_rejeitados()
    rejeitados_csv: list[dict[str, Any]] = []

    try:
        contadores["marcados_nao_lp"] = aplicar_marcas_nao_lp(linhas_csv)
        print(
            f"Marcados não é LP a partir do CSV: {contadores['marcados_nao_lp']}",
            flush=True,
        )

        protocolos = listar_protocolos_suplic()
        contadores["protocolos_suplic"] = len(protocolos)
        print(f"Protocolos na SUPLIC: {contadores['protocolos_suplic']}", flush=True)

        vigentes = numeros_vigentes()
        nao_lp = numeros_status_nao_lp()
        candidatos = [
            p for p in protocolos if p not in vigentes and p not in nao_lp
        ]
        contadores["ja_vigentes"] = sum(1 for p in protocolos if p in vigentes)
        contadores["pulados_nao_lp"] = sum(
            1 for p in protocolos if p not in vigentes and p in nao_lp
        )
        contadores["candidatos"] = len(candidatos)
        print(
            f"Já vigentes: {contadores['ja_vigentes']} | "
            f"Pulados não é LP: {contadores['pulados_nao_lp']} | "
            f"Candidatos: {contadores['candidatos']}",
            flush=True,
        )

        for idx, numero in enumerate(candidatos, start=1):
            print(
                f"  [{idx}/{contadores['candidatos']}] {numero} ...",
                flush=True,
            )
            passa, gemos, corset, suplic, erro = processo_passa_filtro_gemos_corset(
                numero
            )
            if erro:
                contadores["erro_sei"] += 1
                print(f"      → sei_erro: {erro}", flush=True)
                continue
            if not passa:
                link, erro_link = link_acesso_procedimento(numero)
                if erro_link:
                    print(f"      → link indisponível: {erro_link}", flush=True)
                    link = ""
                contadores["rejeitados_filtro"] += 1
                rejeitados_csv.append(
                    {
                        "processo": numero,
                        "gemos": gemos,
                        "corset": corset,
                        "suplic": suplic,
                        "link": link,
                    }
                )
                print(
                    f"      → rejeitado (gemos={gemos}, corset={corset}, "
                    f"suplic={suplic})",
                    flush=True,
                )
                continue

            cpf, erro_cpf = cpf_primeiro_interessado(numero)
            if erro_cpf:
                contadores["erro_sei"] += 1
                print(f"      → sei_erro (interessado): {erro_cpf}", flush=True)
                continue

            vinculo_id = resolver_vinculo_id(cpf)
            inserir_processo(numero, vinculo_id)
            contadores["aceitos"] += 1
            if vinculo_id is not None:
                contadores["vinculo_preenchido"] += 1
            else:
                contadores["vinculo_null"] += 1
            print(
                f"      → aceito (gemos={gemos}, corset={corset}, "
                f"vinculo_id={vinculo_id})",
                flush=True,
            )

        if SIMULACAO:
            db.session.rollback()
            print("\nSIMULACAO=True — rollback (nada gravado).")
        else:
            db.session.commit()
            print("\nCommit realizado.")
    except Exception:
        db.session.rollback()
        raise

    caminho_csv = gravar_csv_rejeitados(rejeitados_csv)
    print(
        f"\nCSV rejeitados_filtro: {caminho_csv} "
        f"({len(rejeitados_csv)} linhas)",
        flush=True,
    )

    print("\n=== Resumo ===")
    for chave, valor in contadores.items():
        print(f"{chave}: {valor}")
    print(f"SIMULACAO: {SIMULACAO}")
    print(f"gerado_em: {datetime.now().isoformat(sep=' ', timespec='seconds')}")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
