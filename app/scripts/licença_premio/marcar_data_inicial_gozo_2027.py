"""
Marca ProcessoLP.data_inicial_gozo em todas as linhas da tabela.

Professor: 18/01/2027. Quem não é professor: 04/01/2027.
Professor = ranking mais recente do vínculo com tipo_cargo Prof,
ou nome do cargo contendo "Professor".
Sem ranking e sem cargo conta como não professor.

Inclui linha invalidada, qualquer status e data já gravada em outro ano.
Linha que já está na data alvo não é regravada.

Histórico: acao = marcar_data_inicial_gozo. Não mexe no SEI.

SIMULACAO = True lista e desfaz cada linha. False grava, uma linha por commit.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.exc import SQLAlchemyError

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.models.base.Cargo import Cargo
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP

DATA_PROFESSOR = date(2027, 1, 18)
DATA_DEMAIS = date(2027, 1, 11)
TIPOS_PROFESSOR = frozenset({"prof", "professor"})
ACAO_HISTORICO = "marcar_data_inicial_gozo"
SIMULACAO = False


@dataclass(frozen=True)
class Revisao:
    processo_id: int
    processo: str
    grupo: str
    tipo_cargo: str | None
    cargo: str | None
    data_anterior: date | None
    data_nova: date


def eh_professor(tipo_cargo: str | None, cargo: str | None) -> bool:
    """
    Professor quando o ranking mais recente é Prof ou o cargo contém Professor.
    """
    tipo = (tipo_cargo or "").strip().casefold()
    if tipo in TIPOS_PROFESSOR:
        return True
    return "professor" in (cargo or "").casefold()


def data_do_grupo(professor: bool) -> date:
    if professor:
        return DATA_PROFESSOR
    return DATA_DEMAIS


def texto_data(valor: date | None) -> str:
    if valor is None:
        return "(vazia)"
    return valor.strftime("%d/%m/%Y")


def iso_data(valor: date | None) -> str | None:
    if valor is None:
        return None
    return valor.isoformat()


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


def indice_tipo_cargo() -> dict[int, str]:
    """Ranking mais recente de cada vínculo: registro_id e id decrescentes."""
    linhas = db.session.query(
        RankingLP.vinculo_id,
        RankingLP.tipo_cargo,
        RankingLP.registro_id,
        RankingLP.id,
    ).all()
    mais_recente: dict[int, tuple[int, int, str]] = {}
    for vinculo_id, tipo_cargo, registro_id, ranking_id in linhas:
        atual = mais_recente.get(vinculo_id)
        chave = (registro_id, ranking_id)
        if atual is not None and chave <= (atual[0], atual[1]):
            continue
        mais_recente[vinculo_id] = (registro_id, ranking_id, tipo_cargo)
    return {vinculo_id: item[2] for vinculo_id, item in mais_recente.items()}


def montar_revisao() -> tuple[list[Revisao], dict[str, int]]:
    """
    Lê toda SGDP_SISTEMA_LP_PROCESSOS e separa quem muda de quem já está na data.
    """
    tipo_por_vinculo = indice_tipo_cargo()
    linhas = (
        db.session.query(
            ProcessoLP.id,
            ProcessoLP.processo,
            ProcessoLP.vinculo_id,
            ProcessoLP.data_inicial_gozo,
            Cargo.descricao,
        )
        .outerjoin(Vinculo, Vinculo.id == ProcessoLP.vinculo_id)
        .outerjoin(Cargo, Cargo.id == Vinculo.cargo_id)
        .order_by(ProcessoLP.id)
        .all()
    )

    contadores = {
        "linhas": len(linhas),
        "professor": 0,
        "administrativo": 0,
        "ja_na_data": 0,
    }
    revisoes: list[Revisao] = []
    for processo_id, numero, vinculo_id, data_atual, cargo in linhas:
        tipo_cargo = None
        if vinculo_id is not None:
            tipo_cargo = tipo_por_vinculo.get(vinculo_id)
        professor = eh_professor(tipo_cargo, cargo)
        grupo = "professor" if professor else "administrativo"
        data_nova = data_do_grupo(professor)
        if data_atual == data_nova:
            contadores["ja_na_data"] += 1
            continue
        contadores[grupo] += 1
        revisoes.append(
            Revisao(
                processo_id=processo_id,
                processo=(numero or "").strip(),
                grupo=grupo,
                tipo_cargo=tipo_cargo,
                cargo=cargo,
                data_anterior=data_atual,
                data_nova=data_nova,
            )
        )
    revisoes.sort(key=lambda item: (item.grupo, item.processo, item.processo_id))
    return revisoes, contadores


def gravar_data(revisao: Revisao) -> str:
    """
    Grava a data alvo se a linha ainda existir e a data ainda for outra.
    Devolve gravado, sumiu ou ja_na_data.
    """
    processo = db.session.get(ProcessoLP, revisao.processo_id)
    if processo is None:
        return "sumiu"
    if processo.data_inicial_gozo == revisao.data_nova:
        return "ja_na_data"
    anterior = processo.data_inicial_gozo
    processo.data_inicial_gozo = revisao.data_nova
    processo.atualizado_em = datetime.now()
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=processo.status_id,
            status_id_novo=processo.status_id,
            dado_anterior={"data_inicial_gozo": iso_data(anterior)},
            dado_novo={"data_inicial_gozo": revisao.data_nova.isoformat()},
            processo_lp=processo,
        )
    )
    return "gravado"


def imprimir_plano(revisoes: list[Revisao]) -> None:
    for revisao in revisoes:
        print(
            f"  {revisao.processo or '(sem número)'} "
            f"id={revisao.processo_id} "
            f"{revisao.grupo} "
            f"tipo={revisao.tipo_cargo or '-'} "
            f"cargo={revisao.cargo or '-'} "
            f"{texto_data(revisao.data_anterior)} → {texto_data(revisao.data_nova)}",
            flush=True,
        )


def aplicar(revisoes: list[Revisao], contadores: dict[str, int]) -> None:
    total = len(revisoes)
    for indice, revisao in enumerate(revisoes, start=1):
        print(
            f"  [{indice}/{total}] id={revisao.processo_id} "
            f"{revisao.processo or '(sem número)'}",
            flush=True,
        )
        try:
            situacao = gravar_data(revisao)
            if situacao != "gravado":
                db.session.rollback()
                contadores[situacao] += 1
                print(f"      → {situacao}", flush=True)
                continue
            concluir_linha()
        except SQLAlchemyError:
            db.session.rollback()
            raise
        contadores["gravados"] += 1
        marca = "simulação" if SIMULACAO else "gravado"
        print(
            f"      → {revisao.grupo} {texto_data(revisao.data_nova)} ({marca})",
            flush=True,
        )


def imprimir_resumo(contadores: dict[str, int]) -> None:
    print("\n=== Resumo ===")
    rotulos = (
        ("linhas", "Linhas na tabela"),
        ("professor", "Professor a marcar em 18/01/2027"),
        ("administrativo", "Demais a marcar em 04/01/2027"),
        ("ja_na_data", "Já estavam na data alvo"),
        ("gravados", "Gravados nesta execução"),
        ("sumiu", "Linha sumiu na gravação"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"SIMULACAO: {SIMULACAO}")


def main() -> None:
    revisoes, contadores = montar_revisao()
    soltar_leitura()
    contadores["gravados"] = 0
    contadores["sumiu"] = 0

    print(f"Linhas na tabela: {contadores['linhas']}")
    print(
        f"A alterar: professor={contadores['professor']} "
        f"demais={contadores['administrativo']} "
        f"já na data={contadores['ja_na_data']}"
    )
    print(f"SIMULACAO={SIMULACAO}", flush=True)
    imprimir_plano(revisoes)

    if not revisoes:
        imprimir_resumo(contadores)
        return

    aplicar(revisoes, contadores)
    if SIMULACAO:
        print("\nSIMULACAO=True — cada linha fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha alterada foi commitada.")
    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
