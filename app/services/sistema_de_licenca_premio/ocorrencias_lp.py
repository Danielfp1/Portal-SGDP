# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import os

from app.config.requests import requests_session


# Cadastrar LP Services
def buscar_dados_ranking_service(payload):
    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_dados_ranking",
        json=payload
    )
    return response.json() or {}

# def get_ocorrencias_vinculo_service(data):
#     return requests_session.post(
#         f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_vinculo",
#         json=data
#     )

# Gerar Deferimento Services
def verificar_servidor_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/verificar_servidor_gevan",
        json=data
    )

def cadastrar_ocorrencia_manual_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/incluir_ocorrencia_gevan_manual",
        json=data
    )

def excluir_ocorrencia_manual_gevan_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/excluir_ocorrencia_gevan_manual",
        json=data
    )

def enviar_servidor_gefop_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/enviar_servidor_gefop",
        json=data
    )

def get_ocorrencias_manuais_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_manuais_vinculo",
        json=data
    )

def buscar_pdf_service(id_afastamento):
    # Busca apenas o JSON com o caminho na API
    return requests_session.get(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/buscar_caminho_pdf/{id_afastamento}"
    )

def concluir_gefop_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/concluir_gefop",
        json=data
    )

def gerenciar_lock(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/gerenciar_lock",
        json=data
    )

def get_ocorrencias_validadas_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/get_ocorrencias_validadas_vinculo",
        json=data
    )

def validar_ocorrencia_vinculo_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/validar_ocorrencia_vinculo",
        json=data
    )

def marcar_sem_ocorrencias_service(data):
    return requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/marcar_sem_ocorrencias", # Removido o _service do final
        json=data
    )

