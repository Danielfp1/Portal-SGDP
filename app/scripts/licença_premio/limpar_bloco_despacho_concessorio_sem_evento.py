"""
Remove bloco_despacho_concessorio de SGDP_SISTEMA_LP_PROCESSOS.eventos_json
quando evento_despacho_concessorio é "" ou null.

A chave do evento precisa existir. Chave ausente fica de fora.
Entra linha vigente e invalidada. JSON nulo ou que não é objeto fica de fora.
Não cria tabela no banco: o backup é um JSON ao lado deste script.

Sem --aplicar, grava o backup e lista. Com --aplicar, confere o arquivo
e só então apaga a chave, uma linha por commit.

--restaurar devolve a chave com o valor gravado em cada linha do JSON.
Não recoloca o eventos_json inteiro. Uma linha por commit.

Exemplo:
    python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py
    python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py --aplicar
    python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py --restaurar app/scripts/licença_premio/backup_bloco_despacho_concessorio_20261124_145258.json
"""

from __future__ import annotations

import argparse
import copy
import json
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

CHAVE_BLOCO = "bloco_despacho_concessorio"
CHAVE_EVENTO = "evento_despacho_concessorio"


@dataclass(frozen=True)
class Alvo:
    processo_id: int
    processo: str
    bloco: Any
    evento: Any
    eventos: dict[str, Any]


@dataclass(frozen=True)
class LinhaBackup:
    processo_id: int
    processo: str
    bloco: Any


@dataclass(frozen=True)
class Argumentos:
    aplicar: bool
    restaurar: str | None


def evento_vazio_ou_nulo(eventos: dict[str, Any]) -> bool:
    """A chave existe e o valor é null ou a string vazia. Ausente não entra."""
    if CHAVE_EVENTO not in eventos:
        return False
    valor = eventos[CHAVE_EVENTO]
    if valor is None:
        return True
    return isinstance(valor, str) and valor == ""


def deve_limpar(eventos: Any) -> bool:
    """Tem a chave do bloco e o evento concessório vazio ou null."""
    if not isinstance(eventos, dict):
        return False
    if CHAVE_BLOCO not in eventos:
        return False
    return evento_vazio_ou_nulo(eventos)


def texto_valor(valor: Any) -> str:
    if valor is None:
        return "null"
    return json.dumps(valor, ensure_ascii=False)


def soltar_leitura() -> None:
    """Fecha o SELECT. Backup e gravação ficam fora dessa leitura."""
    db.session.rollback()


def montar_alvos() -> tuple[list[Alvo], dict[str, int]]:
    """
    Lê a tabela e fecha a leitura.
    Alvo = bloco presente e evento concessório igual a "" ou null.
    """
    linhas = db.session.query(
        ProcessoLP.id,
        ProcessoLP.processo,
        ProcessoLP.eventos_json,
    ).all()
    contadores = {
        "linhas": len(linhas),
        "sem_json": 0,
        "sem_bloco": 0,
        "evento_ausente": 0,
        "evento_preenchido": 0,
        "a_limpar": 0,
    }
    alvos: list[Alvo] = []
    for processo_id, numero, eventos in linhas:
        if not isinstance(eventos, dict):
            contadores["sem_json"] += 1
            continue
        if CHAVE_BLOCO not in eventos:
            contadores["sem_bloco"] += 1
            continue
        if CHAVE_EVENTO not in eventos:
            contadores["evento_ausente"] += 1
            continue
        if not evento_vazio_ou_nulo(eventos):
            contadores["evento_preenchido"] += 1
            continue
        contadores["a_limpar"] += 1
        alvos.append(
            Alvo(
                processo_id=int(processo_id),
                processo=(numero or "").strip(),
                bloco=copy.deepcopy(eventos[CHAVE_BLOCO]),
                evento=copy.deepcopy(eventos[CHAVE_EVENTO]),
                eventos=copy.deepcopy(eventos),
            )
        )
    alvos.sort(key=lambda item: (item.processo, item.processo_id))
    soltar_leitura()
    return alvos, contadores


