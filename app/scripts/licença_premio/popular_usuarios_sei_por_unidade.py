"""
Popula SGDP_USUARIOS_SEI a partir de listar_usuarios em várias unidades SEI.

Lista usuários nas unidades informadas, deduplica por IdUsuario e grava
ou atualiza UsuarioSei (servidor_id, usuario_sei_id, sigla).

Ordem, para cada pessoa do SEI:
  1. IdUsuario já gravado: atualiza a sigla e não troca o servidor.
  2. Sigla única já gravada: atualiza o IdUsuario.
  3. Nome único em Servidor: insere ou atualiza o vínculo.
  4. Sem match único, ou sigla de outra pessoa: não grava.

Não filtra por acesso ao sistema LP. Autenticação: JWT via requests_session.

Uso:
  python app/scripts/licença_premio/popular_usuarios_sei_por_unidade.py
    [--unidades 15916,12479,11158]
    [--dry-run]
    [--csv-saida caminho.csv]
"""

import argparse
import csv
import os
import re
import sys
from dataclasses import dataclass, field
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
AMBIGUO = object()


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


def normalizar_sigla(sigla: str | None) -> str:
    return " ".join(str(sigla or "").strip().split()).casefold()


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


def indice_usuario_sei_existente() -> tuple[
    dict[int, UsuarioSei],
    dict[int, UsuarioSei],
    dict[str, UsuarioSei | object],
]:
    """
    Carrega UsuarioSei de uma vez: por servidor, por id do SEI e por sigla.

    Sigla repetida em pessoas diferentes fica ambígua e não é usada no match.
    """
    rows = db.session.query(UsuarioSei).all()
    por_servidor: dict[int, UsuarioSei] = {}
    por_id_sei: dict[int, UsuarioSei] = {}
    por_sigla: dict[str, UsuarioSei | object] = {}
    for row in rows:
        por_servidor[row.servidor_id] = row
        if row.usuario_sei_id is not None:
            por_id_sei[row.usuario_sei_id] = row
        chave = normalizar_sigla(row.sigla)
        if not chave:
            continue
        if chave not in por_sigla:
            por_sigla[chave] = row
            continue
        if por_sigla[chave] is not row:
            por_sigla[chave] = AMBIGUO
    return por_servidor, por_id_sei, por_sigla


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


def excecao_usuario(
    item: dict,
    motivo: str,
    candidatos_cpf: str = "",
) -> dict:
    return {
        "nome_api": item["nome_api"],
        "id_usuario_sei": item["id_usuario_sei"],
        "sigla": item["sigla"],
        "motivo": motivo,
        "candidatos_cpf": candidatos_cpf,
        "unidade_origem": item["unidade_origem"],
    }


def sigla_ocupada(
    por_sigla: dict[str, UsuarioSei | object],
    sigla: str,
    row: UsuarioSei | None,
) -> bool:
    """True quando outra pessoa já usa essa sigla."""
    chave = normalizar_sigla(sigla)
    if not chave:
        return False
    atual = por_sigla.get(chave)
    return atual is not None and atual is not row


def reservar_sigla(
    por_sigla: dict[str, UsuarioSei | object],
    sigla_antiga: str | None,
    sigla_nova: str,
    row: UsuarioSei | None,
) -> None:
    """Atualiza o índice em memória depois de decidir a sigla nova."""
    antiga = normalizar_sigla(sigla_antiga)
    if antiga and row is not None and por_sigla.get(antiga) is row:
        por_sigla.pop(antiga, None)
    nova = normalizar_sigla(sigla_nova)
    if not nova:
        return
    atual = por_sigla.get(nova)
    if atual is None:
        por_sigla[nova] = row if row is not None else AMBIGUO
        return
    if row is not None and atual is row:
        return
    por_sigla[nova] = AMBIGUO


def aplicar_campos(row: UsuarioSei, id_usuario: int, sigla: str) -> tuple[bool, str]:
    """
    Grava id e sigla quando mudaram. Sigla vazia não apaga a que já está.

    Devolve (mudou, log). O log descreve a troca de sigla.
    Em dry-run o chamador desfaz a sessão no fim.
    """
    mudou_id = row.usuario_sei_id != id_usuario
    mudou_sigla = bool(sigla) and (row.sigla or "").strip() != sigla
    if not mudou_id and not mudou_sigla:
        return False, ""
    log = ""
    if mudou_sigla:
        log = (
            f"Sigla atualizada: IdUsuario={id_usuario} "
            f"servidor_id={row.servidor_id} "
            f"{(row.sigla or '').strip()!r} -> {sigla!r}"
        )
    if mudou_id:
        row.usuario_sei_id = id_usuario
    if mudou_sigla:
        row.sigla = sigla
    return True, log


