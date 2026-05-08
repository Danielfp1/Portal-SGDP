# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import os
import logging
import traceback
from urllib import response

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify

# Imports locais
from app.config.requests import requests_session
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_ferias_coletivas(page, query, status, id, ano, tipo):
    """
    Busca as férias coletivas de acordo com o usuário do sistema
    """

    try:
        # Gera o json de acordo passando o ID da regional
        json_payload = {
            "servidor_id": session["servidor"]["id"],
            "page": page,
            "page_size": 15,
            "query": query,
            "status": status,
            "id": id,
            "ano": ano,
            "tipo": tipo
        }

        #Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas",
            json=json_payload
        )

        # Armazena os dados da resposta
        data = response.json()

        return data
    
    except Exception as e:

        # Exibe mensagem de erro e volta para a página inicial
        return {
            "status": "error",
            "message": "Falha ao buscar os servidores.",
            "traceback": traceback.format_exc(),
            "error": str(e)
        }

def buscar_afastamentos_por_vinculo_id(vinculo_id, ano):
    """
    Busca as ocorrências das férias coletivas por id do vinculo
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_afastamento/{vinculo_id}",
            headers={"Content-Type": "application/json"},
            params={"ano": ano}
        )
    
        # Armazena os dados da resposta
        data = response.json()
        
        # Return the parsed data
        return data
    
    except Exception as e:
        logging.error(f"Erro ao buscar ocorrências por vínculo: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados do modal."}, 500
    
def buscar_dados_por_vinculo_id(vinculo_id, ano, escola_id = None):
    """
    Busca as férias coletivas de acordo com o ID do vínculo
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas_por_vinculo_id/{vinculo_id}",
            json={"ano": ano, "escola_id": escola_id if escola_id else None},
            headers={"Content-Type": "application/json"}
        )

        # Armazena a resposta 
        data = response.json()

        # Devolve os dados
        return data
    
    except Exception as e:
        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao buscar dados do vínculo.", "error")
        logging.error('Erro ao buscar os dados do vínculo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))

def buscar_dados_sem_mdl_por_vinculo_id(vinculo_id, ano):
    """
    Busca as férias coletivas de acordo com o ID do vínculo
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_ferias_coletivas_sem_mdl_por_vinculo_id/{vinculo_id}",
            headers={"Content-Type": "application/json"},
            json={"ano": ano}
        )

        # Armazena a resposta 
        data = response.json()

        # Devolve os dados
        return data
    
    except Exception as e:
        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao buscar dados do vínculo.", "error")
        logging.error('Erro ao buscar os dados do vínculo: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))

def validar_ferias(vinculo_id, ano: str, resposta, ferias_id: int, usuario_id: int, analisado_por: int, justificativa: str = None):
    """
    Valida as férias coletivas de acordo com o ID do vínculo
    """

    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/validar_ferias_coletivas/{vinculo_id}",
            json={"ano": ano, "resposta": resposta, "ferias_id": int(ferias_id), "usuario_id": usuario_id, "analisado_por": analisado_por, "justificativa": justificativa if resposta=="rejeitar" else "O servidor foi analisado."},
            headers={"Content-Type": "application/json"}
        )

        # Armazena a respota em uma variável
        data = response.json()

        # Devolve os dados
        return data
    
    except Exception as e:
        # Exibe mensagem de erro e volta para a página inicial
        flash("Erro ao validar férias coletivas.", "error")
        logging.error('Erro ao validar férias coletivas: ' + str(e) + '\n' + traceback.format_exc())
        return redirect(url_for("sistema_de_ferias_coletivas.consultar_ferias_page", **request.args))
    
def buscar_municipios_service(tipo, id):
    """
    Busca os municípios disponíveis.
    """
    try:
        # FAz a requisição para a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_municipios",
            json={"tipo": tipo, "id": id},
            headers={"Content-Type": "application/json"}
        )
        
        # Busca os JSON da resposta
        data = response.json()

        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar municípios: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar municípios."}
    
def buscar_regionais(tipo: str = None):
    """
    Busca as regionais que possuem analises disponíveis.
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_regionais",
            json={"tipo": tipo if tipo else None},
            headers={"Content-Type": "application/json"}
        )
        
        # Armazena os dados da resposta
        data = response.json()

        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar regionais: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar regionais."}
    
