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
from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

################################################################################################################################################################################################
# Services de Encaminhamento
################################################################################################################################################################################################

def buscar_encaminhamento():
    """
    Busca os registros de unidades com encaminhamentos.
    """

    try:
        
        # Gera json para requisição a API
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_encaminhamento",
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar encaminhamentos: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar encaminhamentos"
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

def buscar_vinculos(query):
    """
    Busca vínculos.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_vinculos',
            json={'query': query},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar vínculos: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar vínculos.'}

def cadastrar_encaminhamento(nivel_analise, unidade_lotacao_mdl, unidade_superior_mdl, vinculo_chefia_id):
    """
    Cadastra um novo encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/cadastrar_encaminhamento',
            json={'nivel_analise': nivel_analise, 'unidade_lotacao_mdl': unidade_lotacao_mdl, 'unidade_superior_mdl': unidade_superior_mdl, 'vinculo_chefia_id': vinculo_chefia_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao cadastrar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao cadastrar encaminhamento.'}
    
def editar_encaminhamento(encaminhamento_id, nivel_analise, unidade_lotacao_mdl, vinculo_chefia_id, vinculo_chefia_id_antigo, unidade_superior_mdl):
    """
    Edita um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/editar_encaminhamento',
            json={'encaminhamento_id': encaminhamento_id, 'nivel_analise': nivel_analise, 'unidade_lotacao_mdl': unidade_lotacao_mdl, 'vinculo_chefia_id': vinculo_chefia_id, 'vinculo_chefia_id_antigo': vinculo_chefia_id_antigo, 'unidade_superior_mdl': unidade_superior_mdl},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao editar encaminhamento.'}
    
def deletar_encaminhamento(encaminhamento_id):
    """
    Deleta um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_encaminhamento',
            json={'encaminhamento_id': encaminhamento_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar encaminhamento.'}
    
################################################################################################################################################################################################
# Services de Solicitações
################################################################################################################################################################################################

def buscar_solicitacao():
    """
    Busca os registros de solicitações de atestado do usuário.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_solicitacao",
            json={'servidor_id': session["usuario"]["servidor_id"]},
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações de atestado do usuário: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar solicitações de atestado"
        }

def buscar_vinculos_usuario():
    """
    Busca os vinculos do usuário.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_vinculos_usuario",
            json={'servidor_id': session["usuario"]["servidor_id"]},
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar vínculos do usuário: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar vínculos do usuário"
        }

def buscar_chefia_unidade(vinculo):
    """
    Busca encarregado da unidade com base no vínculo escolhido.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_chefia_unidade',
            json={'vinculo': vinculo},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar encarregado da unidade: {str(e)}\n{traceback.format_exc()}')

def verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, tipoPeriodo):
    """
    Verifica o limite de atestados associados ao vínculo.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/verificar_limite_atestados',
            json={'solicitacaoId': solicitacaoId, 'vinculo': vinculo, 'data': data, 'duracaoPeriodo': duracaoPeriodo, 'tipoPeriodo': tipoPeriodo},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar atestados do vínculo: {str(e)}\n{traceback.format_exc()}')

def cadastrar_solicitacao(vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, carga_horaria, justificativa, caminho_atestado, caminho_parentesco, entrega_fora_do_prazo):
    """
    Cadastra uma ou mais solicitações novas
    """

    try:

        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/cadastrar_solicitacao',
            json={
                'vinculos': vinculos,
                'categoria_atestado': categoria_atestado,
                'parentesco': parentesco,
                'data_inicio': data_inicio,
                'duracao_periodo': duracao_periodo,
                'tipo_periodo': tipo_periodo,
                'carga_horaria': carga_horaria,
                'justificativa': justificativa,
                'caminho_atestado': caminho_atestado,
                'caminho_parentesco': caminho_parentesco,
                'entrega_fora_do_prazo': entrega_fora_do_prazo
            },
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao cadastrar nova solicitação: {str(e)}\n{traceback.format_exc()}')

def buscar_justificativas(solicitacao_id):

    try:

        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_justificativas',
            json={'solicitacao_id': solicitacao_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar justificativas da solicitação: {str(e)}\n{traceback.format_exc()}')

def editar_solicitacao(solicitacao_id, vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, justificativa, justificativa_id, caminho_atestado, caminho_parentesco):
    """
    Editar uma solicitação de atestado.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/editar_solicitacao',
            json={'editor': session["usuario"]["servidor_id"], 'solicitacao_id': solicitacao_id, 'vinculos': vinculos, 'categoria_atestado': categoria_atestado, 'parentesco': parentesco, 'data_inicio': data_inicio, 'duracao_periodo': duracao_periodo, 'tipo_periodo': tipo_periodo, 'justificativa': justificativa, 'justificativa_id': justificativa_id, 'caminho_atestado': caminho_atestado, 'caminho_parentesco': caminho_parentesco},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao editar solicitação: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao editar solicitação.'}
    
def deletar_solicitacao(solicitacao_id):
    """
    Deleta uma solicitação de atestado.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_solicitacao',
            json={'solicitacao_id': solicitacao_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar solicitação.'}
    
def buscar_solicitacao_analise():
    """
    Busca as solicitações submetidas para análise.
    """

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_solicitacao_analise',
            json={'servidor_id': session["usuario"]["servidor_id"]},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar solicitações para análise'}