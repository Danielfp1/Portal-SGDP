"""
Preenche ProcessoLP.analista_id com quem está atribuído no SEI.

Fila: vigente (invalidado = false) e analista_id nulo.
Fonte: consultar_procedimento na SUPLIC (12479), UsuarioAtribuicao da
unidade 12479. IdUsuario → sigla → nome, cruzando SGDP_USUARIOS_SEI e
SGDP_SISTEMA_ACESSOS_USUARIOS.

Não sobrescreve analista_id já preenchido. Não altera status, ranking
nem SGDP_PROCESSOS_SEI. Não escreve no SEI.

A leitura SQL fecha antes do SEI. Cada linha conclui sozinha
(commit, ou flush + rollback se SIMULACAO).

SIMULACAO = True por padrão. O SEI é chamado; o SQL não fica gravado.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Any, Optional

from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout
from sqlalchemy.exc import SQLAlchemyError

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.UsuarioSei import UsuarioSei
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
ACAO_HISTORICO = "preencher_analista_sei"
SIMULACAO = False
AMBIGUO = object()


@dataclass(frozen=True)
class Candidato:
    processo_id: int
    numero: str


@dataclass(frozen=True)
class AtribuicaoSei:
    id_usuario: str
    sigla: str
    nome: str


@dataclass(frozen=True)
class ResultadoSei:
    tipo: str
    atribuicao: Optional[AtribuicaoSei] = None
    detalhe: str = ""


@dataclass
class IndiceUsuarios:
    por_id_sei: dict
    por_sigla: dict
    por_nome: dict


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


def autenticar_api(forcar: bool = False) -> None:
    if not forcar and requests_session.headers.get("Authorization"):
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


def soltar_leitura() -> None:
    """Fecha a transação do SELECT. O SEI não segura lock."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha. SIMULACAO envia o SQL e desfaz em seguida."""
    if SIMULACAO:
        db.session.flush()
        db.session.rollback()
        return
    db.session.commit()


def texto(valor: Any) -> str:
    if valor is None:
        return ""
    return " ".join(str(valor).replace("\xa0", " ").split())


def id_sei_util(valor: str) -> Optional[int]:
    if not valor.isdigit():
        return None
    numero = int(valor)
    if numero <= 0:
        return None
    return numero


def como_lista(valor: Any) -> list:
    if isinstance(valor, list):
        return valor
    if isinstance(valor, dict):
        return [valor]
    return []


def _corpo_resposta(resp) -> dict:
    try:
        body = resp.json() if resp.content else {}
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def post_sei(caminho: str, payload: dict) -> tuple[Optional[dict], Optional[str]]:
    """POST autenticado. (body, None) ou (None, mensagem). Renova o JWT uma vez."""
    url = f"{api_base_url_sei()}{caminho}"
    for tentativa in (1, 2):
        try:
            resp = requests_session.post(url, json=payload, timeout=TIMEOUT_SEI_SEGUNDOS)
        except (RequestException, Timeout) as exc:
            return None, str(exc)

        if resp.status_code in (401, 403) and tentativa == 1:
            requests_session.headers.pop("Authorization", None)
            autenticar_api(forcar=True)
            continue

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
    return None, "auth HTTP"


def unidade_e_suplic(unidade: Any) -> bool:
    if not isinstance(unidade, dict):
        return False
    id_unidade = texto(unidade.get("IdUnidade"))
    if not id_unidade.isdigit():
        return False
    return int(id_unidade) == int(ID_UNIDADE_SEI)


def extrair_atribuicao(dados: dict) -> ResultadoSei:
    """UsuarioAtribuicao só da unidade 12479. Outra unidade aberta não vale."""
    for item in como_lista(dados.get("UnidadesProcedimentoAberto")):
        if not isinstance(item, dict):
            continue
        if not unidade_e_suplic(item.get("Unidade")):
            continue
        usuario = item.get("UsuarioAtribuicao")
        if isinstance(usuario, list):
            usuario = usuario[0] if usuario else None
        if not isinstance(usuario, dict):
            return ResultadoSei("sem_atribuicao")
        atribuicao = AtribuicaoSei(
            id_usuario=texto(usuario.get("IdUsuario")),
            sigla=texto(usuario.get("Sigla")),
            nome=texto(usuario.get("Nome")),
        )
        if not atribuicao.id_usuario and not atribuicao.sigla and not atribuicao.nome:
            return ResultadoSei("sem_atribuicao")
        return ResultadoSei("atribuido", atribuicao)
    return ResultadoSei("fora_suplic")