def nome_aponta_outro(candidatos: list[dict], servidor_id: int) -> bool:
    return len(candidatos) == 1 and candidatos[0]["id"] != servidor_id


@dataclass
class Contagem:
    inseridos: int = 0
    atualizados: int = 0
    inalterados: int = 0
    excecoes: list = field(default_factory=list)
    logs: list = field(default_factory=list)


def _atualizar_id_conhecido(
    item: dict,
    row: UsuarioSei,
    candidatos: list[dict],
    por_id_sei: dict[int, UsuarioSei],
    por_sigla: dict[str, UsuarioSei | object],
    contagem: Contagem,
) -> None:
    """Atualiza a sigla de quem já está ligado por IdUsuario. Não troca o servidor."""
    if sigla_ocupada(por_sigla, item["sigla"], row):
        contagem.excecoes.append(excecao_usuario(item, "conflito_sigla"))
        return
    sigla_antes = row.sigla
    mudou, log = aplicar_campos(row, item["id_usuario_sei"], item["sigla"])
    if mudou:
        reservar_sigla(por_sigla, sigla_antes, item["sigla"], row)
        por_id_sei[item["id_usuario_sei"]] = row
        contagem.atualizados += 1
        if log:
            contagem.logs.append(log)
    else:
        contagem.inalterados += 1
    if nome_aponta_outro(candidatos, row.servidor_id):
        motivo = "sigla_atualizada_nome_diverge" if mudou else "nome_diverge_do_vinculo"
        contagem.excecoes.append(
            excecao_usuario(
                item,
                motivo,
                (
                    f"servidor_vinculado={row.servidor_id} "
                    f"servidor_do_nome={candidatos[0]['id']}"
                ),
            )
        )


def _atualizar_por_sigla(
    item: dict,
    row: UsuarioSei,
    por_id_sei: dict[int, UsuarioSei],
    por_sigla: dict[str, UsuarioSei | object],
    contagem: Contagem,
) -> None:
    """Atualiza o IdUsuario da linha cuja sigla já é a do SEI."""
    sigla_antes = row.sigla
    id_antigo = row.usuario_sei_id
    mudou, log = aplicar_campos(row, item["id_usuario_sei"], item["sigla"])
    if not mudou:
        contagem.inalterados += 1
        return
    if id_antigo in por_id_sei and por_id_sei.get(id_antigo) is row:
        por_id_sei.pop(id_antigo, None)
    por_id_sei[item["id_usuario_sei"]] = row
    reservar_sigla(por_sigla, sigla_antes, item["sigla"], row)
    contagem.atualizados += 1
    if log:
        contagem.logs.append(log)


def _gravar_por_nome(
    item: dict,
    servidor_id: int,
    por_servidor: dict[int, UsuarioSei],
    por_id_sei: dict[int, UsuarioSei],
    por_sigla: dict[str, UsuarioSei | object],
    dry_run: bool,
    contagem: Contagem,
) -> None:
    """Insere ou atualiza o vínculo quando o nome do SEI casa com um único servidor."""
    existente = por_servidor.get(servidor_id)
    if existente is not None and existente.usuario_sei_id not in (None, item["id_usuario_sei"]):
        contagem.excecoes.append(
            excecao_usuario(
                item,
                "conflito_servidor",
                (
                    f"servidor_id={servidor_id} "
                    f"id_sei_atual={existente.usuario_sei_id}"
                ),
            )
        )
        return
    if sigla_ocupada(por_sigla, item["sigla"], existente):
        contagem.excecoes.append(excecao_usuario(item, "conflito_sigla"))
        return
    if existente is None:
        novo = UsuarioSei(
            servidor_id=servidor_id,
            usuario_sei_id=item["id_usuario_sei"],
            sigla=item["sigla"],
        )
        por_servidor[servidor_id] = novo
        por_id_sei[item["id_usuario_sei"]] = novo
        reservar_sigla(por_sigla, None, item["sigla"], novo)
        contagem.inseridos += 1
        if not dry_run:
            db.session.add(novo)
        return

    sigla_antes = existente.sigla
    id_antigo = existente.usuario_sei_id
    mudou, log = aplicar_campos(existente, item["id_usuario_sei"], item["sigla"])
    if not mudou:
        contagem.inalterados += 1
        return
    if id_antigo in por_id_sei and por_id_sei.get(id_antigo) is existente:
        por_id_sei.pop(id_antigo, None)
    por_id_sei[item["id_usuario_sei"]] = existente
    reservar_sigla(por_sigla, sigla_antes, item["sigla"], existente)
    contagem.atualizados += 1
    if log:
        contagem.logs.append(log)


