# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os

# Imports locais
from flask import session
from app.config.requests import requests_session
from app.config.db import db
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao
from app.models.base.Municipio import Municipio
from sqlalchemy import or_


def carregar_dados_contrato_emergencial_page():
    """
    Usado para buscar as informações carregadas na página de solicitar contrato emergencial
    """
    try:
        # Busca a coordenação regional id
        coordenacao_regional_id = session["modulacao"]['unidade']['coordenacao_regional_id']
        coordenacao_regional_id = 4

        # Faz a requisição para a api
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_contratos_inclusao/buscar_dados_contrato_emergencial_page', headers={"Content-Type": "application/json"}, json={
            "coordenacao_regional_id": coordenacao_regional_id
        })

        # Coloca os dados em uma variável
        data = response.json()

        return data
    
    except Exception as e:
        return {"status": "error", "message": f"Erro ao fazer a requisição á API - traceback: {str(e)}", "traceback": str(e)}

def buscar_unidades_por_municipio_service(municipio_id):
    """
    Função utilizada para buscar as unidades dentro daquele município

    Returns: 
        - JSON.
    """

    try:
        # Faz a requisição para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_contratos_inclusao/buscar_unidades_por_municipio', headers={"Content-Type": "application/json"}, json={
            "municipio_id": municipio_id
        })

        # Armazena a resposta da requisição
        data = response.json()
        
        return data

    except Exception as e:
        return {"status": "error", "message": "Erro ao fazer requisição á API.", "traceback": str(e)}, 500
    
def criar_solicitacao_contrato_emergencial(unidade_id, funcao_id, cargo_id, ch_vencimento, obs):
    """
    Função utilizada para criar solicitações de contratos emergenciais
    """
    try:
        # Faz a requisição para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_contratos_inclusao/criar_solicitacao_contrato_emergencial', json={
            "unidade_id": unidade_id,
            "funcao_id": funcao_id,
            "cargo_id": cargo_id,
            "ch_vencimento": ch_vencimento,
            "obs": obs,
            "usuario": {
                "usuario_id": session['usuario']['id'],
                "nome_usuario": session['servidor']['nome']
            }
        })

        # Armazena a resposta da requisição
        data = response.json()

        return data
    
    except Exception as e:
        return {"status": "error", "message": "Erro ao fazer requisição á API.", "traceback": str(e)}, 500

def buscar_solicitacoes_contratos(tipo_contrato, regional, query, page):
    """
    Função utilizada para buscar as solicitações de contrato pela API
    """
    try:
        # Coloca os parametros em um dicionario
        payload = {
            "tipo_contrato": tipo_contrato,
            "regional": regional,
            "query": query,
            "page": page
        }

        # Faz a requisição para a API
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_contratos_inclusao/buscar_solicitacoes_analise', params=payload)

        # Armazena a resposta da requisição
        data = response.json()

        return data
    
    except Exception as e:
        return {"status": "error", "message": "Erro ao fazer requisição á API.", "traceback": str(e)}, 500
