# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports locais
from app.services.sistema_de_atestados.sistema_de_atestados import api_request

################################################################################################################################################################################################
# Services de Controle de Permissões
################################################################################################################################################################################################

def buscar_unidades(servidor_id, nivel_acesso = None, mdl = None, rota = None):
    """
    Busca unidades.
    """
    json={'servidor_id': servidor_id, 'nivel_acesso': nivel_acesso, 'mdl': mdl, 'rota': rota}

    return api_request("post", "buscar_unidades", json)

def buscar_servidores_unidade(mdl):
    json={'mdl': mdl}

    return api_request("get", "buscar_servidores_unidade", json)

def cadastra_autorizacao(servidor_id, data_solicitacao, obs, usuario_id):
    json={'servidor_id': servidor_id, 'data_solicitacao': data_solicitacao, 'obs': obs, 'usuario_id': usuario_id}

    return api_request("post", "cadastrar_autorizacao", json)

def inclui_cadastrador(servidor_id):
    json={'servidor_id': servidor_id}

    return api_request("post", "incluir_cadastrador", json)

def desautoriza_cadastro(servidor_id):
    json={'servidor_id': servidor_id}

    return api_request("post", "desautorizar_cadastro", json)

def remove_cadastrador(servidor_id):
    json={'servidor_id': servidor_id}

    return api_request("post", "remover_cadastrador", json)