"""
Exporta para Excel os servidores do gráfico LP (usufruindo / voltando / saindo)
para o mês e ano configurados abaixo.

API: POST {API_BASE_URL}/api/sistema_de_licenca_premio/listar_servidores_status_lp
Documentação: sgdp-docs/mds/painel-sgdp/licenca-premio/grafico-licencas-usufruidas.md
"""

import os
import sys
from datetime import date, datetime
from typing import List

import pandas as pd
from dotenv import load_dotenv
from requests import RequestException

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from app.config.config import create_context
from app.config.requests import requests_session

MES = 8
ANO = 2026

# Filtros opcionais (deixar None para exportar sem recorte)
CRE_ID = None
SEXO = None
CARGO = None

STATUS_LISTA = ("usufruindo", "voltando", "saindo")

COLUNAS_EXPORT = [
    "status",
    "nome",
    "cpf",
    "idade",
    "cre",
    "posse",
    "tempo_de_cargo",
    "sexo",
    "data_inicio_lp",
    "data_fim_lp",
    "data_concessao",
    "vinculo_id",
]

COLUNAS_DATA = (
    "posse",
    "data_inicio_lp",
    "data_fim_lp",
    "data_concessao",
)

API_TIMEOUT = 120


def autenticar_api() -> None:
    """
    Autentica na API e atualiza o Bearer JWT em requests_session
    (app.config.requests), usado em todas as chamadas do script.
    """
    api_base = os.getenv("API_BASE_URL")
    if not api_base:
        raise RuntimeError("Variável API_BASE_URL não definida no .env")

    usuario = os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR")
    senha = os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")
    if not usuario or not senha:
        if requests_session.headers.get("Authorization"):
            return
        raise RuntimeError(
            "Defina USUARIO_PORTAL_SGDP_DESENVOLVEDOR e SENHA_PORTAL_SGDP_DESENVOLVEDOR "
            "no .env ou configure Authorization em app.config.requests"
        )

    response = requests_session.post(
        f"{api_base}/api/login_api/autenticacao",
        json={"username": usuario, "password": senha},
        headers={"Content-Type": "application/json"},
        timeout=API_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    if data.get("status") == "error":
        raise RuntimeError(data.get("message", "Falha na autenticação da API"))

    requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})


def buscar_servidores_por_status(ano: int, mes: int, status: str) -> List[dict]:
    """Consulta a API Flask com o mesmo contrato usado pelo painel LP."""
    api_base = os.getenv("API_BASE_URL")
    if not api_base:
        raise RuntimeError("Variável API_BASE_URL não definida no .env")

    payload: dict = {"ano": ano, "mes": mes, "status": status}
    if CRE_ID is not None:
        payload["cre_id"] = CRE_ID
    if SEXO:
        payload["sexo"] = SEXO
    if CARGO:
        payload["cargo"] = CARGO

    url = f"{api_base}/api/sistema_de_licenca_premio/listar_servidores_status_lp"
    response = requests_session.post(url, json=payload, timeout=API_TIMEOUT)
    response.raise_for_status()

    body = response.json()
    if body.get("status") != "success":
        mensagem = body.get("message", "Erro desconhecido na API")
        raise RuntimeError(f"API retornou erro para status '{status}': {mensagem}")

    dados = body.get("data", [])
    if not isinstance(dados, list):
        raise RuntimeError(f"Resposta inesperada da API para status '{status}'")

    for item in dados:
        item["status"] = status

    return dados


def para_data_excel(valor):
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip().split("T")[0]
    partes = texto.split("-")
    if len(partes) != 3:
        return None
    ano, mes, dia = partes
    if len(ano) != 4 or len(mes) != 2 or len(dia) != 2:
        return None
    if not (ano.isdigit() and mes.isdigit() and dia.isdigit()):
        return None
    return date(int(ano), int(mes), int(dia))


def montar_dataframe(ano: int, mes: int) -> pd.DataFrame:
    linhas: List[dict] = []

    for status in STATUS_LISTA:
        print(f"Buscando servidores — {status} ({mes:02d}/{ano})...")
        linhas.extend(buscar_servidores_por_status(ano, mes, status))

    if not linhas:
        return pd.DataFrame(columns=COLUNAS_EXPORT)

    df = pd.DataFrame(linhas)
    for coluna in COLUNAS_EXPORT:
        if coluna not in df.columns:
            df[coluna] = None

    df = df[COLUNAS_EXPORT]
    for coluna in COLUNAS_DATA:
        df[coluna] = df[coluna].map(para_data_excel)
    return df


def exportar_excel(df: pd.DataFrame, ano: int, mes: int) -> str:
    data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_arquivo = f"relatorio_lp_status_{ano}_{mes:02d}_{data_hora}.xlsx"
    diretorio_script = os.path.dirname(os.path.abspath(__file__))
    caminho = os.path.join(diretorio_script, nome_arquivo)

    with pd.ExcelWriter(
        caminho,
        engine="openpyxl",
        date_format="DD/MM/YYYY",
        datetime_format="DD/MM/YYYY",
    ) as escritor:
        df.to_excel(escritor, index=False, sheet_name="Servidores")

    return caminho


def main():
    load_dotenv()
    autenticar_api()

    print(f"Exportando relatório LP — mês {MES:02d}/{ANO}")
    df = montar_dataframe(ANO, MES)
    caminho = exportar_excel(df, ANO, MES)

    print(f"Total de linhas: {len(df)}")
    print(f"Arquivo gerado: {caminho}")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        try:
            main()
        except (RequestException, RuntimeError) as erro:
            print(f"Falha na exportação: {erro}", file=sys.stderr)
            sys.exit(1)
