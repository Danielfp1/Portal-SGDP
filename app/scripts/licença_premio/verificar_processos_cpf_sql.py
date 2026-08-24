"""
Verifica se a Sigla do interessado no SEI é um CPF válido e gera CSVs de análise.

Busca processos de Licença Prêmio em ProcessosSEI (por data, unidades alvo e
texto Prêmio/Premio), consulta a API consultar_procedimento e tenta obter o
CPF a partir da Sigla do primeiro interessado.

Fluxo:
  1. Carrega números de processo filtrados no SGDP.
  2. Para cada processo, consulta interessados na API SEI.
  3. Valida se a Sigla é CPF (dígitos verificadores).
  4. Escreve resultado_verificacao_processos_cpf.csv (todos) e
     resultado_interessado_sem_cpf.csv (sigla presente, porém inválida como CPF).

A saída é CSV (separador ;), não Excel. Autenticação: JWT via requests_session.
"""

import argparse
import csv
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from requests.exceptions import RequestException, Timeout
from sqlalchemy import or_, select

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.ProcessosSEI import ProcessosSEI

URL_API_SEI = "https://sgdp.dev.educacao.go.gov.br/api/sei_api/consultar_procedimento"
ID_UNIDADE = "12479"
ARQUIVO_SAIDA = "resultado_verificacao_processos_cpf.csv"
ARQUIVO_SIGLA_SEM_CPF = "resultado_interessado_sem_cpf.csv"
UNIDADES_ALVO = ("SEDUC/SUPLIC-12479", "SEDUC/GEVAN-11158","SEDUC/SGDP-15916")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Verifica CPF dos processos SEI e gera CSV para analise."
    )
    parser.add_argument(
        "2026-03-27",
        required=True,
        help="Data de referencia da consulta no formato YYYY-MM-DD. Ex: 2026-03-27",
    )
    return parser.parse_args()


def validar_data(data_str):
    try:
        return datetime.strptime(data_str, "%Y-%m-%d").date()
    except ValueError as exc:
        raise SystemExit(f"Data invalida '{data_str}'. Use o formato YYYY-MM-DD.") from exc


