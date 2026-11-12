"""
Lê rejeitados_filtro_gemos_corset.csv e grava em SGDP_SISTEMA_LP_PROCESSOS.

nao_lp = 1 ou S → status 0 (Não é LP), invalidado = true.
nao_lp = 0 → status 8 (Despacho Concessório), invalidado = false.
nao_lp vazio não grava. Sem chamada SEI. Não mexe em RankingLP.

SIMULACAO = True → rollback (nada commitado).
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

DIR_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROJETO = os.path.abspath(os.path.join(DIR_SCRIPT, "../../.."))
os.chdir(RAIZ_PROJETO)

STATUS_CONCESSAO = 8
STATUS_NAO_LP = 0
ACAO_NAO_LP = "marcar_nao_lp"
ACAO_LP = "import_csv_rejeitados"
SIMULACAO = False
ARQUIVO_CSV = os.path.join(DIR_SCRIPT, "rejeitados_filtro_gemos_corset.csv")

SQL_VIGENTES = text(
    "SELECT processo FROM SGDP_SISTEMA_LP_PROCESSOS WHERE invalidado = 0"
)
SQL_STATUS_ZERO = text(
    "SELECT processo FROM SGDP_SISTEMA_LP_PROCESSOS WHERE status_id = :status_id"
)
SQL_STATUS_EXISTE = text(
    "SELECT id FROM SGDP_SISTEMA_LP_PROCESSOS_STATUS WHERE id = :id"
)
SQL_INSERIR_PROCESSO = text(
    """
    INSERT INTO SGDP_SISTEMA_LP_PROCESSOS (
        processo, vinculo_id, analista_id, status_id, invalidado,
        data_invalidacao, motivo_invalidacao, criado_em, atualizado_em
    )
    OUTPUT INSERTED.id
    VALUES (
        :processo, NULL, NULL, :status_id, :invalidado,
        :data_invalidacao, :motivo_invalidacao, :agora, :agora
    )
    """
)
SQL_INSERIR_HISTORICO = text(
    """
    INSERT INTO SGDP_SISTEMA_LP_PROCESSOS_HISTORICO (
        processo_lp_id, usuario_id, acao, status_id_anterior, status_id_novo,
        dado_anterior, dado_novo, criado_em
    )
    VALUES (
        :processo_lp_id, NULL, :acao, NULL, :status_id_novo,
        NULL, :dado_novo, :agora
    )
    """
)


def numero_processo(valor: Any) -> str:
    texto = str(valor or "").strip().strip("\t").strip()
    if not texto.isdigit() or len(texto) != 15:
        return ""
    return texto


def nao_lp_marcado(valor: Any) -> bool:
    return str(valor or "").strip().upper() in {"S", "1"}


def lp_normal_marcado(valor: Any) -> bool:
    return str(valor or "").strip() == "0"


def conectar() -> Engine:
    load_dotenv()
    uri = os.getenv("DATABASE_URI")
    if not uri:
        raise RuntimeError("Defina DATABASE_URI no .env")
    return create_engine(uri, pool_pre_ping=True, pool_recycle=600)


def ler_csv() -> list[dict[str, Any]]:
    if not os.path.isfile(ARQUIVO_CSV):
        raise FileNotFoundError(f"CSV não encontrado: {ARQUIVO_CSV}")
    with open(ARQUIVO_CSV, newline="", encoding="utf-8-sig") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def conjunto_processos(conn: Connection, sql, **params) -> set[str]:
    rows = conn.execute(sql, params).fetchall()
    return {(r[0] or "").strip() for r in rows if r[0]}


def exigir_status(conn: Connection, status_id: int) -> None:
    row = conn.execute(SQL_STATUS_EXISTE, {"id": status_id}).first()
    if row:
        return
    raise RuntimeError(
        f"Status {status_id} não existe em SGDP_SISTEMA_LP_PROCESSOS_STATUS. "
        "Rode seed_status_nao_lp_e_finalizado_indeferido.sql antes."
    )


def inserir_processo(
    conn: Connection,
    numero: str,
    status_id: int,
    invalidado: bool,
    acao: str,
    dado_novo: dict[str, Any],
    data_invalidacao: datetime | None = None,
    motivo_invalidacao: str | None = None,
) -> None:
    agora = datetime.now()
    row = conn.execute(
        SQL_INSERIR_PROCESSO,
        {
            "processo": numero,
            "status_id": status_id,
            "invalidado": 1 if invalidado else 0,
            "data_invalidacao": data_invalidacao,
            "motivo_invalidacao": motivo_invalidacao,
            "agora": agora,
        },
    ).first()
    if not row:
        raise RuntimeError(f"INSERT ProcessoLP não devolveu id: {numero}")
    conn.execute(
        SQL_INSERIR_HISTORICO,
        {
            "processo_lp_id": row[0],
            "acao": acao,
            "status_id_novo": status_id,
            "dado_novo": json.dumps(dado_novo, ensure_ascii=False),
            "agora": agora,
        },
    )


def processar_linha(
    conn: Connection,
    linha: dict[str, Any],
    vistos: set[str],
    vigentes: set[str],
    ja_zero: set[str],
    contadores: dict[str, int],
) -> None:
    numero = numero_processo(linha.get("processo"))
    if not numero:
        contadores["numero_invalido"] += 1
        print("      → pulado (número inválido)", flush=True)
        return
    if numero in vistos:
        contadores["duplicado_csv"] += 1
        print(f"      → pulado (duplicado no CSV) {numero}", flush=True)
        return
    vistos.add(numero)

    if numero in vigentes or numero in ja_zero:
        contadores["ja_existem"] += 1
        print(f"      → pulado (já na tabela) {numero}", flush=True)
        return

    marca = linha.get("nao_lp")
    if nao_lp_marcado(marca):
        inserir_processo(
            conn,
            numero,
            STATUS_NAO_LP,
            True,
            ACAO_NAO_LP,
            {
                "processo": numero,
                "status_id": STATUS_NAO_LP,
                "analista_id": None,
                "invalidado": True,
                "motivo_invalidacao": "Não é LP",
            },
            data_invalidacao=datetime.now(),
            motivo_invalidacao="Não é LP",
        )
        ja_zero.add(numero)
        contadores["nao_lp"] += 1
        print(f"      → status 0 invalidado {numero}", flush=True)
        return
    if lp_normal_marcado(marca):
        inserir_processo(
            conn,
            numero,
            STATUS_CONCESSAO,
            False,
            ACAO_LP,
            {
                "processo": numero,
                "vinculo_id": None,
                "status_id": STATUS_CONCESSAO,
                "analista_id": None,
                "invalidado": False,
            },
        )
        vigentes.add(numero)
        contadores["lp_normal"] += 1
        print(f"      → status 8 vigente {numero}", flush=True)
        return

    contadores["sem_marca"] += 1
    print(f"      → pulado (nao_lp vazio) {numero}", flush=True)


def main() -> None:
    linhas = ler_csv()
    contadores = {
        "linhas_csv": len(linhas),
        "nao_lp": 0,
        "lp_normal": 0,
        "sem_marca": 0,
        "ja_existem": 0,
        "duplicado_csv": 0,
        "numero_invalido": 0,
    }
    print(
        f"CSV={ARQUIVO_CSV} | linhas={len(linhas)} | SIMULACAO={SIMULACAO}",
        flush=True,
    )

    engine = conectar()
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            exigir_status(conn, STATUS_NAO_LP)
            exigir_status(conn, STATUS_CONCESSAO)
            vigentes = conjunto_processos(conn, SQL_VIGENTES)
            ja_zero = conjunto_processos(
                conn, SQL_STATUS_ZERO, status_id=STATUS_NAO_LP
            )
            vistos: set[str] = set()
            for idx, linha in enumerate(linhas, start=1):
                print(f"  [{idx}/{len(linhas)}]", flush=True)
                processar_linha(
                    conn, linha, vistos, vigentes, ja_zero, contadores
                )
            if SIMULACAO:
                trans.rollback()
                print("\nSIMULACAO=True — rollback (nada gravado).")
            else:
                trans.commit()
                print("\nCommit realizado.")
        except Exception:
            trans.rollback()
            raise

    print("\n=== Resumo ===")
    for chave, valor in contadores.items():
        print(f"{chave}: {valor}")
    print(f"SIMULACAO: {SIMULACAO}")
    print(f"gerado_em: {datetime.now().isoformat(sep=' ', timespec='seconds')}")


if __name__ == "__main__":
    main()
