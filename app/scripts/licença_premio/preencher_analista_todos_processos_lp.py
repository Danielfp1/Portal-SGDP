"""
Grava ProcessoLP.analista_id em todas as linhas vigentes.

SEI = True consulta o procedimento na SUPLIC (12479) e usa o
UsuarioAtribuicao de agora. SEI = False usa a coluna atribuicao do
snapshot mais recente em SGDP_PROCESSOS_SEI.

Id do SEI, sigla e nome, nessa ordem, cruzando SGDP_USUARIOS_SEI e
SGDP_SERVIDORES. Empate na chave não usa a próxima.

Linha invalidada fica de fora. Não cria ProcessoLP. Não altera status,
vínculo, ranking nem a coluna de atribuição. Não escreve no SEI.
Atribuição vazia ou pessoa sem usuário no portal não apaga o analista
que já está. Se o analista resolvido já é o da linha, não grava de novo.

SIMULACAO = True. O SEI é chamado quando SEI = True; o SQL não fica gravado.
A leitura SQL fecha antes de cada consulta ao SEI.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from dotenv import load_dotenv
from requests.exceptions import RequestException, Timeout
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.base.Servidor import Servidor
from app.models.base.UsuarioSei import UsuarioSei
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

UNIDADE_SUPLIC = "SEDUC/SUPLIC-12479"
ID_UNIDADE_SEI = "12479"
TIMEOUT_SEI_SEGUNDOS = 60
URL_API_SEI_PRODUCAO = "https://sgdp.educacao.go.gov.br"
ACAO_HISTORICO = "preencher_analista_snapshot"
ACAO_HISTORICO_SEI = "preencher_analista_sei"
SIMULACAO = False
SEI = True
AMBIGUO = object()


@dataclass
class IndiceUsuarios:
    por_id_sei: dict
    por_sigla: dict
    por_nome: dict


@dataclass(frozen=True)
class LinhaVigente:
    processo_id: int
    numero: str
    analista_id: Optional[int]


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


def texto(valor: Any) -> str:
    if valor is None:
        return ""
    return " ".join(str(valor).replace("\xa0", " ").split())


def atribuicao_preenchida(valor: str) -> bool:
    return bool(valor) and valor not in ("\xa0",)


def soltar_leitura() -> None:
    """Fecha a transação dos SELECTs antes de gravar."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha. SIMULACAO envia o SQL e desfaz em seguida."""
    if SIMULACAO:
        db.session.flush()
        db.session.rollback()
        return
    db.session.commit()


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


def resolver_atribuicao(indice: IndiceUsuarios, atribuicao: str) -> tuple[Optional[int], str]:
    """Id do SEI se o texto for numérico; senão sigla; senão nome."""
    if atribuicao.isdigit():
        estado, usuario_id = buscar_usuario(indice.por_id_sei, int(atribuicao))
        if estado == "ok":
            return usuario_id, "id_sei"
        if estado == "ambiguo":
            return None, "ambiguo_id_sei"
        return None, "sem_usuario"

    estado, usuario_id = buscar_usuario(indice.por_sigla, atribuicao.casefold())
    if estado == "ok":
        return usuario_id, "sigla"
    if estado == "ambiguo":
        return None, "ambiguo_sigla"

    estado, usuario_id = buscar_usuario(indice.por_nome, atribuicao.casefold())
    if estado == "ok":
        return usuario_id, "nome"
    if estado == "ambiguo":
        return None, "ambiguo_nome"
    return None, "sem_usuario"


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


def ler_snapshot() -> tuple[Optional[object], dict[str, str]]:
    """
    Atribuição do snapshot mais recente da SUPLIC, uma por número de processo.
    """
    data_referencia = (
        db.session.query(func.max(ProcessosSEI.data))
        .filter(
            ProcessosSEI.unidade == UNIDADE_SUPLIC,
            ProcessosSEI.data.isnot(None),
        )
        .scalar()
    )
    if data_referencia is None:
        return None, {}

    subq = (
        db.session.query(func.max(ProcessosSEI.id).label("max_id"))
        .filter(
            ProcessosSEI.unidade == UNIDADE_SUPLIC,
            ProcessosSEI.data == data_referencia,
        )
        .group_by(ProcessosSEI.processo)
        .subquery()
    )
    rows = (
        db.session.query(ProcessosSEI.processo, ProcessosSEI.atribuicao)
        .join(subq, ProcessosSEI.id == subq.c.max_id)
        .all()
    )
    atribuicoes = {texto(processo): texto(atribuicao) for processo, atribuicao in rows}
    return data_referencia, atribuicoes


