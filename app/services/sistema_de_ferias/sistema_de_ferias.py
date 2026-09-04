# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import os
import logging
import traceback
from urllib import response

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify
from sqlalchemy import cast, Date, desc, func

# Imports locais
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Cargo import Cargo
from app.models.base.Ferias import Ferias
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias
from app.models.sistema_de_ferias.ProcessoFerias import ProcessoFerias

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_processos_sei_service():
    
    """
    Service responsável por buscar na API os processos SEI
    da SUFOP.
    """
    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_processos_sei",
        )

        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao buscar processos SEI: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar os processos SEI."}

def buscar_dados_ferias_por_processo_service(processo):
    """ 
    Busca as informações do vinculo de acordo com o numero do processo
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_dados_ferias_por_processo",
            params={"processo": processo},
        )
    
        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()
        
        # Return the parsed data
        return data
    
    except Exception as e:
        logging.error(f"Erro ao buscar dados das férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados das férias."}

def buscar_ferias_cadastradas_service():
    """
    Service responsável por buscar na API as férias
    já cadastradas nos processos SEI da SUFOP.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_ferias_cadastradas",
        )

        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao buscar férias cadastradas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as férias cadastradas."}

def verificar_vinculos_por_cpf_service(cpf):
    """
    Consulta na API os vínculos de um servidor a partir do CPF e retorna,
    para cada vínculo, a indicação de se já existe (ou não) um processo de
    férias associado. Usado pelo modal "Criar processo" da página de Processos SEI.

    Resposta esperada da API:
        {
            "status": "success",
            "servidor": {"cpf": "...", "nome": "..."},
            "vinculos": [
                {"vinculo": 123, "cargo": "...", "lotacao": "...", "situacao": "...",
                 "tem_processo": true, "processo": "202500012345678"},
                {"vinculo": 456, "cargo": "...", "lotacao": "...", "situacao": "...",
                 "tem_processo": false, "processo": null}
            ]
        }
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/verificar_vinculos_por_cpf",
            params={"cpf": cpf},
        )

        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao verificar vínculos por CPF: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao verificar os vínculos do servidor."}

def cadastrar_ferias_service(dados, usuario_id):
    """
    Service responsável por encaminhar os dados
    de cadastro de férias para a API.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/cadastrar_ferias",
            json={**dados, "usuario_id": usuario_id},   
        )

        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao cadastrar férias: {str(e)}\n"f"{traceback.format_exc()}")
        return {"status": "error","message": "Erro ao cadastrar férias."}

def excluir_ferias_service(ferias_id, usuario_id):
    """
    Service responsável por solicitar à API a exclusão definitiva de um
    cadastro de férias (linha de SGDP_SISTEMA_FERIAS_FERIAS).

    Acionado pelo botão "Excluir" da página de consulta de férias.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/excluir_ferias",
            json={"id": ferias_id, "usuario_id": usuario_id},
        )

        # Diferente dos demais services deste arquivo, aqui não usamos
        # raise_for_status: num 400/404 a mensagem da API ("registro não
        # encontrado", por exemplo) é útil ao usuário e seria perdida na exceção.
        data = response.json() if response.content else None

        if not data:
            return {
                "status": "error",
                "message": f"A API não respondeu à exclusão (erro {response.status_code}).",
            }

        return data

    except Exception as e:
        logging.error(f"Erro ao excluir o cadastro de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao excluir o cadastro de férias."}

def atualizar_processos_sei_service():
    """
    Atualiza no banco de dados os processos abertos do SEI da unidade
    SEDUC/SUFOP-06630. Feito para ser acionado pelo botão "Atualizar" da
    página de Processos SEI do Sistema de Férias.

    Returns:
        dict: Mensagem de sucesso, quantidade de processos e horário da atualização.
    """

    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/atualizar_processos_sei")

    data = response.json()

    return data