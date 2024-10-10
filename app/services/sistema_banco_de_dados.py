from app.config.db import db

def get_tables_data() -> list:
    """
    Retorna uma lista com o nome de todas as tabelas do banco de dados e os 10 primeiros registros de cada uma.

    Returns:
        list List[{tabela: str, dados: list}]: Lista com o nome de todas as tabelas do banco de dados e os 10 primeiros registros de cada uma.
    """
    
    # Obtém a lista de tabelas
    tables = db.Model.metadata.sorted_tables

    # Dicionário para armazenar alguns dados de cada tabela
    table_data = []
    for table in tables:

        # Obtém os 10 primeiros registros de cada tabela
        data = db.session.query(db.Model.metadata.tables[table.name]).limit(10).all()

        # Adiciona o nome da tabela e os dados obtidos ao dicionário
        table_data.append({"tabela": table.name, "dados": data, "colunas": table.columns.keys()})

    # Retorna o dicionário
    return table_data