def _sem_match_unico(
    item: dict,
    candidatos: list[dict],
    sigla_ambigua: bool,
    contagem: Contagem,
) -> None:
    if sigla_ambigua:
        contagem.excecoes.append(excecao_usuario(item, "ambiguo_sigla"))
        return
    if len(candidatos) > 1:
        contagem.excecoes.append(
            excecao_usuario(item, "homonimo", formatar_candidatos_cpf(candidatos))
        )
        return
    contagem.excecoes.append(excecao_usuario(item, "nome_nao_encontrado"))


def processar_usuarios(
    usuarios: list[dict],
    por_nome: dict[str, list[dict]],
    por_servidor: dict[int, UsuarioSei],
    por_id_sei: dict[int, UsuarioSei],
    por_sigla: dict[str, UsuarioSei | object],
    dry_run: bool,
) -> Contagem:
    """
    Atualiza UsuarioSei. Id conhecido refresca a sigla; senão sigla única; senão nome único.
    """
    contagem = Contagem()
    for item in usuarios:
        candidatos = por_nome.get(normalizar_nome(item["nome_api"]), [])
        por_id = por_id_sei.get(item["id_usuario_sei"])
        if por_id is not None:
            _atualizar_id_conhecido(
                item, por_id, candidatos, por_id_sei, por_sigla, contagem
            )
            continue

        chave_sigla = normalizar_sigla(item["sigla"])
        linha_sigla = por_sigla.get(chave_sigla) if chave_sigla else None
        if linha_sigla is AMBIGUO:
            _sem_match_unico(item, candidatos, True, contagem)
            continue
        if isinstance(linha_sigla, UsuarioSei):
            if nome_aponta_outro(candidatos, linha_sigla.servidor_id):
                contagem.excecoes.append(
                    excecao_usuario(
                        item,
                        "conflito_sigla_nome",
                        (
                            f"servidor_da_sigla={linha_sigla.servidor_id} "
                            f"servidor_do_nome={candidatos[0]['id']}"
                        ),
                    )
                )
                continue
            _atualizar_por_sigla(item, linha_sigla, por_id_sei, por_sigla, contagem)
            continue

        if len(candidatos) == 1:
            _gravar_por_nome(
                item,
                candidatos[0]["id"],
                por_servidor,
                por_id_sei,
                por_sigla,
                dry_run,
                contagem,
            )
            continue
        _sem_match_unico(item, candidatos, False, contagem)
    return contagem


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
        por_servidor, por_id_sei, por_sigla = indice_usuario_sei_existente()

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

        contagem = processar_usuarios(
            usuarios,
            por_nome,
            por_servidor,
            por_id_sei,
            por_sigla,
            dry_run=args.dry_run,
        )

        if args.dry_run:
            db.session.rollback()
        elif contagem.inseridos > 0 or contagem.atualizados > 0:
            try:
                db.session.commit()
            except Exception as exc:
                db.session.rollback()
                raise SystemExit(f"Falha ao gravar no banco: {exc}") from exc

        total_csv = escrever_csv_excecoes(caminho_csv, contagem.excecoes)

        print("\n--- Resumo ---")
        print(f"Total bruto (todas as unidades): {total_bruto}")
        for id_unidade, total in totais_por_unidade.items():
            print(f"  Unidade {id_unidade}: {total}")
        print(f"Únicos após dedupe por IdUsuario: {len(usuarios)}")
        print(f"Registros inseridos: {contagem.inseridos}")
        print(f"Registros atualizados: {contagem.atualizados}")
        print(f"Já estavam iguais: {contagem.inalterados}")
        print(f"Ignorados (IdUsuario inválido/vazio): {ignorados_id}")
        print(f"Exceções no CSV: {total_csv}")
        print(f"Arquivo CSV: {caminho_csv}")
        for linha in contagem.logs:
            print(linha)
        if args.dry_run:
            print("(dry-run: nenhuma alteração persistida)")


if __name__ == "__main__":
    main()
