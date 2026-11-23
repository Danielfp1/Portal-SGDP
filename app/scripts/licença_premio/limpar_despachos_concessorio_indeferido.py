"""
Zera evento_despacho_concessorio e evento_despacho_indeferido
em ProcessoLP.eventos_json.

A chave permanece, com null. As outras chaves não mudam.
Entra linha vigente e invalidada. JSON nulo ou que não é objeto fica de fora.
Chave ausente, null ou texto em branco já está limpa.

Histórico: acao = limpar_concessorio_indeferido, usuario_id nulo.

SIMULACAO = True lista e desfaz cada linha. False grava, uma linha por commit.
"""

from __future__ import annotations

import copy
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.attributes import flag_modified

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

CHAVES = (
    "evento_despacho_concessorio",
    "evento_despacho_indeferido",
)
ACAO_HISTORICO = "limpar_concessorio_indeferido"
SIMULACAO = False


@dataclass(frozen=True)
class Alvo:
    processo_id: int
    processo: str
    anterior: dict[str, Any]


def valor_preenchido(valor: Any) -> bool:
    """Número, objeto ou texto com conteúdo. Null e branco contam como vazio."""
    if valor is None:
        return False
    if isinstance(valor, str):
        return bool(valor.strip())
    return True


def texto_valor(valor: Any) -> str:
    if isinstance(valor, str):
        return valor.strip()
    return str(valor)


def chaves_preenchidas(eventos: Any) -> dict[str, Any]:
    """Só as duas chaves que ainda têm valor. Objeto inválido devolve vazio."""
    if not isinstance(eventos, dict):
        return {}
    preenchidas: dict[str, Any] = {}
    for chave in CHAVES:
        valor = eventos.get(chave)
        if valor_preenchido(valor):
            preenchidas[chave] = valor
    return preenchidas


def soltar_leitura() -> None:
    """Fecha o SELECT. A gravação de cada linha abre a transação dela."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha. SIMULACAO envia o SQL e desfaz em seguida."""
    if SIMULACAO:
        db.session.flush()
        db.session.rollback()
        return
    db.session.commit()


def montar_alvos() -> tuple[list[Alvo], dict[str, int]]:
    """
    Lê a tabela inteira e fecha a leitura.
    Alvo = linha cujo JSON ainda tem concessório ou indeferido preenchido.
    """
    linhas = db.session.query(
        ProcessoLP.id,
        ProcessoLP.processo,
        ProcessoLP.eventos_json,
    ).all()
    contadores = {
        "linhas": len(linhas),
        "sem_json": 0,
        "ja_limpo": 0,
        "a_limpar": 0,
    }
    alvos: list[Alvo] = []
    for processo_id, numero, eventos in linhas:
        if eventos is None or not isinstance(eventos, dict):
            contadores["sem_json"] += 1
            continue
        anterior = chaves_preenchidas(eventos)
        if not anterior:
            contadores["ja_limpo"] += 1
            continue
        contadores["a_limpar"] += 1
        alvos.append(
            Alvo(
                processo_id=int(processo_id),
                processo=(numero or "").strip(),
                anterior=anterior,
            )
        )
    alvos.sort(key=lambda item: (item.processo, item.processo_id))
    soltar_leitura()
    return alvos, contadores


def gravar_linha(alvo: Alvo) -> str:
    """
    Zera as chaves que ainda estão preenchidas nesta releitura.
    Devolve gravado, sumiu, json_invalido ou ja_limpo.
    """
    processo = db.session.get(ProcessoLP, alvo.processo_id)
    if processo is None:
        return "sumiu"
    if not isinstance(processo.eventos_json, dict):
        return "json_invalido"
    anterior = chaves_preenchidas(processo.eventos_json)
    if not anterior:
        return "ja_limpo"

    eventos = copy.deepcopy(processo.eventos_json)
    for chave in anterior:
        eventos[chave] = None
    processo.eventos_json = eventos
    flag_modified(processo, "eventos_json")
    processo.atualizado_em = datetime.now()
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=processo.status_id,
            status_id_novo=processo.status_id,
            dado_anterior={"eventos_json": anterior},
            dado_novo={"eventos_json": {chave: None for chave in anterior}},
            processo_lp=processo,
        )
    )
    return "gravado"


def imprimir_plano(alvos: list[Alvo]) -> None:
    for alvo in alvos:
        partes = [
            f"{chave}={texto_valor(valor)}"
            for chave, valor in alvo.anterior.items()
        ]
        print(
            f"  {alvo.processo or '(sem número)'} id={alvo.processo_id} "
            + " ".join(partes),
            flush=True,
        )


def aplicar(alvos: list[Alvo], contadores: dict[str, int]) -> None:
    total = len(alvos)
    for indice, alvo in enumerate(alvos, start=1):
        print(
            f"  [{indice}/{total}] id={alvo.processo_id} "
            f"{alvo.processo or '(sem número)'}",
            flush=True,
        )
        try:
            situacao = gravar_linha(alvo)
            if situacao != "gravado":
                db.session.rollback()
                if situacao == "ja_limpo":
                    contadores["ja_limpo_gravacao"] += 1
                else:
                    contadores[situacao] += 1
                print(f"      → {situacao}", flush=True)
                continue
            concluir_linha()
        except SQLAlchemyError:
            db.session.rollback()
            raise
        contadores["gravados"] += 1
        marca = "simulação" if SIMULACAO else "gravado"
        print(f"      → {marca}", flush=True)


def imprimir_resumo(contadores: dict[str, int]) -> None:
    print("\n=== Resumo ===")
    rotulos = (
        ("linhas", "Linhas na tabela"),
        ("sem_json", "Sem JSON ou JSON que não é objeto"),
        ("ja_limpo", "Já estavam sem as duas chaves preenchidas"),
        ("a_limpar", "Com concessório ou indeferido preenchido"),
        ("gravados", "Zerados nesta execução"),
        ("ja_limpo_gravacao", "Ficaram vazias antes da gravação"),
        ("sumiu", "Linha sumiu na gravação"),
        ("json_invalido", "JSON deixou de ser objeto"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"SIMULACAO: {SIMULACAO}")


def main() -> None:
    alvos, contadores = montar_alvos()
    contadores["gravados"] = 0
    contadores["sumiu"] = 0
    contadores["json_invalido"] = 0
    contadores["ja_limpo_gravacao"] = 0

    print(f"Linhas na tabela: {contadores['linhas']}")
    print(f"A zerar: {contadores['a_limpar']}")
    print(f"SIMULACAO={SIMULACAO}", flush=True)
    imprimir_plano(alvos)

    if not alvos:
        imprimir_resumo(contadores)
        return

    aplicar(alvos, contadores)
    if SIMULACAO:
        print("\nSIMULACAO=True — cada linha fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha alterada foi commitada.")
    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
