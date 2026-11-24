"""
Popula SGDP_USUARIOS_SEI a partir de listar_usuarios em uma unidade SEI.

Mesma regra de popular_usuarios_sei_por_unidade.py, para um IdUnidade:

  1. IdUsuario já gravado: atualiza a sigla e não troca o servidor.
  2. Sigla única já gravada: atualiza o IdUsuario.
  3. Nome único em Servidor: insere ou atualiza o vínculo.
  4. Sem match único, ou sigla de outra pessoa: não grava.

A SUPLIC é 12479. O padrão 15916 é a SGDP. Autenticação: JWT via requests_session.

Uso:
  python app/scripts/licença_premio/popular_usuarios_sei.py
    [--id-unidade 12479]
    [--dry-run]
"""

import argparse
import importlib.util
import os
import sys
from pathlib import Path

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.db import db

ID_UNIDADE = "15916"
URL_MODULO = Path(__file__).with_name("popular_usuarios_sei_por_unidade.py")


def carregar_modulo():
    """Carrega o script de várias unidades sem executá-lo."""
    spec = importlib.util.spec_from_file_location(
        "popular_usuarios_sei_por_unidade",
        URL_MODULO,
    )
    if spec is None or spec.loader is None:
        raise SystemExit(f"Não foi possível carregar {URL_MODULO}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def parse_args():
    parser = argparse.ArgumentParser(
        description="Popula UsuarioSei a partir de listar_usuarios de uma unidade.",
    )
    parser.add_argument(
        "--id-unidade",
        default=ID_UNIDADE,
        help=f"IdUnidade enviado na API (padrão: {ID_UNIDADE}; SUPLIC: 12479)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Só simula; não grava no banco.",
    )
    return parser.parse_args()


def imprimir_excecoes(excecoes: list[dict]) -> None:
    por_motivo = {
        "nome_nao_encontrado": "Nome da API sem servidor único no SGDP",
        "homonimo": "Homônimos (não gravados)",
        "ambiguo_sigla": "Sigla repetida em mais de uma pessoa",
        "conflito_sigla": "Sigla já usada por outra pessoa",
        "conflito_sigla_nome": "Sigla e nome apontam servidores diferentes",
        "conflito_servidor": "Servidor já ligado a outro IdUsuario",
        "nome_diverge_do_vinculo": "Nome do SEI não é o do servidor já ligado ao id",
        "sigla_atualizada_nome_diverge": "Sigla atualizada; o nome do SEI aponta outro servidor",
    }
    for motivo, titulo in por_motivo.items():
        linhas = [row for row in excecoes if row.get("motivo") == motivo]
        if not linhas:
            continue
        print(f"\n--- {titulo} ---")
        for row in linhas:
            extra = row.get("candidatos_cpf") or ""
            print(
                f"  Nome={row.get('nome_api')!r} | IdUsuario={row.get('id_usuario_sei')} "
                f"| Sigla={row.get('sigla')!r}"
                + (f" | {extra}" if extra else "")
            )


def main():
    """Lista uma unidade e grava UsuarioSei com a mesma ordem do script multi-unidade."""
    args = parse_args()
    modulo = carregar_modulo()

    app = create_context()
    with app.app_context():
        print(f"IdUnidade: {args.id_unidade}")
        print(f"Endpoint: {modulo.URL_LISTAR_USUARIOS}")
        print("Autenticação: requests_session (app.config.requests)")
        if args.dry_run:
            print("Modo: dry-run (não grava no banco)")

        por_nome = modulo.indice_servidores_por_nome()
        por_servidor, por_id_sei, por_sigla = modulo.indice_usuario_sei_existente()
        print(f"Consultando unidade {args.id_unidade}...", flush=True)
        lista = modulo.buscar_usuarios_sei(args.id_unidade)
        print(f"  Retornados: {len(lista)}", flush=True)

        usuarios, _totais, ignorados_id = modulo.deduplicar_por_id_usuario(
            {args.id_unidade: lista}
        )
        contagem = modulo.processar_usuarios(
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

        print("\n--- Resumo ---")
        print(f"Total retornado pela API: {len(lista)}")
        print(f"Únicos após dedupe por IdUsuario: {len(usuarios)}")
        print(f"Registros inseridos: {contagem.inseridos}")
        print(f"Registros atualizados: {contagem.atualizados}")
        print(f"Já estavam iguais: {contagem.inalterados}")
        print(f"Ignorados (IdUsuario inválido/vazio): {ignorados_id}")
        print(f"Exceções: {len(contagem.excecoes)}")
        for linha in contagem.logs:
            print(linha)
        if args.dry_run:
            print("(dry-run: nenhuma alteração persistida)")

        imprimir_excecoes(contagem.excecoes)


if __name__ == "__main__":
    main()
