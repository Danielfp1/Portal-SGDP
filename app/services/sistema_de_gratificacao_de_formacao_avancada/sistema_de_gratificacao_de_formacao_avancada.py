# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from dateutil.relativedelta import relativedelta
import os
import locale

# Imports de terceiros
from flask import session

# Imports locais
from app.config.requests import requests_session

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################



def enviar_processo_analise_service(id, processo):

    try:
        # Faz a requisição para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/enviar_processo_analise', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "processo": processo
        })

        # Busca a resposta da API
        data = response.json()

        return data

    except Exception as e:
        return {
            "status": "error",
            "message": f"Ocorreu um erro na requisição: {str(e)}"
        }


def enviar_processo_assinaturas_service(id, processo, resposta, acao):

    try:
        if acao == "deferir":
            # Define a localidade para português do Brasil
            locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')

            # Busca os dados do processo
            response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_processo/{id}', headers={"Content-Type": "application/json"})
            data = response.json()

            # Verifica se foi bem sucedido
            if data['status'] == 'error':
                raise Exception(f"Não foi possível buscar dados do processo de ID {id}")
            
            # Armazena os dados dentro de uma variável
            processo = data['data']

            # Busca a referência da folha de pagamento
            hoje = datetime.now()
            dia_atual = hoje.day
            
            # Caso a seja posterior a dia 20 -> folha do mês seguinte
            if dia_atual > 20:
                hoje = hoje + relativedelta(months=1)

            # Verifica a porcentagem para definir valores
            if processo['porcentagem'] == '40%':
                titulo = 'mestrado'
                porcentagem = "40% (quarenta por cento)"
            else:
                titulo = 'Doutorado'

                if processo['porcentagem'] == '10%':
                    porcentagem = "10% (dez por cento)"
                else:
                    porcentagem = "50% (cinquenta por cento)"

            resposta = f"Acolho a manifestação supra e concedo ao (à) servidor(a) Gratificação de Formação Avançada, a nível de {titulo}, à razão de {porcentagem}, a partir de 01 de {hoje.strftime('%B')} de {hoje.year}."

        # Faz a requisição para a API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/analisar_processo', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "processo": processo,
            "resposta": resposta,
            "acao": acao
        })

        # Busca a resposta da API
        data = response.json()

        return data

    except Exception as e:
        return {
            "status": "error",
            "message": f"Ocorreu um erro ao realizar o serviço.",
            "traceback":  str(e)
        }

def get_unidades_destino_service(id):
    try:
        dados_processo = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/buscar_dados_processo/{id}', headers={"Content-Type": "application/json"})
        dados_processo_json = dados_processo.json()
        if dados_processo_json['status'] == 'error':
            raise Exception(f"Não foi possível buscar dados do processo de ID {id}")
        
        if len(dados_processo_json['data']['vinculos']) > 1:
            # Verifica se tem mais de uma lotação e define as unidades 
            if dados_processo_json['data']['vinculos'][0]['mdl_superior'] == dados_processo_json['data']['vinculos'][1]['mdl_superior']:
                unidades_destino = [f'{dados_processo_json['data']['vinculos'][0]['mdl_superior']:04}']
            else:
                unidades_destino = [f'{dados_processo_json['data']['vinculos'][0]['mdl_superior']:04}', f'{dados_processo_json['data']['vinculos'][1]['mdl_superior']:04}']
        else:
            unidades_destino = [f'{dados_processo_json['data']['vinculos'][0]['mdl_superior']:04}']
            
        return unidades_destino

    except Exception as e:
        return None
        

def assinar_processo_service(id, decisao):

    try:
        hoje = datetime.now()
        dia_atual = hoje.day
        
        if dia_atual > 20:
            ref_pagamento = f"{hoje.month+1}{hoje.year}"
        else:
            ref_pagamento = f"{hoje.month}{hoje.year}"
        
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/assinar_processo', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "decisao": decisao,
            "referencia": ref_pagamento
        })
        
        # Busca a resposta da API
        data = response.json()

        return data

    except Exception as e:
        return {
            "status": "error",
            "message": f"Ocorreu um erro na requisição: {str(e)}",
            "traceback": str(e)
        }