def consultar_atribuicao(numero: str) -> ResultadoSei:
    payload = {
        "IdUnidade": ID_UNIDADE_SEI,
        "ProtocoloProcedimento": numero,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "S",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N",
    }
    body, erro = post_sei("/api/sei_api/consultar_procedimento", payload)
    if erro:
        body, erro = post_sei("/api/sei_api/consultar_procedimento", payload)
    if erro:
        return ResultadoSei("erro_sei", detalhe=erro)
    dados = (body or {}).get("data")
    if not isinstance(dados, dict):
        return ResultadoSei("erro_sei", detalhe="resposta sem dados")
    return extrair_atribuicao(dados)


def ler_candidatos() -> list[Candidato]:
    rows = (
        db.session.query(ProcessoLP.id, ProcessoLP.processo)
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            ProcessoLP.analista_id.is_(None),
        )
        .order_by(ProcessoLP.id)
        .all()
    )
    return [Candidato(processo_id=row[0], numero=texto(row[1])) for row in rows]


def registrar(mapa: dict, chave: Any, usuario_id: int) -> None:
    if chave is None or chave == "":
        return
    if chave not in mapa:
        mapa[chave] = usuario_id
        return
    if mapa[chave] != usuario_id:
        mapa[chave] = AMBIGUO


def montar_indice() -> IndiceUsuarios:
    """Um SELECT. Chave repetida em usuários diferentes fica ambígua."""
    rows = (
        db.session.query(
            Usuario.id,
            Servidor.nome,
            UsuarioSei.usuario_sei_id,
            UsuarioSei.sigla,
        )
        .join(Servidor, Servidor.id == Usuario.servidor_id)
        .outerjoin(UsuarioSei, UsuarioSei.servidor_id == Servidor.id)
        .all()
    )
    indice = IndiceUsuarios(por_id_sei={}, por_sigla={}, por_nome={})
    for usuario_id, nome, id_sei, sigla in rows:
        if id_sei is not None and int(id_sei) > 0:
            registrar(indice.por_id_sei, int(id_sei), usuario_id)
        registrar(indice.por_sigla, texto(sigla).casefold(), usuario_id)
        registrar(indice.por_nome, texto(nome).casefold(), usuario_id)
    return indice


def buscar_usuario(mapa: dict, chave: Any) -> tuple[str, Optional[int]]:
    if chave is None or chave == "" or chave not in mapa:
        return "ausente", None
    valor = mapa[chave]
    if valor is AMBIGUO:
        return "ambiguo", None
    return "ok", valor


def resolver_usuario(indice: IndiceUsuarios, atribuicao: AtribuicaoSei) -> tuple[Optional[int], str]:
    """Id do SEI, depois sigla, depois nome. Ambíguo não cai no próximo critério."""
    id_sei = id_sei_util(atribuicao.id_usuario)
    if id_sei is not None:
        estado, usuario_id = buscar_usuario(indice.por_id_sei, id_sei)
        if estado == "ok":
            return usuario_id, "id_sei"
        if estado == "ambiguo":
            return None, "ambiguo_id_sei"

    sigla = atribuicao.sigla.casefold()
    if sigla:
        estado, usuario_id = buscar_usuario(indice.por_sigla, sigla)
        if estado == "ok":
            return usuario_id, "sigla"
        if estado == "ambiguo":
            return None, "ambiguo_sigla"

    nome = atribuicao.nome.casefold()
    if nome:
        estado, usuario_id = buscar_usuario(indice.por_nome, nome)
        if estado == "ok":
            return usuario_id, "nome"
        if estado == "ambiguo":
            return None, "ambiguo_nome"
    return None, "sem_usuario"


def descrever_atribuicao(atribuicao: AtribuicaoSei) -> str:
    return (
        f"id_sei={atribuicao.id_usuario or '-'} "
        f"sigla={atribuicao.sigla or '-'} "
        f"nome={atribuicao.nome or '-'}"
    )


def gravar_analista(
    processo_id: int,
    analista_id: int,
    atribuicao: AtribuicaoSei,
    via: str,
) -> str:
    """
    Grava analista_id se a linha ainda estiver vigente e vazia.
    Devolve gravado, sumiu, invalidado ou ja_preenchido.
    """
    processo = db.session.get(ProcessoLP, processo_id)
    if processo is None:
        return "sumiu"
    if processo.invalidado:
        return "invalidado"
    if processo.analista_id is not None:
        return "ja_preenchido"

    processo.analista_id = analista_id
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=processo.status_id,
            status_id_novo=processo.status_id,
            dado_anterior={"analista_id": None},
            dado_novo={
                "analista_id": analista_id,
                "via": via,
                "id_usuario_sei": id_sei_util(atribuicao.id_usuario),
                "sigla_sei": atribuicao.sigla or None,
                "nome_sei": atribuicao.nome or None,
            },
            processo_lp=processo,
        )
    )
    return "gravado"


