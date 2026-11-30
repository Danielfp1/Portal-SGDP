"""
Remove bloco_despacho_concessorio e evento_despacho_concessorio
de SGDP_SISTEMA_LP_PROCESSOS.eventos_json.

Só entra processo atribuído a analista cujo SGDP_SERVIDORES.id está em
SERVIDOR_IDS. Atribuição = analista_id do processo. Vigente e invalidado
entram. As outras chaves não mudam.

Sem --aplicar, grava o backup e lista. Com --aplicar, confere o arquivo
e apaga as duas chaves, uma linha por commit.

--restaurar devolve só as chaves que o backup tirou, com o valor da época.
Não recoloca o eventos_json inteiro.

Exemplo:
    python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py
    python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py --aplicar
    python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py --restaurar app/scripts/licença_premio/backup_concessorio_atribuidos_YYYYMMDD_HHMMSS.json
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
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP

CHAVES = (
    "bloco_despacho_concessorio",
    "evento_despacho_concessorio",
)
SERVIDOR_IDS = (32763, 25741, 35416)


@dataclass(frozen=True)
class Alvo:
    processo_id: int
    processo: str
    analista_id: int
    servidor_id: int
    chaves: dict[str, Any]
    eventos: dict[str, Any]


@dataclass(frozen=True)
class LinhaBackup:
    processo_id: int
    processo: str
    chaves: dict[str, Any]


@dataclass(frozen=True)
class Argumentos:
    aplicar: bool
    restaurar: str | None


def texto_valor(valor: Any) -> str:
    if valor is None:
        return "null"
    return json.dumps(valor, ensure_ascii=False)


def soltar_leitura() -> None:
    """Fecha o SELECT. Backup e gravação ficam fora dessa leitura."""
    db.session.rollback()


def chaves_presentes(eventos: dict[str, Any]) -> dict[str, Any]:
    """Só as duas chaves que existem no JSON, com o valor atual."""
    return {
        chave: copy.deepcopy(eventos[chave])
        for chave in CHAVES
        if chave in eventos
    }


def montar_alvos() -> tuple[list[Alvo], dict[str, int]]:
    """
    Lê os processos atribuídos aos três servidores e fecha a leitura.
    Alvo = JSON objeto com pelo menos uma das duas chaves.
    """
    linhas = (
        db.session.query(
            ProcessoLP.id,
            ProcessoLP.processo,
            ProcessoLP.analista_id,
            ProcessoLP.eventos_json,
            Usuario.servidor_id,
        )
        .join(Usuario, Usuario.id == ProcessoLP.analista_id)
        .filter(Usuario.servidor_id.in_(SERVIDOR_IDS))
        .all()
    )
    contadores = {
        "linhas": len(linhas),
        "sem_json": 0,
        "sem_chaves": 0,
        "a_limpar": 0,
    }
    for servidor_id in SERVIDOR_IDS:
        contadores[f"servidor_{servidor_id}"] = 0
    alvos: list[Alvo] = []
    for processo_id, numero, analista_id, eventos, servidor_id in linhas:
        contadores[f"servidor_{int(servidor_id)}"] += 1
        if not isinstance(eventos, dict):
            contadores["sem_json"] += 1
            continue
        presentes = chaves_presentes(eventos)
        if not presentes:
            contadores["sem_chaves"] += 1
            continue
        contadores["a_limpar"] += 1
        alvos.append(
            Alvo(
                processo_id=int(processo_id),
                processo=(numero or "").strip(),
                analista_id=int(analista_id),
                servidor_id=int(servidor_id),
                chaves=presentes,
                eventos=copy.deepcopy(eventos),
            )
        )
    alvos.sort(key=lambda item: (item.servidor_id, item.processo, item.processo_id))
    soltar_leitura()
    return alvos, contadores


def caminho_do_backup() -> str:
    """Arquivo novo ao lado do script, com data e hora no nome."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome = f"backup_concessorio_atribuidos_{marca}.json"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), nome)