def caminho_do_backup() -> str:
    """Arquivo novo ao lado do script, com data e hora no nome."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome = f"backup_bloco_despacho_concessorio_{marca}.json"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), nome)


def montar_backup(alvos: list[Alvo]) -> dict[str, Any]:
    """Cópia integral do eventos_json de cada linha alvo, antes de qualquer update."""
    return {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "tabela": "SGDP_SISTEMA_LP_PROCESSOS",
        "chave_removida": CHAVE_BLOCO,
        "filtro": f'{CHAVE_EVENTO} é "" ou null',
        "linhas": [
            {
                "id": alvo.processo_id,
                "processo": alvo.processo,
                CHAVE_BLOCO: alvo.bloco,
                CHAVE_EVENTO: alvo.evento,
                "eventos_json": alvo.eventos,
            }
            for alvo in alvos
        ],
    }


def gravar_backup(alvos: list[Alvo], caminho: str) -> None:
    """Grava o JSON no disco. Falha aqui impede o update."""
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(montar_backup(alvos), arquivo, ensure_ascii=False, indent=2, default=str)
        arquivo.write("\n")


def conferir_backup(caminho: str, alvos: list[Alvo]) -> None:
    """Recusa a limpeza se o arquivo não tiver cada linha alvo com o JSON inteiro."""
    if not os.path.isfile(caminho) or os.path.getsize(caminho) == 0:
        raise RuntimeError(f"Backup não foi gravado: {caminho}")
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            gravado = json.load(arquivo)
    except json.JSONDecodeError as erro:
        raise RuntimeError(f"Backup ilegível: {caminho}") from erro
    linhas = gravado.get("linhas")
    if not isinstance(linhas, list) or len(linhas) != len(alvos):
        raise RuntimeError(
            f"Backup com {len(linhas) if isinstance(linhas, list) else 0} linha(s); "
            f"a leitura tinha {len(alvos)}. Nada foi alterado."
        )
    por_id = {alvo.processo_id: alvo for alvo in alvos}
    for linha in linhas:
        alvo = por_id.get(linha.get("id"))
        if alvo is None or linha.get("eventos_json") != alvo.eventos:
            raise RuntimeError(
                f"Backup divergente no id {linha.get('id')}. Nada foi alterado."
            )


def imprimir_plano(alvos: list[Alvo]) -> None:
    for alvo in alvos:
        print(
            f"  {alvo.processo or '(sem número)'} id={alvo.processo_id} "
            f"{CHAVE_EVENTO}={texto_valor(alvo.evento)} "
            f"{CHAVE_BLOCO}={texto_valor(alvo.bloco)}",
            flush=True,
        )


def gravar_linha(alvo: Alvo) -> str:
    """
    Apaga a chave do bloco se o evento continuar "" ou null
    e o valor do bloco for o mesmo do backup.
    Devolve gravado, sumiu, json_invalido, ja_limpo ou bloco_mudou.
    """
    processo = db.session.get(ProcessoLP, alvo.processo_id)
    if processo is None:
        return "sumiu"
    eventos_atuais = processo.eventos_json
    if not isinstance(eventos_atuais, dict):
        return "json_invalido"
    if not deve_limpar(eventos_atuais):
        return "ja_limpo"
    if eventos_atuais[CHAVE_BLOCO] != alvo.bloco:
        return "bloco_mudou"

    eventos = copy.deepcopy(eventos_atuais)
    del eventos[CHAVE_BLOCO]
    processo.eventos_json = eventos
    flag_modified(processo, "eventos_json")
    processo.atualizado_em = datetime.now()
    return "gravado"


def aplicar(alvos: list[Alvo], contadores: dict[str, int]) -> None:
    """Uma transação por linha, depois do backup conferido."""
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
                contadores[situacao] += 1
                print(f"      → {situacao}", flush=True)
                continue
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            raise
        contadores["gravados"] += 1
        print("      → gravado", flush=True)


def imprimir_resumo(contadores: dict[str, int], aplicar_gravacao: bool) -> None:
    print("\n=== Resumo ===")
    rotulos = (
        ("linhas", "Linhas na tabela"),
        ("sem_json", "Sem JSON ou JSON que não é objeto"),
        ("sem_bloco", "Sem a chave do bloco"),
        ("evento_ausente", "Bloco presente e evento concessório ausente"),
        ("evento_preenchido", "Bloco presente e evento concessório preenchido"),
        ("a_limpar", "Alvo do backup"),
        ("gravados", "Chave removida nesta execução"),
        ("ja_limpo", "Deixou de atender o filtro antes da gravação"),
        ("bloco_mudou", "Bloco mudou depois do backup"),
        ("sumiu", "Linha sumiu na gravação"),
        ("json_invalido", "JSON deixou de ser objeto"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"Aplicar: {aplicar_gravacao}")


def ler_argumentos() -> Argumentos:
    """Sem --aplicar o script só grava o backup. --restaurar devolve a chave."""
    parser = argparse.ArgumentParser(
        description=(
            "Copia as linhas alvo para JSON e, com --aplicar, remove "
            "bloco_despacho_concessorio quando o evento concessório é vazio ou null. "
            "Com --restaurar, devolve a chave a partir de um JSON de backup."
        )
    )
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Remove a chave depois de gravar e conferir o backup.",
    )
    parser.add_argument(
        "--restaurar",
        metavar="ARQUIVO",
        help="Devolve bloco_despacho_concessorio com o valor de cada linha do JSON.",
    )
    args = parser.parse_args()
    return Argumentos(aplicar=args.aplicar, restaurar=args.restaurar)


def linha_do_backup(linha: Any) -> LinhaBackup:
    """Uma linha do JSON. Exige id e o valor do bloco. Falha antes de qualquer update."""
    if not isinstance(linha, dict):
        raise RuntimeError("Linha do backup inválida. Nada foi alterado.")
    if "id" not in linha or CHAVE_BLOCO not in linha:
        raise RuntimeError("Linha do backup sem id ou bloco. Nada foi alterado.")
    processo_id = linha["id"]
    if isinstance(processo_id, bool) or not isinstance(processo_id, int):
        raise RuntimeError(f"Id inválido no backup: {processo_id!r}. Nada foi alterado.")
    processo = linha.get("processo") or ""
    if not isinstance(processo, str):
        processo = str(processo)
    return LinhaBackup(
        processo_id=processo_id,
        processo=processo.strip(),
        bloco=copy.deepcopy(linha[CHAVE_BLOCO]),
    )


def carregar_linhas_backup(caminho: str) -> list[LinhaBackup]:
    """Lê o JSON de backup. Não abre transação no banco."""
    if not os.path.isfile(caminho) or os.path.getsize(caminho) == 0:
        raise RuntimeError(f"Backup não encontrado: {caminho}")
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            gravado = json.load(arquivo)
    except json.JSONDecodeError as erro:
        raise RuntimeError(f"Backup ilegível: {caminho}") from erro
    if gravado.get("tabela") not in (None, "SGDP_SISTEMA_LP_PROCESSOS"):
        raise RuntimeError("Backup de outra tabela. Nada foi alterado.")
    linhas = gravado.get("linhas")
    if not isinstance(linhas, list):
        raise RuntimeError("Backup sem a lista de linhas. Nada foi alterado.")
    saida: list[LinhaBackup] = []
    vistos: set[int] = set()
    for linha in linhas:
        item = linha_do_backup(linha)
        if item.processo_id in vistos:
            raise RuntimeError(
                f"Backup com id repetido: {item.processo_id}. Nada foi alterado."
            )
        vistos.add(item.processo_id)
        saida.append(item)
    return saida


def restaurar_linha(linha: LinhaBackup) -> str:
    """
    Recoloca a chave do bloco com o valor do backup.
    Devolve gravado, ja_restaurado, bloco_diferente, processo_diferente,
    sumiu ou json_invalido.
    """
    processo = db.session.get(ProcessoLP, linha.processo_id)
    if processo is None:
        return "sumiu"
    if (processo.processo or "").strip() != linha.processo:
        return "processo_diferente"
    eventos_atuais = processo.eventos_json
    if not isinstance(eventos_atuais, dict):
        return "json_invalido"
    if CHAVE_BLOCO in eventos_atuais:
        if eventos_atuais[CHAVE_BLOCO] == linha.bloco:
            return "ja_restaurado"
        return "bloco_diferente"

    eventos = copy.deepcopy(eventos_atuais)
    eventos[CHAVE_BLOCO] = copy.deepcopy(linha.bloco)
    processo.eventos_json = eventos
    flag_modified(processo, "eventos_json")
    processo.atualizado_em = datetime.now()
    return "gravado"


def restaurar(caminho: str) -> None:
    """Uma transação por linha. Só grava a chave quando ela está ausente."""
    linhas = carregar_linhas_backup(caminho)
    soltar_leitura()
    contadores = {
        "linhas": len(linhas),
        "gravados": 0,
        "ja_restaurado": 0,
        "bloco_diferente": 0,
        "processo_diferente": 0,
        "sumiu": 0,
        "json_invalido": 0,
    }
    print(f"Backup: {caminho}")
    print(f"Linhas no backup: {len(linhas)}")
    if not linhas:
        imprimir_resumo_restauracao(contadores)
        return

    total = len(linhas)
    for indice, linha in enumerate(linhas, start=1):
        print(
            f"  [{indice}/{total}] id={linha.processo_id} "
            f"{linha.processo or '(sem número)'} "
            f"{CHAVE_BLOCO}={texto_valor(linha.bloco)}",
            flush=True,
        )
        try:
            situacao = restaurar_linha(linha)
            if situacao != "gravado":
                db.session.rollback()
                contadores[situacao] += 1
                print(f"      → {situacao}", flush=True)
                continue
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            raise
        contadores["gravados"] += 1
        print("      → gravado", flush=True)

    print("\nCada linha alterada foi commitada.")
    imprimir_resumo_restauracao(contadores)


def imprimir_resumo_restauracao(contadores: dict[str, int]) -> None:
    print("\n=== Resumo ===")
    rotulos = (
        ("linhas", "Linhas no backup"),
        ("gravados", "Chave restaurada"),
        ("ja_restaurado", "Já estava com o valor do backup"),
        ("bloco_diferente", "Bloco atual diferente do backup"),
        ("processo_diferente", "Número do processo diferente do backup"),
        ("sumiu", "Linha sumiu"),
        ("json_invalido", "JSON deixou de ser objeto"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")


def main() -> None:
    argumentos = ler_argumentos()
    if argumentos.aplicar and argumentos.restaurar:
        raise RuntimeError("--aplicar e --restaurar não rodam juntos.")
    if argumentos.restaurar:
        restaurar(argumentos.restaurar)
        return

    aplicar_gravacao = argumentos.aplicar
    alvos, contadores = montar_alvos()
    contadores["gravados"] = 0
    contadores["ja_limpo"] = 0
    contadores["bloco_mudou"] = 0
    contadores["sumiu"] = 0
    contadores["json_invalido"] = 0

    print(f"Linhas na tabela: {contadores['linhas']}")
    print(f"A limpar: {contadores['a_limpar']}")
    imprimir_plano(alvos)

    if not alvos:
        imprimir_resumo(contadores, aplicar_gravacao)
        print("Nenhuma linha para backup.")
        return

    caminho = caminho_do_backup()
    gravar_backup(alvos, caminho)
    conferir_backup(caminho, alvos)
    print(f"Backup: {caminho}")

    if not aplicar_gravacao:
        print("Nada foi alterado no banco. Rode de novo com --aplicar para remover a chave.")
        imprimir_resumo(contadores, aplicar_gravacao)
        return

    aplicar(alvos, contadores)
    print("\nCada linha alterada foi commitada.")
    imprimir_resumo(contadores, aplicar_gravacao)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        try:
            main()
        except RuntimeError as erro:
            print(f"Falha: {erro}", file=sys.stderr)
            sys.exit(1)