def aplicar(
    candidato: Candidato,
    resultado: ResultadoSei,
    indice: IndiceUsuarios,
    contadores: dict,
) -> None:
    if resultado.tipo != "atribuido" or resultado.atribuicao is None:
        contadores[resultado.tipo] += 1
        sufixo = f" ({resultado.detalhe})" if resultado.detalhe else ""
        print(f"      → {resultado.tipo}{sufixo}", flush=True)
        return

    usuario_id, via = resolver_usuario(indice, resultado.atribuicao)
    if usuario_id is None:
        contadores[via] += 1
        print(
            f"      → {via} ({descrever_atribuicao(resultado.atribuicao)})",
            flush=True,
        )
        return

    try:
        situacao = gravar_analista(
            candidato.processo_id,
            usuario_id,
            resultado.atribuicao,
            via,
        )
        if situacao != "gravado":
            db.session.rollback()
            contadores[situacao] += 1
            print(f"      → {situacao}", flush=True)
            return
        concluir_linha()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    contadores["gravados"] += 1
    marca = "simulação" if SIMULACAO else "gravado"
    print(
        f"      → analista_id={usuario_id} via {via} ({marca})",
        flush=True,
    )


def consultar_com_cache(
    numero: str,
    cache: dict[str, ResultadoSei],
    contadores: dict,
) -> ResultadoSei:
    if numero in cache:
        return cache[numero]
    contadores["consultas_sei"] += 1
    resultado = consultar_atribuicao(numero)
    cache[numero] = resultado
    return resultado


def novo_contador() -> dict:
    chaves = (
        "candidatos",
        "sem_numero",
        "consultas_sei",
        "gravados",
        "sem_atribuicao",
        "fora_suplic",
        "erro_sei",
        "sem_usuario",
        "ambiguo_id_sei",
        "ambiguo_sigla",
        "ambiguo_nome",
        "ja_preenchido",
        "invalidado",
        "sumiu",
    )
    return {chave: 0 for chave in chaves}


def imprimir_resumo(contadores: dict) -> None:
    print("\n=== Resumo ===")
    rotulos = (
        ("candidatos", "Candidatos (vigente, analista nulo)"),
        ("sem_numero", "Sem número de processo"),
        ("consultas_sei", "Consultas ao SEI"),
        ("gravados", "analista_id preenchido"),
        ("sem_atribuicao", "Aberto na SUPLIC sem pessoa"),
        ("fora_suplic", "Não está aberto na SUPLIC"),
        ("erro_sei", "Erro no SEI"),
        ("sem_usuario", "Pessoa do SEI sem usuário no portal"),
        ("ambiguo_id_sei", "Id SEI ambíguo"),
        ("ambiguo_sigla", "Sigla ambígua"),
        ("ambiguo_nome", "Nome ambíguo"),
        ("ja_preenchido", "Já tinha analista na gravação"),
        ("invalidado", "Invalidado na gravação"),
        ("sumiu", "Linha sumiu na gravação"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"SIMULACAO: {SIMULACAO}")


def main() -> None:
    load_dotenv()
    candidatos = ler_candidatos()
    indice = montar_indice()
    soltar_leitura()

    contadores = novo_contador()
    contadores["candidatos"] = len(candidatos)
    print(f"Candidatos (vigente, analista_id nulo): {contadores['candidatos']}")
    print(f"SEI IdUnidade={ID_UNIDADE_SEI} | SIMULACAO={SIMULACAO}", flush=True)
    if not candidatos:
        imprimir_resumo(contadores)
        return

    autenticar_api()
    cache: dict[str, ResultadoSei] = {}
    total = contadores["candidatos"]
    for idx, candidato in enumerate(candidatos, start=1):
        print(
            f"  [{idx}/{total}] id={candidato.processo_id} {candidato.numero or '(sem número)'}",
            flush=True,
        )
        if not candidato.numero:
            contadores["sem_numero"] += 1
            print("      → sem_numero", flush=True)
            continue
        resultado = consultar_com_cache(candidato.numero, cache, contadores)
        aplicar(candidato, resultado, indice, contadores)

    if SIMULACAO:
        print("\nSIMULACAO=True — cada linha fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha preenchida foi commitada.")
    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
