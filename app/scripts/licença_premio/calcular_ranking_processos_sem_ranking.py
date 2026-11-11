"""
Calcula o ranking dos vínculos que têm ProcessoLP vigente e não têm RankingLP.

A fila é o vinculo_id distinto em SGDP_SISTEMA_LP_PROCESSOS com invalidado
falso. Quem já tem linha em SGDP_SISTEMA_LP_RANKING fica de fora. Processo
sem vinculo_id só entra no resumo.

O cálculo é o do Recalcular da ficha (calcular_vinculo_lp_service): averbação
mais antiga, ocorrências amarelas de fora, quinquênios, ranking e marcação
de LP usufruída. Não grava ocorrencias_confirmadas_json.

A leitura SQL fecha antes do HTTP. Cada vínculo é uma chamada.
SIMULACAO = True só lista. USUARIO_ID é o usuário do registro de cálculo
(o mesmo placeholder de calculo.py).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from sqlalchemy import func

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Cargo import Cargo
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.services.sistema_de_licenca_premio.calculo_vinculo_lp import (
    calcular_vinculo_lp_service,
)

# Registro de cálculo exige usuário de acessos. Mesmo id do lote calculo.py.
USUARIO_ID = 124
SIMULACAO = False
TIMEOUT_LOGIN_SEGUNDOS = 60


@dataclass(frozen=True)
class Candidato:
    vinculo_id: int
    numero_vinculo: int | None
    nome: str
    cpf: str
    cargo: str
    qtd_processos: int


def _sem_ranking():
    """Vínculo do processo ainda sem linha em RankingLP."""
    return ~db.session.query(RankingLP.id).filter(
        RankingLP.vinculo_id == ProcessoLP.vinculo_id
    ).exists()


def _filtro_vigente_com_vinculo():
    return (
        ProcessoLP.invalidado == False,  # noqa: E712
        ProcessoLP.vinculo_id.isnot(None),
        _sem_ranking(),
    )


def listar_candidatos() -> list[Candidato]:
    """Um candidato por vínculo vigente que o cadastro ainda enxerga."""
    linhas = (
        db.session.query(
            ProcessoLP.vinculo_id,
            func.min(Vinculo.vinculo),
            func.min(Servidor.nome),
            func.min(Servidor.cpf),
            func.min(Cargo.descricao),
            func.count(func.distinct(ProcessoLP.id)),
        )
        .join(Vinculo, Vinculo.id == ProcessoLP.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .outerjoin(Cargo, Cargo.id == Vinculo.cargo_id)
        .filter(*_filtro_vigente_com_vinculo())
        .group_by(ProcessoLP.vinculo_id)
        .all()
    )
    candidatos = [
        Candidato(
            vinculo_id=int(linha[0]),
            numero_vinculo=int(linha[1]) if linha[1] is not None else None,
            nome=(linha[2] or "").strip(),
            cpf=(linha[3] or "").strip(),
            cargo=(linha[4] or "").strip(),
            qtd_processos=int(linha[5] or 0),
        )
        for linha in linhas
    ]
    candidatos.sort(key=lambda item: (item.nome.casefold(), item.vinculo_id))
    return candidatos


def contar_processos_sem_vinculo() -> int:
    """Processos vigentes que não dá para calcular: vinculo_id nulo."""
    total = (
        db.session.query(func.count(func.distinct(ProcessoLP.id)))
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            ProcessoLP.vinculo_id.is_(None),
        )
        .scalar()
    )
    return int(total or 0)


def listar_vinculos_sem_cadastro() -> list[int]:
    """vinculo_id do processo que não existe mais em SGDP_VINCULOS."""
    linhas = (
        db.session.query(ProcessoLP.vinculo_id)
        .outerjoin(Vinculo, Vinculo.id == ProcessoLP.vinculo_id)
        .filter(*_filtro_vigente_com_vinculo(), Vinculo.id.is_(None))
        .distinct()
        .all()
    )
    return sorted(int(linha[0]) for linha in linhas if linha[0] is not None)


def carregar_fila() -> tuple[list[Candidato], int, list[int]]:
    """Lê a fila e solta o lock antes de qualquer HTTP."""
    try:
        return (
            listar_candidatos(),
            contar_processos_sem_vinculo(),
            listar_vinculos_sem_cadastro(),
        )
    finally:
        db.session.rollback()


def autenticar_api() -> None:
    """JWT da API. O cálculo grava quinquênio e ranking por HTTP."""
    if requests_session.headers.get("Authorization"):
        return
    usuario = os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR")
    senha = os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")
    if not usuario or not senha:
        raise RuntimeError(
            "Defina USUARIO_PORTAL_SGDP_DESENVOLVEDOR e "
            "SENHA_PORTAL_SGDP_DESENVOLVEDOR no .env"
        )
    base = (os.getenv("API_BASE_URL") or "").rstrip("/")
    if not base:
        raise RuntimeError("Defina API_BASE_URL no .env")
    response = requests_session.post(
        f"{base}/api/login_api/autenticacao",
        json={"username": usuario, "password": senha},
        headers={"Content-Type": "application/json"},
        timeout=TIMEOUT_LOGIN_SEGUNDOS,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("status") == "error" or not data.get("jwt"):
        raise RuntimeError(data.get("message", "Falha na autenticação da API"))
    requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})
    print(f"Autenticado na API: {base}", flush=True)


def calcular_candidato(candidato: Candidato) -> str:
    """Grava quinquênios e ranking deste vínculo. Devolve o texto do log."""
    try:
        resultado = calcular_vinculo_lp_service(candidato.vinculo_id, USUARIO_ID)
    except Exception as exc:
        return f"erro: {exc}"
    if not isinstance(resultado, dict) or resultado.get("status") != "success":
        mensagem = "erro ao calcular"
        if isinstance(resultado, dict) and resultado.get("message"):
            mensagem = str(resultado.get("message"))
        return mensagem
    quinquenios = resultado.get("quinquenios")
    return f"ok ({quinquenios} quinquênios)"


def imprimir_fila(
    candidatos: list[Candidato],
    processos_sem_vinculo: int,
    vinculos_sem_cadastro: list[int],
) -> None:
    print(f"Vínculos a calcular: {len(candidatos)}", flush=True)
    print(f"Processos vigentes sem vinculo_id: {processos_sem_vinculo}", flush=True)
    if vinculos_sem_cadastro:
        ids = ", ".join(str(item) for item in vinculos_sem_cadastro)
        print(f"vinculo_id sem cadastro (pulado): {ids}", flush=True)
    for indice, candidato in enumerate(candidatos, start=1):
        print(
            f"  [{indice}/{len(candidatos)}] "
            f"vinculo_id={candidato.vinculo_id} "
            f"vinculo={candidato.numero_vinculo} "
            f"{candidato.nome} "
            f"cpf={candidato.cpf} "
            f"cargo={candidato.cargo or '-'} "
            f"processos={candidato.qtd_processos}",
            flush=True,
        )


def main() -> None:
    candidatos, processos_sem_vinculo, vinculos_sem_cadastro = carregar_fila()
    print(f"SIMULACAO={SIMULACAO} | USUARIO_ID={USUARIO_ID}", flush=True)
    imprimir_fila(candidatos, processos_sem_vinculo, vinculos_sem_cadastro)
    if SIMULACAO:
        print("\nSIMULACAO=True — nada calculado.", flush=True)
        return
    if not candidatos:
        print("\nNenhum vínculo para calcular.", flush=True)
        return

    autenticar_api()
    ok = 0
    erro = 0
    for indice, candidato in enumerate(candidatos, start=1):
        texto = calcular_candidato(candidato)
        if texto.startswith("ok"):
            ok += 1
        else:
            erro += 1
        print(
            f"  [{indice}/{len(candidatos)}] vinculo_id={candidato.vinculo_id} → {texto}",
            flush=True,
        )
    print(f"\nCalculados: {ok} | Erros: {erro}", flush=True)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
