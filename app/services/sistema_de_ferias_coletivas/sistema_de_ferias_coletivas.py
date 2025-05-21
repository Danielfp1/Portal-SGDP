# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify

# Imports locais
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_ferias_coletivas(page, query, status, escola_id):
    """
    Busca as férias coletivas de acordo com o usuário do sistema
    """

    try:
        json_payload = {
            "servidor_id": session["servidor"]["id"],
            "page": page,
            "page_size": 15,
            "query": query,
            "status": status,
            "escola_id": escola_id
        }

        #Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas",
            json=json_payload
        )

        data = response.json()

        return data
    except Exception as e:

        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

def buscar_afastamentos_por_vinculo_id(vinculo_id):
    """
    Busca as ocorrências das férias coletivas por id do vinculo
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_afastamento/{vinculo_id}",
            headers={"Content-Type": "application/json"}
        )
        
        # Armazena os dados da resposta
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
        
        # Return the parsed data
        return data
    
    except Exception as e:
        logging.error(f"Erro ao buscar ocorrências por vínculo: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados do modal."}, 500
    
def buscar_dados_por_vinculo_id(vinculo_id):
    """
    Busca as férias coletivas de acordo com o ID do vínculo
    """
    try:
        # Chama a API
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas_por_vinculo_id/{vinculo_id}",
            headers={"Content-Type": "application/json"}
        )

        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))

        # Devolve os dados
        return data
    
    except Exception as e:
        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao buscar dados do vínculo.", "error")
        logging.error('Erro ao buscar os dados do vínculo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
    
def validar_ferias(vinculo_id, resposta, justificativa: str = None):
    """
    Valida as férias coletivas de acordo com o ID do vínculo
    """

    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/validar_ferias_coletivas/{vinculo_id}",
            json={"resposta": resposta, "justificativa": justificativa if resposta=="aprovar" else None},
            headers={"Content-Type": "application/json"}
        )

        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))

        # Devolve os dados
        return data
    
    except Exception as e:
        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao validar férias coletivas.", "error")
        logging.error('Erro ao validar férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
    
def buscar_municipios(servidor_id):
    """
    Busca os municípios disponíveis.
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_municipios",
            json={"servidor_id": servidor_id},
            headers={"Content-Type": "application/json"}
        )

        data = response.json()

        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar municípios: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar municípios."}
    
def buscar_escolas_por_municipio(municipio_id):
    """
    Busca as escolas de acordo com o município.
    """
    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_escolas_por_municipio",
            json={"municipio_id": municipio_id},
            headers={"Content-Type": "application/json"}
        )

        data = response.json()

        if data['status'] == 'error':
            return jsonify({"status": "error", "message": data['message']})
        
        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar escolas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar escolas."}