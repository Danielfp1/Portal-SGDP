import sys
import os
import pandas as pd
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from requests import RequestException, Timeout
from itertools import islice
from sqlalchemy import create_engine
from dotenv import load_dotenv


sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.requests import requests_session
from app.config.config import create_context
from app.config.db import db

string_de_conexao = os.getenv('DATABASE_URI')
engine = create_engine(string_de_conexao)



df = pd.read_sql_query(
    """
    SELECT 
        ss.cpf, 
        sv.*, 
        sc.descricao AS cargo
    FROM SGDP_VINCULOS sv
        JOIN SGDP_CARGOS sc 
            ON sv.cargo_id = sc.id 
        JOIN SGDP_SERVIDORES ss 
            ON ss.id = sv.servidor_id 
    WHERE sc.id IN (
            373, 374, 2380, 3106, 3251, 3296, 3677
        )
        AND (sv.data_fim IS NULL OR sv.data_fim > '2025-09-23')
        AND (sv.data_inicio < '2015-07-28')

    UNION ALL

    SELECT 
        ss.cpf, 
        sv.*, 
        sc.descricao AS cargo
    FROM SGDP_VINCULOS sv
        JOIN SGDP_CARGOS sc 
            ON sv.cargo_id = sc.id 
        JOIN SGDP_SERVIDORES ss 
            ON ss.id = sv.servidor_id 
    WHERE sc.id IN (1, 2, 3, 4, 5, 6, 7, 8)
        AND (sv.data_fim IS NULL OR sv.data_fim > '2025-09-23')
        AND (sv.data_inicio < '2015-04-28')
    """,
    engine
)

def checar_lp_usufruidas(lista_vinculos: list[int]) -> dict:
    """
    Recebe uma lista de vínculos e retorna:
    {
        vinculo_id: quantidade_lp_usufruidas
    }
    """

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_lp_usufruidas",
        json={
            "vinculos_id": lista_vinculos
        }
    )

    payload = response.json()

    # compatibilidade com versão antiga da API, se precisar
    if isinstance(payload, list):
        itens = payload
    else:
        itens = payload.get("data", [])

    # Agrupa registros por vínculo
    registros_por_vinculo = {}
    for item in itens:
        v = item["vinculo_id"]
        registros_por_vinculo.setdefault(v, []).append(item)

    resultado = {}

    for vinculo_id, registros in registros_por_vinculo.items():

        # Ordenar por data de início
        registros = sorted(registros, key=lambda x: x["data_de_inicio"])

        lp_usufruidos = 0
        acumulado_dias = 0

        for item in registros:

            inicio = item["data_de_inicio"]
            if isinstance(inicio, str):
                inicio = datetime.strptime(inicio, "%Y-%m-%d").date()

            fim = item["data_de_termino"]
            if isinstance(fim, str):
                fim = datetime.strptime(fim, "%Y-%m-%d").date()

            dias_intervalo = (fim - inicio).days + 1
            acumulado_dias += dias_intervalo

            while acumulado_dias >= 90:
                lp_usufruidos += 1
                acumulado_dias -= 90

        resultado[int(vinculo_id)] = lp_usufruidos

    return resultado

def marcar_lp_usufruidos(mapa_lp: dict):
    """
    Recebe:
    {
        16921: 2,
        243838: 1,
        23082: 3
    }

    E envia no formato exigido pela API:
    {
        "data": [
            { "vinculo_id": 16921, "quantidade_lp_usufruidas": 2 },
            ...
        ]
    }
    """

    data = [
        {
            "vinculo_id": vinculo_id,
            "quantidade_lp_usufruidas": quantidade
        }
        for vinculo_id, quantidade in mapa_lp.items()
    ]

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/marcar_lp_usufruidas",
        json={
            "data": data
        }
    )

    return response

def dividir_em_lotes(lista, tamanho_lote):
    """Divide uma lista em sublistas de tamanho fixo"""
    for i in range(0, len(lista), tamanho_lote):
        yield lista[i:i + tamanho_lote]


if __name__ == "__main__":

    TAMANHO_LOTE = 50

    lista_vinculos_id = df['id'].drop_duplicates().tolist()

    print("Total de vínculos:", len(lista_vinculos_id))

    # Divide em lotes
    lotes = list(dividir_em_lotes(lista_vinculos_id, TAMANHO_LOTE))

    print("Total de lotes:", len(lotes))

    resultados_finais = []

    for i, lote in enumerate(lotes, start=1):
        print(f"\nProcessando lote {i}/{len(lotes)} - {len(lote)} vínculos")

        # 1. Buscar LP usufruídas
        mapa_lp = checar_lp_usufruidas(lote)

        print(f"  → {len(mapa_lp)} vínculos com LP contada")

        # 2. Marcar LP usufruídas
        resposta = marcar_lp_usufruidos(mapa_lp)
        resposta = resposta.json()

        print("  Status:", resposta.get("status"))
        print("  Mensagem:", resposta.get("message"))

        if "detalhes" in resposta:
            print("  Registros afetados:", len(resposta["detalhes"]))
            resultados_finais.extend(resposta["detalhes"])

    print("\nPROCESSAMENTO FINALIZADO")
    print("Total de registros processados:", len(resultados_finais))






