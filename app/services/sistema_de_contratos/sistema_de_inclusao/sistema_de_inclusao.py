# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports de terceiros
import logging
import traceback
import os

# Imports locais
from app.config.requests import requests_session
from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao
from app.models.base.Municipio import Municipio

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
        return {"status": "error", "message": "Erro ao fazer requisição á API."}, 500