# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports locais
from app.services.sistema_de_atestados.sistema_de_atestados import api_request

################################################################################################################################################################################################
# Services de Devoluções
################################################################################################################################################################################################

def buscar_devolucoes(status, page, per_page):
    json={'status': status, 'page': page, 'per_page': per_page}
    
    return api_request("get", "buscar_devolucoes", json)

def confirmar_analise_devolucao(devolucoes):
    json={'devolucoes': devolucoes}

    return api_request("post", "confirmar_analise_devolucao", json)

def retornar_devolucao_para_analise(devolucoes):
    json={'devolucoes': devolucoes}

    return api_request("post", "retornar_devolucao_para_analise", json)