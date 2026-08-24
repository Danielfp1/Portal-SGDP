"""
Popula a tabela SGDP_USUARIOS_SEI com o vínculo servidor ↔ usuário SEI.

Lista quem tem acesso a uma unidade via API listar_usuarios, tenta identificar
cada pessoa pelo nome no cadastro de Servidor e grava (ou atualiza) o registro
em UsuarioSei (servidor_id, usuario_sei_id, sigla).

Fluxo:
  1. Chama listar_usuarios com IdUnidade.
  2. Cruza Nome da API com Servidor (nome normalizado).
  3. Insere ou atualiza UsuarioSei quando há exatamente um servidor correspondente.

Ignora IdUsuario inválido, nome não encontrado e homônimos (mais de um servidor
com o mesmo nome). Autenticação: JWT Bearer via requests_session
(app.config.requests).

Uso:
  python app/scripts/licença_premio/popular_usuarios_sei.py [--id-unidade ID]
"""

import argparse
import os
import re
import sys

from requests.exceptions import RequestException, Timeout
from sqlalchemy import select

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.UsuarioSei import UsuarioSei

URL_LISTAR_USUARIOS = "https://sgdp.educacao.go.gov.br/api/sei_api/listar_usuarios"
ID_UNIDADE = "15916" # 12479, 11158
REQUEST_TIMEOUT = 120


def parse_args():
    parser = argparse.ArgumentParser(
        description="Popula UsuarioSei a partir da API listar_usuarios do SGDP.",
    )
    parser.add_argument(
        "--id-unidade",
        default=ID_UNIDADE,
        help=f"IdUnidade enviado na API (padrão: {ID_UNIDADE})",
    )
    return parser.parse_args()


def normalizar_nome(s: str | None) -> str:
    if not s:
        return ""
    texto = " ".join(str(s).strip().split())
    return texto.casefold()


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
        raise SystemExit(f"Erro HTTP ao chamar listar_usuarios: {exc}") from exc
    except ValueError as exc:
        raise SystemExit(f"Resposta não é JSON válido: {exc}") from exc

    if data.get("status") != "success":
        raise SystemExit(
            f"API retornou status diferente de success: {data!r}"
        )
    lista = data.get("data")
    if lista is None:
        raise SystemExit(f"Resposta sem campo 'data': {data!r}")
    if not isinstance(lista, list):
        raise SystemExit(f"Campo 'data' não é lista: {data!r}")
    return lista


def indice_servidores_por_nome():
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


def main():
    """
    Orquestra listagem da unidade, match com Servidor e gravação em UsuarioSei.
    """
    args = parse_args()

    app = create_context()
    with app.app_context():
        print(f"IdUnidade: {args.id_unidade}")
        print(f"Endpoint: {URL_LISTAR_USUARIOS}")
        print("Autenticação: requests_session (app.config.requests)")

        por_nome = indice_servidores_por_nome()
        usuarios_api = buscar_usuarios_sei(args.id_unidade)

        total_api = len(usuarios_api)
        inseridos = 0
        atualizados = 0
        ignorados_id = 0
        homonimos: list[dict] = []
        nao_encontrados: list[dict] = []

        for item in usuarios_api:
            nome_api = (item or {}).get("Nome") or ""
            chave = normalizar_nome(nome_api)
            id_usuario = parse_id_usuario((item or {}).get("IdUsuario"))
            sigla = str((item or {}).get("Sigla") or "").strip()

            if id_usuario is None:
                ignorados_id += 1
                print(
                    f"  Ignorado (IdUsuario inválido ou vazio): "
                    f"Nome={nome_api!r} Sigla={sigla!r}",
                    flush=True,
                )
                continue

            candidatos = por_nome.get(chave, [])
            if len(candidatos) == 0:
                nao_encontrados.append(
                    {
                        "nome_api": nome_api,
                        "id_usuario_sei": id_usuario,
                        "sigla": sigla,
                    }
                )
                continue
            if len(candidatos) > 1:
                homonimos.append(
                    {
                        "nome_api": nome_api,
                        "nome_normalizado": chave,
                        "id_usuario_sei": id_usuario,
                        "sigla": sigla,
                        "servidores": list(candidatos),
                    }
                )
                continue

            servidor_id = candidatos[0]["id"]
            existente = (
                db.session.query(UsuarioSei)
                .filter_by(servidor_id=servidor_id)
                .first()
            )
            if existente:
                existente.usuario_sei_id = id_usuario
                existente.sigla = sigla
                atualizados += 1
            else:
                db.session.add(
                    UsuarioSei(
                        servidor_id=servidor_id,
                        usuario_sei_id=id_usuario,
                        sigla=sigla,
                    )
                )
                inseridos += 1

        try:
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise SystemExit(f"Falha ao gravar no banco: {exc}") from exc

        print("\n--- Resumo ---")
        print(f"Total retornado pela API: {total_api}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Ignorados (IdUsuario inválido/vazio): {ignorados_id}")
        print(f"Ignorados (nome não encontrado no SGDP): {len(nao_encontrados)}")
        print(f"Ignorados (homônimos no cadastro): {len(homonimos)}")

        if nao_encontrados:
            print("\n--- Nome da API sem servidor único no SGDP ---")
            for row in nao_encontrados:
                print(
                    f"  Nome={row['nome_api']!r} | IdUsuario SEI={row['id_usuario_sei']} "
                    f"| Sigla={row['sigla']!r}"
                )

        if homonimos:
            print("\n--- Homônimos (não gravados; há mais de um servidor com o mesmo nome) ---")
            for row in homonimos:
                print(
                    f"  API: Nome={row['nome_api']!r} | IdUsuario={row['id_usuario_sei']} "
                    f"| Sigla={row['sigla']!r}"
                )
                for s in row["servidores"]:
                    print(
                        f"    - servidor id={s['id']} cpf={s['cpf']!r} nome={s['nome']!r}"
                    )


if __name__ == "__main__":
    main()
