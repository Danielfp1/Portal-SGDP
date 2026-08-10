"""
Popula SGDP_USUARIOS_SEI a partir de listar_usuarios em várias unidades SEI.

Lista usuários com perfil Básico nas unidades informadas, deduplica por
IdUsuario, cruza Nome normalizado com Servidor e grava (ou atualiza)
UsuarioSei (servidor_id, usuario_sei_id, sigla).

Fluxo:
  1. Chama listar_usuarios para cada IdUnidade.
  2. Deduplica por IdUsuario.
  3. Cruza Nome da API com Servidor (nome normalizado, match único).
  4. Insere ou atualiza UsuarioSei; conflitos e exceções vão para CSV.

Não filtra por acesso ao sistema LP. Autenticação: JWT via requests_session.

Uso:
  python app/scripts/licença_premio/popular_usuarios_sei_multi.py
    [--unidades 15916,12479,11158]
    [--dry-run]
    [--csv-saida caminho.csv]
"""

import argparse
import csv
import os
import re
import sys
from pathlib import Path

from requests.exceptions import RequestException, Timeout
from sqlalchemy import select

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.UsuarioSei import UsuarioSei

URL_LISTAR_USUARIOS = "https://sgdp.educacao.go.gov.br/api/sei_api/listar_usuarios"
UNIDADES_PADRAO = ("15916", "12479", "11158")
REQUEST_TIMEOUT = 120
ARQUIVO_CSV_PADRAO = "resultado_popular_usuarios_sei_por_unidade.csv"


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Popula UsuarioSei a partir de listar_usuarios em várias unidades SEI."
        ),
    )
    parser.add_argument(
        "--unidades",
        default=",".join(UNIDADES_PADRAO),
        help=(
            "Ids de unidade separados por vírgula "
            f"(padrão: {','.join(UNIDADES_PADRAO)})"
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Só simula e gera CSV; não grava no banco.",
    )
    parser.add_argument(
        "--csv-saida",
        default="",
        help=(
            "Caminho do CSV de exceções "
            f"(padrão: mesmo diretório do script / {ARQUIVO_CSV_PADRAO})"
        ),
    )
    return parser.parse_args()


def parse_unidades(raw: str) -> list[str]:
    unidades = []
    vistos = set()
    for parte in str(raw).split(","):
        id_unidade = parte.strip()
        if not id_unidade:
            continue
        if id_unidade in vistos:
            continue
        vistos.add(id_unidade)
        unidades.append(id_unidade)
    if not unidades:
        raise SystemExit("Informe ao menos uma unidade em --unidades.")
    return unidades


def normalizar_nome(s: str | None) -> str:
    if not s:
        return ""
    texto = " ".join(str(s).strip().split())
    return texto.casefold()


def parse_id_usuario(val) -> int | None:
    """
    Valida e converte IdUsuario da API para inteiro; retorna None se inválido.
    """
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    if not re.fullmatch(r"\d+", s):
        return None
    return int(s)


def buscar_usuarios_sei(id_unidade: str) -> list:
    """
    Consulta a API listar_usuarios e devolve a lista de usuários da unidade.
    """
    payload = {"IdUnidade": id_unidade, "IdUsuario": ""}
    try:
        resp = requests_session.post(
            URL_LISTAR_USUARIOS, json=payload, timeout=REQUEST_TIMEOUT
        )
        resp.raise_for_status()
        data = resp.json()
    except (RequestException, Timeout) as exc:
        raise SystemExit(
            f"Erro HTTP ao chamar listar_usuarios (unidade {id_unidade}): {exc}"
        ) from exc
    except ValueError as exc:
        raise SystemExit(
            f"Resposta não é JSON válido (unidade {id_unidade}): {exc}"
        ) from exc

    if data.get("status") != "success":
        raise SystemExit(
            f"API retornou status diferente de success "
            f"(unidade {id_unidade}): {data!r}"
        )
    lista = data.get("data")
    if lista is None:
        raise SystemExit(f"Resposta sem campo 'data' (unidade {id_unidade}): {data!r}")
    if not isinstance(lista, list):
        raise SystemExit(
            f"Campo 'data' não é lista (unidade {id_unidade}): {data!r}"
        )
    return lista


def indice_servidores_por_nome() -> dict[str, list[dict]]:
    """
    Monta um índice nome normalizado → lista de candidatos em Servidor.
    """
    stmt = select(Servidor.id, Servidor.nome, Servidor.cpf)
    rows = db.session.execute(stmt).all()
    por_nome: dict[str, list[dict]] = {}
    for row in rows:
        chave = normalizar_nome(row.nome)
        if not chave:
            continue
        por_nome.setdefault(chave, []).append(
            {"id": row.id, "nome": row.nome or "", "cpf": row.cpf or ""}
        )
    return por_nome


def indice_usuario_sei_existente() -> tuple[dict[int, UsuarioSei], dict[int, UsuarioSei]]:
    """
    Carrega UsuarioSei de uma vez: por servidor_id e por usuario_sei_id.
    """
    rows = db.session.query(UsuarioSei).all()
    por_servidor: dict[int, UsuarioSei] = {}
    por_id_sei: dict[int, UsuarioSei] = {}
    for row in rows:
        por_servidor[row.servidor_id] = row
        por_id_sei[row.usuario_sei_id] = row
    return por_servidor, por_id_sei


def formatar_candidatos_cpf(candidatos: list[dict]) -> str:
    partes = []
    for item in candidatos:
        partes.append(f"id={item['id']} cpf={item['cpf']}")
    return " | ".join(partes)


def deduplicar_por_id_usuario(
    usuarios_por_unidade: dict[str, list],
) -> tuple[list[dict], dict[str, int], int]:
    """
    Une listas por unidade e deduplica por IdUsuario.

    Retorna (lista_deduplicada, totais_por_unidade, ignorados_id_invalido).
    """
    totais_por_unidade: dict[str, int] = {}
    por_id: dict[int, dict] = {}
    ignorados_id = 0

    for id_unidade, lista in usuarios_por_unidade.items():
        totais_por_unidade[id_unidade] = len(lista)
        for item in lista:
            item = item or {}
            nome_api = item.get("Nome") or ""
            sigla = str(item.get("Sigla") or "").strip()
            id_usuario = parse_id_usuario(item.get("IdUsuario"))
            if id_usuario is None:
                ignorados_id += 1
                print(
                    f"  Ignorado (IdUsuario inválido ou vazio) "
                    f"[unidade {id_unidade}]: Nome={nome_api!r} Sigla={sigla!r}",
                    flush=True,
                )
                continue
            if id_usuario in por_id:
                continue
            por_id[id_usuario] = {
                "nome_api": nome_api,
                "id_usuario_sei": id_usuario,
                "sigla": sigla,
                "unidade_origem": id_unidade,
            }

    return list(por_id.values()), totais_por_unidade, ignorados_id


def escrever_csv_excecoes(caminho: Path, excecoes: list[dict]) -> int:
    """
    Escreve CSV de exceções/conflitos; retorna quantidade de linhas.
    """
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(
            arquivo,
            fieldnames=[
                "nome_api",
                "id_usuario_sei",
                "sigla",
                "motivo",
                "candidatos_cpf",
                "unidade_origem",
            ],
            delimiter=";",
        )
        writer.writeheader()
        for row in excecoes:
            writer.writerow(
                {
                    "nome_api": row.get("nome_api") or "",
                    "id_usuario_sei": row.get("id_usuario_sei") or "",
                    "sigla": row.get("sigla") or "",
                    "motivo": row.get("motivo") or "",
                    "candidatos_cpf": row.get("candidatos_cpf") or "",
                    "unidade_origem": row.get("unidade_origem") or "",
                }
            )
    return len(excecoes)


def processar_usuarios(
    usuarios: list[dict],
    por_nome: dict[str, list[dict]],
    por_servidor: dict[int, UsuarioSei],
    por_id_sei: dict[int, UsuarioSei],
    dry_run: bool,
) -> tuple[int, int, list[dict]]:
    """
    Faz match e upsert (ou só simula). Retorna inseridos, atualizados, exceções.
    """
    inseridos = 0
    atualizados = 0
    excecoes: list[dict] = []

    for item in usuarios:
        nome_api = item["nome_api"]
        id_usuario = item["id_usuario_sei"]
        sigla = item["sigla"]
        unidade_origem = item["unidade_origem"]
        chave = normalizar_nome(nome_api)
        candidatos = por_nome.get(chave, [])

        if len(candidatos) == 0:
            excecoes.append(
                {
                    "nome_api": nome_api,
                    "id_usuario_sei": id_usuario,
                    "sigla": sigla,
                    "motivo": "nome_nao_encontrado",
                    "candidatos_cpf": "",
                    "unidade_origem": unidade_origem,
                }
            )
            continue

        if len(candidatos) > 1:
            excecoes.append(
                {
                    "nome_api": nome_api,
                    "id_usuario_sei": id_usuario,
                    "sigla": sigla,
                    "motivo": "homonimo",
                    "candidatos_cpf": formatar_candidatos_cpf(candidatos),
                    "unidade_origem": unidade_origem,
                }
            )
            continue

        servidor_id = candidatos[0]["id"]
        existente_servidor = por_servidor.get(servidor_id)
        existente_id_sei = por_id_sei.get(id_usuario)

        if (
            existente_id_sei is not None
            and existente_id_sei.servidor_id != servidor_id
        ):
            excecoes.append(
                {
                    "nome_api": nome_api,
                    "id_usuario_sei": id_usuario,
                    "sigla": sigla,
                    "motivo": "conflito_usuario_sei_id",
                    "candidatos_cpf": (
                        f"servidor_alvo={servidor_id} "
                        f"servidor_atual={existente_id_sei.servidor_id}"
                    ),
                    "unidade_origem": unidade_origem,
                }
            )
            continue

        if existente_servidor is not None:
            if not dry_run:
                existente_servidor.usuario_sei_id = id_usuario
                existente_servidor.sigla = sigla
            atualizados += 1
            por_id_sei[id_usuario] = existente_servidor
            continue

        if dry_run:
            inseridos += 1
            continue

        novo = UsuarioSei(
            servidor_id=servidor_id,
            usuario_sei_id=id_usuario,
            sigla=sigla,
        )
        db.session.add(novo)
        por_servidor[servidor_id] = novo
        por_id_sei[id_usuario] = novo
        inseridos += 1

    return inseridos, atualizados, excecoes


def main():
    """
    Orquestra listagem multi-unidade, match com Servidor e gravação em UsuarioSei.
    """
    args = parse_args()
    unidades = parse_unidades(args.unidades)
    caminho_csv = (
        Path(args.csv_saida)
        if args.csv_saida
        else Path(__file__).resolve().parent / ARQUIVO_CSV_PADRAO
    )

    app = create_context()
    with app.app_context():
        print(f"Unidades: {', '.join(unidades)}")
        print(f"Endpoint: {URL_LISTAR_USUARIOS}")
        print("Autenticação: requests_session (app.config.requests)")
        if args.dry_run:
            print("Modo: dry-run (não grava no banco)")

        por_nome = indice_servidores_por_nome()
        por_servidor, por_id_sei = indice_usuario_sei_existente()

        usuarios_por_unidade: dict[str, list] = {}
        for id_unidade in unidades:
            print(f"Consultando unidade {id_unidade}...", flush=True)
            usuarios_por_unidade[id_unidade] = buscar_usuarios_sei(id_unidade)
            print(
                f"  Retornados: {len(usuarios_por_unidade[id_unidade])}",
                flush=True,
            )

        usuarios, totais_por_unidade, ignorados_id = deduplicar_por_id_usuario(
            usuarios_por_unidade
        )
        total_bruto = sum(totais_por_unidade.values())

        inseridos, atualizados, excecoes = processar_usuarios(
            usuarios,
            por_nome,
            por_servidor,
            por_id_sei,
            dry_run=args.dry_run,
        )

        if not args.dry_run and (inseridos > 0 or atualizados > 0):
            try:
                db.session.commit()
            except Exception as exc:
                db.session.rollback()
                raise SystemExit(f"Falha ao gravar no banco: {exc}") from exc

        total_csv = escrever_csv_excecoes(caminho_csv, excecoes)

        print("\n--- Resumo ---")
        print(f"Total bruto (todas as unidades): {total_bruto}")
        for id_unidade, total in totais_por_unidade.items():
            print(f"  Unidade {id_unidade}: {total}")
        print(f"Únicos após dedupe por IdUsuario: {len(usuarios)}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Ignorados (IdUsuario inválido/vazio): {ignorados_id}")
        print(f"Exceções no CSV: {total_csv}")
        print(f"Arquivo CSV: {caminho_csv}")
        if args.dry_run:
            print("(dry-run: nenhuma alteração persistida)")


if __name__ == "__main__":
    main()