def ler_vigentes() -> list[LinhaVigente]:
    rows = (
        db.session.query(ProcessoLP.id, ProcessoLP.processo, ProcessoLP.analista_id)
        .filter(ProcessoLP.invalidado == False)  # noqa: E712
        .order_by(ProcessoLP.id)
        .all()
    )
    return [
        LinhaVigente(processo_id=row[0], numero=texto(row[1]), analista_id=row[2])
        for row in rows
    ]


def gravar_analista(
    processo_id: int,
    analista_id: int,
    via: str,
    detalhe: dict,
) -> str:
    """
    Grava analista_id se a linha vigente ainda existir e o valor mudou.
    Devolve gravado, igual, sumiu ou invalidado.
    """
    processo = db.session.get(ProcessoLP, processo_id)
    if processo is None:
        return "sumiu"
    if processo.invalidado:
        return "invalidado"
    if processo.analista_id == analista_id:
        return "igual"

    anterior = processo.analista_id
    processo.analista_id = analista_id
    processo.atualizado_em = datetime.now()
    acao = ACAO_HISTORICO_SEI if SEI else ACAO_HISTORICO
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=acao,
            status_id_anterior=processo.status_id,
            status_id_novo=processo.status_id,
            dado_anterior={"analista_id": anterior},
            dado_novo={
                "analista_id": analista_id,
                "via": via,
                **detalhe,
            },
            processo_lp=processo,
        )
    )
    return "gravado"


def registrar_gravacao(
    linha: LinhaVigente,
    usuario_id: int,
    via: str,
    detalhe: dict,
    contadores: dict,
) -> None:
    """Aplica a gravação e conta o resultado. A transação desta linha fecha aqui."""
    try:
        situacao = gravar_analista(linha.processo_id, usuario_id, via, detalhe)
        if situacao != "gravado":
            db.session.rollback()
            contadores[situacao] += 1
            return
        concluir_linha()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    contadores["gravados"] += 1
    marca = "simulação" if SIMULACAO else "gravado"
    print(
        f"  id={linha.processo_id} {linha.numero} "
        f"analista {linha.analista_id} → {usuario_id} via {via} ({marca})",
        flush=True,
    )


def aplicar_linha(
    linha: LinhaVigente,
    atribuicoes: dict[str, str],
    indice: IndiceUsuarios,
    contadores: dict,
) -> None:
    if not linha.numero:
        contadores["sem_numero"] += 1
        return
    if linha.numero not in atribuicoes:
        contadores["fora_snapshot"] += 1
        return

    atribuicao = atribuicoes[linha.numero]
    if not atribuicao_preenchida(atribuicao):
        contadores["sem_atribuicao"] += 1
        return

    usuario_id, via = resolver_atribuicao(indice, atribuicao)
    if usuario_id is None:
        contadores[via] += 1
        print(
            f"  id={linha.processo_id} {linha.numero} → {via} ({atribuicao})",
            flush=True,
        )
        return

    registrar_gravacao(
        linha,
        usuario_id,
        via,
        {"atribuicao": atribuicao},
        contadores,
    )


