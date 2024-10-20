import logging
import pandas as pd

def exportar_para_excel(data: list, filename: str) -> None:
    """
    Exporta dados para um arquivo Excel.

    Args:
        data (list): Lista de dicionários contendo os dados a serem exportados.
        filename (str): Nome do arquivo Excel de destino.
    """

    logging.info(f"Criando dataframe para exportar os dados.")
    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    logging.info(f"Dados exportados para o arquivo {filename}.")


def retornar_atualizacoes(df1: pd.DataFrame, df2: pd.DataFrame, on: str, colunas: list, suffixes: tuple) -> pd.DataFrame:
    """
    Retorna as atualizações entre dois DataFrames. Recomendado para verificar as diferenças entre dois DataFrames que possuam um identificador único.

    Args:
        df1 (pd.DataFrame): DataFrame 1.
        df2 (pd.DataFrame): DataFrame 2.
        on (str): Coluna de junção.
        colunas (list): Colunas a serem comparadas.
        suffixes (tuple): Sufixos a serem utilizados.

    Returns:
        pd.DataFrame: DataFrame contendo as atualizações.

    Examples:
        >>> df1 = pd.DataFrame({
        ...     'id': [1, 2, 3],
        ...     'value': ['A', 'B', 'C'],
        ... })
        >>> df2 = pd.DataFrame({
        ...     'id': [2, 3, 4],
        ...     'value': ['B', 'C_updated', 'D'],
        ... })
        >>> diff_df = retornar_atualizacoes(df1, df2, "id", ["value"], ("_banco", "_modulacao"))
        >>> print(diff_df)
        >>>    id value_banco value_modulacao
        >>> 1   3           C       C_updated
        >>> 2   4         NaN               D
    """

    # Realiza a junção dos DataFrames de acordo com os parâmetros
    merged = pd.merge(df1, df2, on=on, how='outer', indicator=True, suffixes=suffixes)
    
    # Preenche valores nulos com vazio para evitar problemas na comparação
    merged = merged.replace({pd.NA: '', None: '', 'None': ''})

    # Filtra as linhas que possuem diferenças baseadas nas colunas especificadas
    diff = pd.concat([merged[(merged[col + suffixes[0]] != merged[col + suffixes[1]])] for col in colunas])

    # Remove duplicatas devido à concatenação de linhas a cada coluna diferente entre os DataFrames
    diff = diff.drop_duplicates()

    # Retorna o dataframe contendo as atualizações
    return diff


def retornar_diferencas(df1: pd.DataFrame, df2: pd.DataFrame, source: tuple) -> pd.DataFrame:
    """
    Retorna as linhas únicas entre dois DataFrames. Recomendado para verificar a diferença em uma relação de muitos para muitos.

    Args:
        df1 (pd.DataFrame): DataFrame 1.
        df2 (pd.DataFrame): DataFrame 2.
        source (tuple): Tupla contendo os nomes das fontes dos DataFrames.

    Returns:
        pd.DataFrame: DataFrame contendo as diferenças.

    Examples:
        >>> modulacoes_banco = pd.DataFrame({
        ...     'id': [1, 1, 1],
        ...     'description': ['A', 'B', 'C']
        ... })
        >>> modulacoes_mdl = pd.DataFrame({
        ...     'id': [1, 1, 1],
        ...     'description': ['A', 'B', 'D']
        ... })
        >>> modulacoes_banco['source'] = 'modulacoes_banco'
        >>> modulacoes_mdl['source'] = 'modulacoes_mdl'
        >>> diff_df = retornar_diferencas(modulacoes_banco, modulacoes_mdl, ('modulacoes_banco', 'modulacoes_mdl'))
        >>> print(diff_df)
        >>>    id description source
        >>> 2   1          C   modulacoes_banco
        >>> 2   1          D   modulacoes_mdl
    """

    # Adiciona uma coluna para identificar a origem dos dados
    df1['source'] = source[0]
    df2['source'] = source[1]

    # Realiza a junção dos DataFrames
    diff = pd.concat([df1, df2]).drop_duplicates(subset=df1.columns.difference(['source']), keep=False)

    # Retorna o dataframe contendo as diferenças
    return diff