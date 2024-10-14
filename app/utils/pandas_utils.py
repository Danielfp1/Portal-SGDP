import os
import logging
import pandas as pd

def exportar_para_excel(data: dict, filename: str) -> None:
    """
    Exporta dados para um arquivo Excel.

    Args:
        data (list): Lista de dicionários contendo os dados a serem exportados.
        filename (str): Nome do arquivo Excel de destino.
    """

    logging.info(f"Criando dataframe para exportar os dados.")
    df = pd.DataFrame(data)

    # Cria o diretório 'data' caso não exista
    if not os.path.exists('dados'):
        os.makedirs('dados')

    df.to_excel(filename, index=False)
    logging.info(f"Dados exportados para o arquivo {filename}.")