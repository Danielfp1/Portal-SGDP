import os
import logging
import pandas as pd
import numpy as np
from datetime import datetime


# =====================================================================================================
# Normalização para JSON (resolve Timestamp / NaN / numpy)
# =====================================================================================================

def normalizar_para_json(valor):
    """
    Converte valores pandas/numpy para tipos compatíveis com JSON.
    """

    if pd.isna(valor):
        return None

    if isinstance(valor, pd.Timestamp):
        return valor.strftime("%Y-%m-%d")

    if isinstance(valor, (np.integer,)):
        return int(valor)

    if isinstance(valor, (np.floating,)):
        return float(valor)

    return valor


def normalizar_registro(registro: dict) -> dict:
    """
    Normaliza um registro inteiro.
    """
    return {
        chave: normalizar_para_json(valor)
        for chave, valor in registro.items()
    }


# =====================================================================================================
# Gerar caminho do arquivo Excel
# =====================================================================================================

def gerar_caminho_arquivo(mes: int, ano: int) -> str:
    """
    Gera o caminho do arquivo Excel baseado no mês e ano.
    """
    mes_str = f"{mes:02d}"
    referencia = f"{mes_str}{ano}"

    caminho = os.path.join(
        "Z:\\",
        "SUPGDP",
        f"ASSESSORIA SUPGDP\\{ano}",
        "Gratificacoes",
        f"mes {mes_str}",
        f"Base Calculos para Envio {referencia}.xlsx"
    )

    print(f"[BASE] Caminho gerado: {caminho}")
    return caminho


# =====================================================================================================
# Extrair dados do Excel
# =====================================================================================================

def extrair_dados_excel(mes: int = None, ano: int = None) -> list:
    """
    Lê o Excel e retorna uma lista de dicionários pronta para envio em lote.

    Returns:
        list[dict]
    """

    try:
        agora = datetime.now()
        mes = mes or agora.month
        ano = ano or agora.year

        caminho_arquivo = gerar_caminho_arquivo(mes, ano)

        if not os.path.exists(caminho_arquivo):
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

        print(f"[BASE] Carregando arquivo...")

        df = pd.read_excel(caminho_arquivo, skiprows=1)

        # Remove primeira coluna vazia
        if len(df.columns) > 0 and str(df.columns[0]).startswith("Unnamed"):
            df = df.drop(df.columns[0], axis=1)

        # Remove linhas totalmente vazias
        df = df.dropna(how="all")

        print(f"[BASE] Registros encontrados: {len(df)}")

        # Adiciona referência temporal
        df["mes_referencia"] = mes
        df["ano_referencia"] = ano

        # Converte para lista de dict
        dados = df.to_dict(orient="records")

        print(f"[BASE] Normalizando registros para JSON...")

        dados_normalizados = [
            normalizar_registro(registro)
            for registro in dados
        ]

        print(f"[BASE] Dados convertidos e normalizados")

        return dados_normalizados

    except Exception as e:
        logging.error(f"[BASE] Erro ao extrair dados da planilha: {e}", exc_info=True)
        return []


# =====================================================================================================
# Dividir em lotes
# =====================================================================================================

def dividir_em_lotes(lista: list, tamanho_lote: int = 100) -> list:
    """
    Divide uma lista em sublistas menores (lotes).
    """

    if not lista:
        return []

    lotes = [
        lista[i:i + tamanho_lote]
        for i in range(0, len(lista), tamanho_lote)
    ]

    print(f"[BASE] Total de lotes gerados: {len(lotes)}")
    return lotes