def formatar_e_validar_cpf(cpf_raw):
    """
    Limpa, valida dígitos verificadores e formata CPF como XXX.XXX.XXX-XX.
    Retorna None se a entrada não for um CPF válido.
    """
    if not cpf_raw:
        return None

    cpf = re.sub(r"\D", "", str(cpf_raw))
    if len(cpf) != 11:
        return None
    if cpf == cpf[0] * 11:
        return None

    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[9]):
        return None

    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[10]):
        return None

    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def buscar_cpf_por_processo(numero_processo):
    """
    Consulta a API SEI e tenta obter CPF a partir da Sigla do primeiro interessado.
    """
    payload = {
        "IdUnidade": ID_UNIDADE,
        "ProtocoloProcedimento": str(numero_processo),
        "SinRetornarInteressados": "S",
    }

    try:
        resp = requests_session.post(URL_API_SEI, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") == "success":
            interessados = data.get("data", {}).get("Interessados", [])
            if interessados:
                interessado_api = interessados[0].get("Nome") or ""
                sigla = interessados[0].get("Sigla") or ""
                cpf_raw = sigla
                cpf = formatar_e_validar_cpf(cpf_raw)
                if cpf is None:
                    print(f"  Sigla nao e um CPF: {cpf_raw}")
                return {"cpf": cpf, "sigla": sigla, "interessado_api": interessado_api}
        return {"cpf": None, "sigla": "", "interessado_api": ""}
    except (RequestException, Timeout, Exception) as exc:
        print(f"  Erro ao consultar API para processo {numero_processo}: {exc}", flush=True)
        return {"cpf": None, "sigla": "", "interessado_api": ""}


def identificar_pelo_numero_processo(processos):
    """
    Percorre os processos, consulta a API e separa os que têm CPF dos que não têm.
    """
    processos_com_cpf = []
    processos_sem_cpf = []

    for p in processos:
        numero_processo = p["processo"]
        nome = p["interessado"]

        print(f"  Consultando API para processo: {numero_processo}...")
        retorno_api = buscar_cpf_por_processo(numero_processo)
        cpf = retorno_api.get("cpf")
        sigla = retorno_api.get("sigla", "")
        interessado_api = retorno_api.get("interessado_api", "")
        interessado_final = nome or interessado_api

        if cpf:
            processos_com_cpf.append(
                {
                    "processo": numero_processo,
                    "interessado": interessado_final,
                    "cpf": cpf,
                }
            )
            print(f"    CPF encontrado: {cpf}")
        else:
            processos_sem_cpf.append(
                {
                    "processo": numero_processo,
                    "interessado": interessado_final,
                    "cpf": None,
                    "sigla": sigla,
                }
            )
            print("    CPF nao encontrado")

    return processos_sem_cpf, processos_com_cpf


def carregar_processos_por_data(data_referencia):
    """
    Carrega números de processo de LP filtrados por data e unidades em ProcessosSEI.
    """
    stmt = (
        select(ProcessosSEI.processo)
        .where(
            ProcessosSEI.data == data_referencia,
            ProcessosSEI.unidade.in_(UNIDADES_ALVO),
            or_(
                ProcessosSEI.tipo.ilike("%Prêmio%"),
                ProcessosSEI.tipo.ilike("%Premio%"),
                ProcessosSEI.especificacao.ilike("%Prêmio%"),
                ProcessosSEI.especificacao.ilike("%Premio%"),
                ProcessosSEI.observacao.ilike("%Prêmio%"),
                ProcessosSEI.observacao.ilike("%Premio%"),
            ),
        )
        .order_by(ProcessosSEI.processo.asc())
    )

    resultados = db.session.execute(stmt).all()
    processos = []
    vistos = set()

    for row in resultados:
        numero = (row.processo or "").strip()
        if not numero or numero in vistos:
            continue
        vistos.add(numero)
        processos.append({"processo": numero, "interessado": ""})

    return processos


def gerar_csv(processos_sem_cpf, processos_com_cpf, caminho_saida):
    """
    Escreve o CSV geral com status CPF_ENCONTRADO ou CPF_NAO_ENCONTRADO.
    """
    linhas = []
    for item in processos_com_cpf:
        linhas.append(
            {
                "processo": item["processo"],
                "interessado": item["interessado"],
                "cpf": item["cpf"],
                "status": "CPF_ENCONTRADO",
            }
        )
    for item in processos_sem_cpf:
        linhas.append(
            {
                "processo": item["processo"],
                "interessado": item["interessado"],
                "cpf": "",
                "status": "CPF_NAO_ENCONTRADO",
            }
        )

    with caminho_saida.open("w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(
            arquivo,
            fieldnames=["processo", "interessado", "cpf", "status"],
            delimiter=";",
        )
        writer.writeheader()
        writer.writerows(linhas)

    return len(linhas)


def gerar_csv_sigla_sem_cpf(processos_sem_cpf, caminho_saida):
    """
    Escreve CSV só dos processos em que a Sigla existe mas não é CPF válido.
    """
    linhas = []
    for item in processos_sem_cpf:
        sigla = item.get("sigla") or ""
        if not sigla:
            continue
        linhas.append(
            {
                "processo": item.get("processo") or "",
                "interessado": item.get("interessado") or "",
                "sigla": sigla,
            }
        )

    with caminho_saida.open("w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(
            arquivo,
            fieldnames=["processo", "interessado", "sigla"],
            delimiter=";",
        )
        writer.writeheader()
        writer.writerows(linhas)

    return len(linhas)


def main():
    """
    Orquestra consulta SQL, verificação de CPF via API e geração dos CSVs.
    """
    data_referencia = validar_data("2026-03-27")

    app = create_context()
    with app.app_context():
        print(f"Data de referencia: {data_referencia}")
        print(f"Unidades filtradas: {', '.join(UNIDADES_ALVO)}")
        print(f"IdUnidade usado nas consultas API: {ID_UNIDADE}")

        processos = carregar_processos_por_data(data_referencia)
        print(f"Total de processos retornados na consulta SQL: {len(processos)}")

        if not processos:
            print("Nenhum processo encontrado para os filtros informados.")

        processos_sem_cpf, processos_com_cpf = identificar_pelo_numero_processo(processos)

        caminho_saida = Path(__file__).resolve().parent / ARQUIVO_SAIDA
        total_csv = gerar_csv(processos_sem_cpf, processos_com_cpf, caminho_saida)
        caminho_saida_sigla = Path(__file__).resolve().parent / ARQUIVO_SIGLA_SEM_CPF
        total_csv_sigla = gerar_csv_sigla_sem_cpf(processos_sem_cpf, caminho_saida_sigla)

        print("\nResumo final:")
        print(f"- Total processado: {len(processos)}")
        print(f"- CPF encontrado: {len(processos_com_cpf)}")
        print(f"- CPF nao encontrado: {len(processos_sem_cpf)}")
        print(f"- Linhas no CSV: {total_csv}")
        print(f"- Arquivo gerado: {caminho_saida}")
        print(f"- Linhas no CSV de siglas sem CPF: {total_csv_sigla}")
        print(f"- Arquivo de siglas gerado: {caminho_saida_sigla}")


if __name__ == "__main__":
    main()