def buscar_escolas_por_municipio(regional_id: int, municipio_id: int, servidor_id: int):
    """
    Busca as escolas de acordo com o município.
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_escolas_por_municipio",
            json={"regional_id": regional_id, "municipio_id": municipio_id, "servidor_id": servidor_id},
            headers={"Content-Type": "application/json"}
        )

        # Armazena os dados da resposta
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data['status'] == 'error':
            return jsonify({"status": "error", "message": data['message']})
        
        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar escolas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar escolas."}
    
def buscar_vinculos_por_cpf(cpf):
    """
    Busca os vínculos de acordo com o CPF do servidor.
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_vinculos",
            json={"cpf": cpf},
            headers={"Content-Type": "application/json"}
        )

        # Armazena os dados da resposta
        data = response.json()

        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar vínculos: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar vínculos."}
    
def retornar_ferias(vinculo_id, ano, usuario_id):
    """
    Usado para retornar uma análise de férias para a regional
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/retornar_ferias",
            json={"vinculo_id": vinculo_id, "ano": ano, "usuario_id": usuario_id},
            headers={"Content-Type": "application/json"}
        )

        # Armazena os dados da resposta
        data = response.json()

        # Devolve os dados
        return data

    except Exception as e:
        logging.error(f"Erro ao buscar vínculos: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar vínculos."}

def buscar_servidores_sem_modulacao(servidor_id: int, query: str, status: str, page: int, ano: str, tipo: str, regional_id: int = None):
    """
    Busca os servidores que não possuem modulação de acordo com a regional do usuário
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/buscar_servidores_sem_modulacao",
            json={"servidor_id": servidor_id, 
                  "query": query, 
                  "status": status, 
                  "page": page,
                  "ano": ano,
                  "tipo": tipo,
                  "regional_id": regional_id
                },
            headers={"Content-Type": "application/json"}
        )

        # Armazena os dados da resposta
        data = response.json()

        # Verifica se a requisição foi bem sucedida
        if data['status'] == "error":
            logging.error(f"Erro ao buscar servidores sem modulação: {data['traceback']}")
            return {"status": "error", "message": data['message']}
        
        return data
    
    except Exception as e:
        logging.error(f"Erro ao buscar servidores sem modulação: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar servidores sem modulação."}

def buscar_quantitativos_por_regional_service(ano):
    """
    Busca os quantitativos de férias coletivas por coordenação regional.
    """
    try:
        # Chama a API
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/relatorio_por_regional",
            json={"ano": ano},
            headers={"Content-Type": "application/json"}
        )

        # Armazena os dados da resposta
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao buscar quantitativos por regional: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar quantitativos por regional."}

def gerar_txt_ferias_coletivas(folha_ref, ano):
    """
    Busca os dados e monta o txt com os servidores que foram aprovados para as férias coletivas
    """

    # Busca os dados na API
    # response = requests_session.get(
    #         f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias_coletivas/relatorio_por_regional",
    #         headers={"Content-Type": "application/json"}
    #     )
    
    # if response['status'] == 'error':
    #     return
    
    vinculos = VinculosFeriasColetivas.query\
        .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
        .filter(
            VinculosFeriasColetivas.status == "ANALISADO",
            VinculosFeriasColetivas.analise_final == 1,
            VinculosFeriasColetivas.ano == ano
        ).all()

    cont = 1
    linhas = []

    for vinculo in vinculos:
        if cont == 1:
            linha = f"{cont};000000006;{folha_ref};{datetime.now().date().strftime('%d/%m/%Y')}\n"
        else:
            linha  = f"2;{vinculo.vinculo.vinculo:08d};S\n"
        
        linhas.append(linha)
        cont += 1

    linhas.append(f"9;{cont:09}")
    return linhas