def montar_backup(alvos: list[Alvo]) -> dict[str, Any]:
    """Cópia do eventos_json e das duas chaves, antes de qualquer update."""
    return {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "tabela": "SGDP_SISTEMA_LP_PROCESSOS",
        "chaves_removidas": list(CHAVES),
        "servidor_ids": list(SERVIDOR_IDS),
        "linhas": [
            {
                "id": alvo.processo_id,
                "processo": alvo.processo,
                "analista_id": alvo.analista_id,
                "servidor_id": alvo.servidor_id,
                "chaves": alvo.chaves,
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
        partes = [
            f"{chave}={texto_valor(valor)}"
            for chave, valor in alvo.chaves.items()
        ]
        print(
            f"  servidor_id={alvo.servidor_id} analista_id={alvo.analista_id} "
            f"{alvo.processo or '(sem número)'} id={alvo.processo_id} "
            + " ".join(partes),
            flush=True,
        )


def gravar_linha(alvo: Alvo) -> str:
    """
    Apaga as chaves cujo valor ainda é o do backup.
    Devolve gravado, sumiu, json_invalido, ja_limpo ou chave_mudou.
    """
    processo = db.session.get(ProcessoLP, alvo.processo_id)
    if processo is None:
        return "sumiu"
    eventos_atuais = processo.eventos_json
    if not isinstance(eventos_atuais, dict):
        return "json_invalido"
    for chave, valor in alvo.chaves.items():
        if chave not in eventos_atuais:
            continue
        if eventos_atuais[chave] != valor:
            return "chave_mudou"

    eventos = copy.deepcopy(eventos_atuais)
    removeu = False
    for chave in alvo.chaves:
        if chave not in eventos:
            continue
        del eventos[chave]
        removeu = True
    if not removeu:
        return "ja_limpo"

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
    rotulos = [
        ("linhas", "Processos atribuídos aos três servidores"),
        ("sem_json", "Sem JSON ou JSON que não é objeto"),
        ("sem_chaves", "Sem as duas chaves"),
        ("a_limpar", "Alvo do backup"),
        ("gravados", "Chaves removidas nesta execução"),
        ("ja_limpo", "Chaves já ausentes na gravação"),
        ("chave_mudou", "Valor mudou depois do backup"),
        ("sumiu", "Linha sumiu na gravação"),
        ("json_invalido", "JSON deixou de ser objeto"),
    ]
    for servidor_id in SERVIDOR_IDS:
        rotulos.append((f"servidor_{servidor_id}", f"Processos do servidor {servidor_id}"))
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")
    print(f"Aplicar: {aplicar_gravacao}")


def ler_argumentos() -> Argumentos:
    """Sem --aplicar o script só grava o backup. --restaurar devolve as chaves."""
    parser = argparse.ArgumentParser(
        description=(
            "Remove bloco_despacho_concessorio e evento_despacho_concessorio "
            "dos processos atribuídos aos servidores 32763, 25741 e 35416."
        )
    )
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Remove as chaves depois de gravar e conferir o backup.",
    )
    parser.add_argument(
        "--restaurar",
        metavar="ARQUIVO",
        help="Devolve as duas chaves com o valor de cada linha do JSON.",
    )
    args = parser.parse_args()
    return Argumentos(aplicar=args.aplicar, restaurar=args.restaurar)


def linha_do_backup(linha: Any) -> LinhaBackup:
    """Uma linha do JSON. Exige id, processo e as chaves salvas."""
    if not isinstance(linha, dict):
        raise RuntimeError("Linha do backup inválida. Nada foi alterado.")
    if "id" not in linha or "chaves" not in linha:
        raise RuntimeError("Linha do backup sem id ou chaves. Nada foi alterado.")
    processo_id = linha["id"]
    if isinstance(processo_id, bool) or not isinstance(processo_id, int):
        raise RuntimeError(f"Id inválido no backup: {processo_id!r}. Nada foi alterado.")
    chaves = linha["chaves"]
    if not isinstance(chaves, dict) or not chaves:
        raise RuntimeError(f"Chaves inválidas no id {processo_id}. Nada foi alterado.")
    if any(chave not in CHAVES for chave in chaves):
        raise RuntimeError(f"Chave inesperada no id {processo_id}. Nada foi alterado.")
    processo = linha.get("processo") or ""
    if not isinstance(processo, str):
        processo = str(processo)
    return LinhaBackup(
        processo_id=processo_id,
        processo=processo.strip(),
        chaves=copy.deepcopy(chaves),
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
    Recoloca cada chave ausente com o valor do backup.
    Devolve gravado, ja_restaurado, chave_diferente, processo_diferente,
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

    eventos = copy.deepcopy(eventos_atuais)
    alterou = False
    for chave, valor in linha.chaves.items():
        if chave not in eventos:
            eventos[chave] = copy.deepcopy(valor)
            alterou = True
            continue
        if eventos[chave] != valor:
            return "chave_diferente"
    if not alterou:
        return "ja_restaurado"

    processo.eventos_json = eventos
    flag_modified(processo, "eventos_json")
    processo.atualizado_em = datetime.now()
    return "gravado"


def restaurar(caminho: str) -> None:
    """Uma transação por linha. Grava a chave quando ela está ausente."""
    linhas = carregar_linhas_backup(caminho)
    soltar_leitura()
    contadores = {
        "linhas": len(linhas),
        "gravados": 0,
        "ja_restaurado": 0,
        "chave_diferente": 0,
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
            f"{linha.processo or '(sem número)'}",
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
        ("gravados", "Chaves restauradas"),
        ("ja_restaurado", "Já estavam com o valor do backup"),
        ("chave_diferente", "Chave atual diferente do backup"),
        ("processo_diferente", "Número do processo diferente do backup"),
        ("sumiu", "Linha sumiu"),
        ("json_invalido", "JSON deixou de ser objeto"),
    )
    for chave, rotulo in rotulos:
        print(f"{rotulo}: {contadores[chave]}")


def limpar() -> None:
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
    contadores["chave_mudou"] = 0
    contadores["sumiu"] = 0
    contadores["json_invalido"] = 0

    print(f"Servidores: {', '.join(str(item) for item in SERVIDOR_IDS)}")
    print(f"Processos atribuídos: {contadores['linhas']}")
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
        print("Nada foi alterado no banco. Rode de novo com --aplicar para remover as chaves.")
        imprimir_resumo(contadores, aplicar_gravacao)
        return

    aplicar(alvos, contadores)
    print("\nCada linha alterada foi commitada.")
    imprimir_resumo(contadores, aplicar_gravacao)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        try:
            limpar()
        except RuntimeError as erro:
            print(f"Falha: {erro}", file=sys.stderr)
            sys.exit(1)
