"""
Preenche evento_ficha_analise no JSON do processo.

Fila: ProcessoLP vigente, status 8.
Ficha: só chave vazia (ausente, null, branco ou JSON nulo). A escolha do
anexo é a de importar_requisicoes_access_processos_ranking.py.

Não altera meses, quinquênios, ranking, requerimento nem status.
A leitura SQL fecha antes do SEI. Cada linha conclui sozinha
(commit, ou flush + rollback se SIMULACAO).

SIMULACAO no topo do script. O SEI é chamado; com True o SQL não fica gravado.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import sys
from typing import Any

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from dotenv import load_dotenv

from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico

STATUS_CONCESSAO = 8
ACAO_HISTORICO = "preencher_ficha_sei"
SIMULACAO = False


def _modulo_import_access():
    """Carrega a regra de ficha do import do Access sem executar o lote."""
    caminho = os.path.join(
        os.path.dirname(__file__),
        "importar_requisicoes_access_processos_ranking.py",
    )
    spec = importlib.util.spec_from_file_location(
        "importar_requisicoes_access_processos_ranking",
        caminho,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Não foi possível carregar {caminho}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


IMPORT_ACCESS = _modulo_import_access()


def json_com_ficha(eventos_atuais: Any, numero_ficha: str) -> dict:
    """
    Copia o JSON e grava só a ficha.
    JSON nulo vira o padrão da LP, com as outras chaves nulas.
    """
    if isinstance(eventos_atuais, dict):
        base = copy.deepcopy(eventos_atuais)
    else:
        base = copy.deepcopy(IMPORT_ACCESS.EVENTOS_JSON_LP_DEFAULT)
    base["evento_ficha_analise"] = numero_ficha
    return base


def soltar_leitura() -> None:
    """Fecha a transação do SELECT. O SEI não segura lock."""
    db.session.rollback()


def concluir_linha() -> None:
    """Grava ou desfaz só esta linha. SIMULACAO envia o SQL e desfaz em seguida."""
    if SIMULACAO:
        db.session.flush()
        db.session.rollback()
        return
    db.session.commit()


def ler_fila() -> tuple[dict[str, list[int]], dict]:
    """
    Lê vigentes status 8 e fecha a leitura.
    Devolve a fila da ficha (número → ids com chave vazia) e as contagens.
    """
    linhas = (
        db.session.query(
            ProcessoLP.id,
            ProcessoLP.processo,
            ProcessoLP.eventos_json,
        )
        .filter(
            ProcessoLP.invalidado == False,  # noqa: E712
            ProcessoLP.status_id == STATUS_CONCESSAO,
        )
        .all()
    )
    grupos: dict[str, list[int]] = {}
    contagens = {
        "lidas": len(linhas),
        "ja_preenchida_leitura": 0,
        "sem_numero": 0,
    }
    for processo_id, numero, eventos in linhas:
        texto = (numero or "").strip()
        if not texto:
            contagens["sem_numero"] += 1
            continue
        if IMPORT_ACCESS.ficha_esta_preenchida(eventos):
            contagens["ja_preenchida_leitura"] += 1
            continue
        grupos.setdefault(texto, []).append(int(processo_id))
    soltar_leitura()
    return grupos, contagens


def linha_ainda_vale(processo: ProcessoLP | None) -> bool:
    if processo is None or processo.invalidado:
        return False
    return processo.status_id == STATUS_CONCESSAO


def gravar_uma_linha(processo_id: int, numero_ficha: str, contadores: dict) -> None:
    """Uma linha: relê, grava a ficha se ainda estiver vazia, conclui a transação."""
    processo = (
        db.session.query(ProcessoLP)
        .filter(ProcessoLP.id == processo_id)
        .first()
    )
    if processo is None or not linha_ainda_vale(processo):
        soltar_leitura()
        contadores["puladas"] += 1
        print(f"  [pulada] id={processo_id}: não está mais vigente no status 8", flush=True)
        return

    if IMPORT_ACCESS.ficha_esta_preenchida(processo.eventos_json):
        soltar_leitura()
        contadores["ficha_ja_preenchida"] += 1
        return

    anterior = None
    if isinstance(processo.eventos_json, dict):
        anterior = processo.eventos_json.get("evento_ficha_analise")
    numero = processo.processo
    processo.eventos_json = json_com_ficha(processo.eventos_json, numero_ficha)
    db.session.add(
        ProcessoLpHistorico(
            usuario_id=None,
            acao=ACAO_HISTORICO,
            status_id_anterior=None,
            status_id_novo=None,
            dado_anterior={"eventos_json": {"evento_ficha_analise": anterior}},
            dado_novo={"eventos_json": {"evento_ficha_analise": numero_ficha}},
            processo_lp=processo,
        )
    )
    try:
        concluir_linha()
    except Exception:
        db.session.rollback()
        raise

    contadores["ficha_gravada"] += 1
    print(
        f"  [ficha] processo={numero} id={processo_id} "
        f"evento_ficha_analise={numero_ficha}",
        flush=True,
    )


def processar_numero(numero: str, ids: list[int], contadores: dict) -> None:
    """Consulta o SEI sem transação aberta e grava cada linha em seguida."""
    numero_ficha, situacao = IMPORT_ACCESS.buscar_ficha_no_sei(numero)
    if situacao != "unica" or not numero_ficha:
        chave = "ficha_erro" if situacao == "unica" else f"ficha_{situacao}"
        contadores[chave] += 1
        return

    for processo_id in ids:
        gravar_uma_linha(processo_id, numero_ficha, contadores)


def montar_contadores(contagens: dict, grupos: dict[str, list[int]]) -> dict:
    return {
        "lidas": contagens["lidas"],
        "ja_preenchida_leitura": contagens["ja_preenchida_leitura"],
        "sem_numero": contagens["sem_numero"],
        "processos": len(grupos),
        "linhas": sum(len(ids) for ids in grupos.values()),
        "ficha_gravada": 0,
        "ficha_ja_preenchida": 0,
        "puladas": 0,
        "ficha_vazia": 0,
        "ficha_empate": 0,
        "ficha_erro": 0,
    }


def imprimir_resumo(contadores: dict) -> None:
    print("\n=== Resumo ===")
    print(f"Status 8 vigentes lidos:       {contadores['lidas']}")
    print(f"Ficha já preenchida (leitura): {contadores['ja_preenchida_leitura']}")
    print(f"Sem número de processo:        {contadores['sem_numero']}")
    print(f"Processos na fila da ficha:    {contadores['processos']}")
    print(f"Linhas na fila da ficha:       {contadores['linhas']}")
    print(f"Ficha gravada:                 {contadores['ficha_gravada']}")
    print(f"Ficha já preenchida (gravação):{contadores['ficha_ja_preenchida']}")
    print(f"Puladas na ficha:              {contadores['puladas']}")
    print(f"Ficha sem anexo SUPLIC:        {contadores['ficha_vazia']}")
    print(f"Ficha empate:                  {contadores['ficha_empate']}")
    print(f"Ficha erro SEI:                {contadores['ficha_erro']}")
    print(f"SIMULACAO:                     {SIMULACAO}")


def main() -> None:
    load_dotenv()
    IMPORT_ACCESS.autenticar_api()
    grupos, contagens = ler_fila()
    contadores = montar_contadores(contagens, grupos)
    print(
        f"Fila da ficha: {contadores['processos']} processos, "
        f"{contadores['linhas']} linhas com ficha vazia "
        f"(status {STATUS_CONCESSAO}, vigentes).",
        flush=True,
    )
    print(f"SIMULACAO={SIMULACAO}", flush=True)

    try:
        total_ficha = contadores["processos"]
        for indice, numero in enumerate(sorted(grupos), start=1):
            ids = grupos[numero]
            print(
                f"  [ficha {indice}/{total_ficha}] processo={numero} linhas={len(ids)} ...",
                flush=True,
            )
            processar_numero(numero, ids, contadores)
    except Exception:
        db.session.rollback()
        raise

    if SIMULACAO:
        print("\nSIMULACAO=True — cada linha fez flush e rollback (nada gravado).")
    else:
        print("\nCada linha gravada foi commitada no SQL Server.")
    imprimir_resumo(contadores)


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
