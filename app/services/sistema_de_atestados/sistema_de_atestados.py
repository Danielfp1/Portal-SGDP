# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import os
import logging
import traceback

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify

# Imports locais
from app.config.requests import requests_session
from app.models.sistema_de_atestados.EncaminhamentoExcecao import EncaminhamentoExcecao

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_encaminhamento_excecao(query: str):
    """
    Busca os registros de unidades com encaminhamentos especiais.
    """

    try:
        # Gera json para requisição a API
        json_payload = {
            'query': query
        }

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_encaminhamento_excecao",
            json = json_payload,
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar encaminhamentos exceções: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Error ao buscar encaminhamentos exceções"
        }
    
def buscar_unidades():
    """
    Busca unidades.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_unidades',
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar unidades: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar unidades.'}
    
def cadastrar_encaminhamento_excecao(unidade_lotacao_mdl, unidade_superior_mdl):
    """
    Cadastra um novo encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/cadastrar_encaminhamento_excecao',
            json={'unidade_lotacao_mdl': unidade_lotacao_mdl, 'unidade_superior_mdl': unidade_superior_mdl},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao cadastrar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao cadastrar encaminhamento.'}
    
def editar_encaminhamento_excecao(encaminhamento_id, unidade_lotaca_mdl, unidade_superior_mdl):
    """
    Edita um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/editar_encaminhamento_excecao',
            json={'encaminhamento_id': encaminhamento_id, 'unidade_lotaca_mdl': unidade_lotaca_mdl, 'unidade_superior_mdl': unidade_superior_mdl},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao editar encaminhamento.'}
    
def deletar_encaminhamento_excecao(encaminhamento_id):
    """
    Deleta um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_encaminhamento_excecao',
            json={'encaminhamento_id': encaminhamento_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar encaminhamento.'}