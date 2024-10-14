from datetime import datetime

from app.config.db import db

from app.models.Atualizacao import Atualizacao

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


def get_webscraping_info() -> dict:
    """
    Retorna um dicionário com informações para a página de webscraping.

    Returns:
        dict: Dicionário com informações para a página de webscraping.
    """
    
    # Dicionário com informações sobre os webscrapings
    webscrapings = \
    [
        {"nome": "Unidades", "descricao": "Busca todas as unidades visíveis no RHNet.", "service": "buscar_unidades", "funcao": "buscar_unidades()"},
        {"nome": "Escola estrutura", "descricao": "Busca Escola Estrutura.xlsx no Goiás 360 para buscar algumas informações extras sobre as unidades.", "service": "buscar_escola_estrutura", "funcao": "buscar_escola_estrutura()"},
        {"nome": "Analítico", "descricao": "Busca o relatório analítico de modulação no Goiás 360.", "service": "buscar_analitico", "funcao": "buscar_analitico()"},
        {"nome": "Rubricas", "descricao": "Busca as rubricas visíveis no RHNet.", "service": "buscar_rubricas", "funcao": "buscar_rubricas()"},
        {"nome": "Arquivo geral", "descricao": "Busca o arquivo geral dos servidores e pessoas sem vínculo (estagiários) para o mês atual no RHNet.", "service": "buscar_folha", "funcao": "buscar_folha()"},
        {"nome": "Cargos", "descricao": "Busca todos os cargos visíveis no RHNet.", "service": "buscar_cargos", "funcao": "buscar_cargos()"},
        {"nome": "Funções", "descricao": "Busca as funções registradas na modulação.", "service": "buscar_funcoes", "funcao": "buscar_funcoes()"},
    ]

    # Retorna o dicionário
    return webscrapings

def get_update_info() -> dict:
    """
    Retorna um dicionário com informações para a página de atualizações.

    Returns:
        dict: Dicionário com informações para a página de atualizações.
    """
    
    # Dicionário com informações sobre as atualizações
    atualizacoes = \
    [
        {"nome": "Cargos", "descricao": "Atualiza as tabelas SGDP_CARGOS_GRUPOS e SGDP_CARGOS.", "tabela": "SGDP_CARGOS"},
        {"nome": "Funções", "descricao": "Atualiza a tabela SGDP_FUNCOES.", "tabela": "SGDP_FUNCOES"}
    ]

    # Busca a última atualização de cada tabela
    for atualizacao in atualizacoes:
        atualizacao_obj = Atualizacao.query.filter_by(tabela=atualizacao["nome"]).first()

        if atualizacao_obj:
            atualizacao["ultima_atualizacao"] = atualizacao_obj.data.strftime("%d/%m/%Y %H:%M:%S")
        else:
            atualizacao["ultima_atualizacao"] = "Não encontrado."

    # Retorna o dicionário
    return atualizacoes