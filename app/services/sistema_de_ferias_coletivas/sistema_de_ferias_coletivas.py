# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session

# Imports locais
from app.config.requests import requests_session

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_ferias_coletivas():
    """
    Busca as férias coletivas de acordo com o usuário do sistema
    """

    try:
        # Busca os dados da página  
        page = request.args.get('page', 1, type=int)
        query = request.args.get('query', '', type=str)

        json_payload = {
            "servidor_id": session["servidor"]["id"],
            "page": page,
            "page_size": 15
        }

        #Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas",
            json=json_payload
        )

        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data["status"] == "error":
            logging.error(f"{data['message']} - {data['traceback']}")
            flash(data["message"], data["status"])
            return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

        ferias_coletivas = data.get("ferias_coletivas", [])
        current_page = data.get('page', page)
        total_pages = data.get('pages', 1)

        return render_template(
            "sistema_de_ferias_coletivas/consultar_ferias/consultar_ferias.html",
            ferias_coletivas=ferias_coletivas,
            page=current_page,
            pages=total_pages,
            query=query,
            voltar_href=url_for('sistema_de_ferias_coletivas.home_page')
        )
    except Exception as e:

        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro na rota principal.", "error")
        logging.error('Erro ao buscar os dados das férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.home_page", **request.args))

def buscar_ocorrencias_modal(vinculo_id):
    """
    Busca as ocorrências das férias coletivas por id
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ocorrencia/{vinculo_id}",
            headers={"Content-Type": "application/json"}
        )
        # Check if the response is empty
        if response.status_code != 200 or not response.text.strip():
            logging.error(f"Erro: Resposta vazia ou status inesperado: {response.status_code}")
            return {"status": "error", "message": "Erro ao buscar dados do modal."}, 500
        
        # Attempt to parse JSON
        try:
            data = response.json()
        except Exception as e:
            logging.error(f"Erro ao decodificar JSON: {str(e)}")
            return {"status": "error", "message": "Erro ao processar resposta JSON."}, 500

        # Return the parsed data
        return data, 200
    
    except Exception as e:
        logging.error(f"Erro ao buscar ocorrências por vínculo: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados do modal."}, 500