def aplicar_linha_sei(
    linha: LinhaVigente,
    indice: IndiceUsuarios,
    cache: dict[str, ResultadoSei],
    contadores: dict,
) -> None:
    """Consulta o SEI (com cache por número) e grava o analista desta linha."""
    if not linha.numero:
        contadores["sem_numero"] += 1
        print(f"  id={linha.processo_id} → sem_numero", flush=True)
        return

    resultado = consultar_com_cache(linha.numero, cache, contadores)
    if resultado.tipo != "atribuido" or resultado.atribuicao is None:
        contadores[resultado.tipo] += 1
        sufixo = f" ({resultado.detalhe})" if resultado.detalhe else ""
        print(
            f"  id={linha.processo_id} {linha.numero} → {resultado.tipo}{sufixo}",
            flush=True,
        )
        return

    usuario_id, via = resolver_usuario(indice, resultado.atribuicao)
    if usuario_id is None:
        contadores[via] += 1
        print(
            f"  id={linha.processo_id} {linha.numero} → {via} "
            f"({descrever_atribuicao(resultado.atribuicao)})",
            flush=True,
        )
        return

    atribuicao = resultado.atribuicao
    registrar_gravacao(
        linha,
        usuario_id,
        via,
        {
            "id_usuario_sei": id_sei_util(atribuicao.id_usuario),
            "sigla_sei": atribuicao.sigla or None,
            "nome_sei": atribuicao.nome or None,
        },
        contadores,
    )


def novo_contador() -> dict:
    chaves = (
        "vigentes",
        "gravados",
        "igual",
        "sem_numero",
        "fora_snapshot",
        "sem_atribuicao",
        "fora_suplic",
        "erro_sei",
        "consultas_sei",
        "sem_usuario",
        "ambiguo_id_sei",
        "ambiguo_sigla",
        "ambiguo_nome",
        "invalidado",
        "sumiu",
    )
    return {chave: 0 for chave in chaves}


def imprimir_resumo(contadores: dict, data_referencia: object, processos_snapshot: int) -> None:
    print("\n=== Resumo ===")
    print(f"SEI: {SEI}")
    if SEI:
        print(f"Consultas ao SEI: {contadores['consultas_sei']}")
    else:
        print(f"Snapshot: {data_referencia} ({processos_snapshot} processos)")
    rotulos = (
        ("vigentes", "Linhas vigentes"),
        ("gravados", "analista_id gravado ou simulado"),
        ("igual", "Já estava com esse analista"),
        ("sem_numero", "Sem número de processo"),
        ("fora_snapshot", "Número ausente no snapshot"),
        ("sem_atribuicao", "Sem pessoa atribuída"),
        ("fora_suplic", "Não está aberto na SUPLIC"),
        ("erro_sei", "Erro no SEI"),
        ("sem_usuario", "Pessoa sem usuário no portal"),
        ("ambiguo_id_sei", "Id SEI ambíguo"),
        ("ambiguo_sigla", "Sigla ambígua"),
        ("ambiguo_nome", "Nome ambíguo"),
        ("invalidado", "Invalidado na gravação"),
        ("sumiu", "Linha sumiu na gravação"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"SIMULACAO: {SIMULACAO}")


def main() -> None:
    load_dotenv()
    vigentes = ler_vigentes()
    indice = montar_indice()
    data_referencia = None
    atribuicoes: dict[str, str] = {}
    if not SEI:
        data_referencia, atribuicoes = ler_snapshot()
    soltar_leitura()

    contadores = novo_contador()
    contadores["vigentes"] = len(vigentes)
    print(f"Unidade: {UNIDADE_SUPLIC}")
    print(f"SEI={SEI} | SIMULACAO={SIMULACAO}")
    print(f"Linhas vigentes: {len(vigentes)}", flush=True)
    if not SEI:
        print(f"Snapshot: {data_referencia} | processos: {len(atribuicoes)}")
        if data_referencia is None:
            imprimir_resumo(contadores, data_referencia, 0)
            return

    if SEI:
        autenticar_api()
        cache: dict[str, ResultadoSei] = {}
        total = len(vigentes)
        for idx, linha in enumerate(vigentes, start=1):
            print(f"[{idx}/{total}] {linha.numero or '(sem número)'}", flush=True)
            aplicar_linha_sei(linha, indice, cache, contadores)
    else:
        for linha in vigentes:
            aplicar_linha(linha, atribuicoes, indice, contadores)

    if SIMULACAO:
        print("\nSIMULACAO=True — cada mudança fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha alterada foi commitada.")
    imprimir_resumo(contadores, data_referencia, len(atribuicoes))


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
