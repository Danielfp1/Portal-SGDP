# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports locais
from app.services.sistema_de_atestados.sistema_de_atestados import api_request

################################################################################################################################################################################################
# Services de Encaminhamento
################################################################################################################################################################################################

def buscar_encaminhamento():
    """
    Busca os registros de unidades com encaminhamentos.
    """

    return api_request("get", "buscar_encaminhamento")

def buscar_unidades_encaminhamento():
    """
    Busca unidades para encaminhamento.
    """

    return api_request("get", "buscar_unidades_encaminhamento")

def buscar_vinculos_por_nome(query):
    """
    Busca vínculos.
    """
    json={'query': query}

    return api_request("post", "buscar_vinculos_por_nome", json)
    
def busca_vinculos_por_cpf(query):
    """
    Busca vínculos.
    """
    json={'query': query}

    return api_request("post", "busca_vinculos_por_cpf", json)

def cadastrar_encaminhamento(unidade_lotacao_mdl, unidade_superior_mdl, vinculos_chefia_ids):
    """
    Cadastra um novo encaminhamento.
    """
    json={'unidade_lotacao_mdl': unidade_lotacao_mdl, 'unidade_superior_mdl': unidade_superior_mdl, 'vinculos_chefia_ids': vinculos_chefia_ids}

    return api_request("post", "cadastrar_encaminhamento", json)
    
def editar_encaminhamento(encaminhamento_id, unidade_lotacao_mdl, vinculos_chefia_ids, vinculos_chefia_id_antigos, unidade_superior_mdl):
    """
    Edita um encaminhamento.
    """
    json={'encaminhamento_id': encaminhamento_id, 'unidade_lotacao_mdl': unidade_lotacao_mdl, 'vinculos_chefia_ids': vinculos_chefia_ids, 'vinculos_chefia_id_antigos': vinculos_chefia_id_antigos, 'unidade_superior_mdl': unidade_superior_mdl}

    return api_request("post", "editar_encaminhamento", json)
    
def deletar_encaminhamento(encaminhamento_id):
    """
    Deleta um encaminhamento.
    """
    json={'encaminhamento_id': encaminhamento_id}

    return api_request("post", "deletar_encaminhamento", json)
    
################################################################################################################################################################################################
# Services de Solicitações
################################################################################################################################################################################################

def buscar_encaminhamento_excecao():

    return api_request("get", "buscar_encaminhamento_excecao")

def cadastrar_encaminhamento_excecao(vinculo_id, unidade_id):
    json={'vinculo_id': vinculo_id, 'unidade_id': unidade_id}

    return api_request("post", "cadastrar_encaminhamento_excecao", json)

def editar_encaminhamento_excecao(encaminhamento_id, vinculo_id, unidade_id):
    json={'encaminhamento_id': encaminhamento_id, 'vinculo_id': vinculo_id, 'unidade_id': unidade_id}
    
    return api_request("post", "editar_encaminhamento_excecao", json)

def deletar_encaminhamento_excecao(encaminhamento_id):
    json={'encaminhamento_id': encaminhamento_id}
    
    return api_request("post", "deletar_encaminhamento_excecao", json)