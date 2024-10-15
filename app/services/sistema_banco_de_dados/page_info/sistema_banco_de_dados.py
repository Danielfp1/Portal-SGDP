from datetime import datetime

from app.config.db import db

from app.models.Atualizacao import Atualizacao

def get_webscraping_info() -> dict:
    """
    Retorna um dicionário com informações para a página de webscraping.

    Returns:
        dict: Dicionário com informações para a página de webscraping.
    """

    # Dicionário com informações sobre os webscrapings
    webscraping = \
    [
        {"nome": "Unidades", "descricao": "Extrai as unidades visíveis no RHNet.", "id": "buscar_unidades", "action": "buscar_unidades()"},
        {"nome": "Escola estrutura", "descricao": "Baixa Escola Estrutura.xlsx no Goiás 360.", "id": "buscar_escola_estrutura", "action": "buscar_escola_estrutura()"},
        {"nome": "Analítico", "descricao": "Baixa analítico de modulação no Goiás 360.", "id": "buscar_analitico", "action": "buscar_analitico()"},
        {"nome": "Rubricas", "descricao": "Extrai as rubricas visíveis no RHNet.", "id": "buscar_rubricas", "action": "buscar_rubricas()"},
        {"nome": "Arquivo geral", "descricao": "Baixa o arquivo completo do mês atual no RHNet.", "id": "buscar_folha", "action": "buscar_folha()"},
        {"nome": "Cargos", "descricao": "Extrai os cargos visíveis no RHNet.", "id": "buscar_cargos", "action": "buscar_cargos()"},
        {"nome": "Funções", "descricao": "Extrai as funções registradas na modulação.", "id": "buscar_funcoes", "action": "buscar_funcoes()"},
    ]

    # Retorna o dicionário
    return webscraping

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