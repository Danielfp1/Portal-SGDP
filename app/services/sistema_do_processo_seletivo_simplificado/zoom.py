# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import requests
import json
import logging

# Imports de terceiros

# Imports locais
from app.utils.exceptions import ErroCriarReuniao, ErroLogarZoom

################################################################################################################################################################################################
# Funções
################################################################################################################################################################################################

def gerar_token_zoom(client_id, client_secret, account_id):

    # Requisição para obter o token de acesso
    response = requests.post("https://zoom.us/oauth/token", auth=(client_id, client_secret), data={
        "grant_type": "account_credentials",
        "account_id": account_id,
    })

    # Verifica se a requisição foi bem-sucedida
    if response.status_code != 200:
        raise ErroLogarZoom("Erro ao obter o token de acesso do Zoom")

    # Retorna o token de acesso
    return response.json().get("access_token")


def criar_reuniao_zoom(token, dia, horaInicio, nomeCandidato):

    # Requisição para criar a reunião
    response = requests.post("https://api.zoom.us/v2/users/me/meetings", 
                            headers={
                                "Authorization": f"Bearer {token}",
                                "Content-Type": "application/json"
                            }, 
                             json={
                                "topic": f"Entrevista Processo Seletivo - {nomeCandidato}",
                                "type": 2,  # 2 = reunião agendada
                                "start_time": f"{dia}T{horaInicio}:00",  # Data e hora no formato UTC
                                "duration": 40,  # Duração em minutos
                                "timezone": "America/Sao_Paulo",
                                "agenda": f"Entrevista: {nomeCandidato}",
                                "settings": {
                                    "host_video": True,
                                    "participant_video": True,
                                    "join_before_host": False,
                                    "mute_upon_entry": True
                                }
                            })

    # Verifica se a requisição foi bem-sucedida
    if response.status_code != 201:
        raise ErroCriarReuniao("Erro ao criar a reunião no Zoom")

    # Retorna os dados da reunião
    meeting_data = response.json()
    links={"idReuniao": meeting_data["id"], "linkCandidato": meeting_data["join_url"], "linkEntrevistador": meeting_data["start_url"]}
    return links


def excluir_reuniao_zoom(meeting_id, client_id, client_secret, account_id):

    # Requisição para excluir a reunião
    token = gerar_token_zoom(client_id, client_secret, account_id)
    response = requests.delete(f"https://api.zoom.us/v2/meetings/{meeting_id}", headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    })

    # Verifica se a requisição foi bem-sucedida
    if response.status_code != 204:
        logging.info("Erro ao excluir a reunião:", response.text)
        return False
    
    # Se a reunião foi excluída com sucesso, retorna True
    logging.info("Reunião excluída com sucesso!")
    return True


def agendar_entrevista_convocado(dia, horaInicio, nomeCandidato, client_id, client_secret, account_id):

    try:

        token = gerar_token_zoom(client_id, client_secret, account_id)
        linksReuniao = criar_reuniao_zoom(token, dia, horaInicio, nomeCandidato)
        return {"status": "success", "message": f"Entrevista agendada com sucesso!", "idReuniao": linksReuniao['idReuniao'], "linkCandidato": linksReuniao['linkCandidato'], "linkEntrevistador": linksReuniao['linkEntrevistador']}
    
    except Exception:
        raise Exception
    
    
# def gerar_token_teams():
#     # ================== IMPORTANTE ==================
#     # Certificado possui tempo de validade de 1 ano e foi gerado em 21/03/2025
#     # Verificar com a equipe de TI a necessidade de atualização do certificado
#     # =================================================

#     TENANT_ID = "67e592f1-9681-429a-baa9-9508fdfd7780"
#     CLIENT_ID = "770a1384-8ace-46e9-8594-4c0047da651a"
#     CLIENT_SECRET = "ofu8Q~JcG6cr0dEmzhUmz1wRaGZHEaEGZqa4Qce4"

#     token_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
#     token_data = {
#         "grant_type": "client_credentials",
#         "client_id": CLIENT_ID,
#         "client_secret": CLIENT_SECRET,
#         "scope": "https://graph.microsoft.com/.default"
#     }

#     response = requests.post(token_url, data=token_data)
#     access_token = response.json().get("access_token")
#     return access_token

# def criar_reuniao_teams(access_token):
#     meeting_url = f"https://graph.microsoft.com/v1.0/users/convocacaoprocessoseletivo@seduc.go.gov.br/onlineMeetings"
#     # meeting_url = "https://graph.microsoft.com/v1.0/me/onlineMeetings"
#     headers = {
#         "Authorization": f"Bearer {access_token}",
#         "Content-Type": "application/json"
#     }

#     meeting_data = {
#         "subject": "Reunião de Teste com API",
#         "startDateTime": "2025-03-21T14:00:00Z",
#         "endDateTime": "2025-03-21T15:00:00Z",
#         "attendees": [
#              {
#                  "emailAddress": {"address": "samuel.marques@seduc.go.gov.br", "name": "Convidado Teste"},
#                  "type": "required"
#              }
#         ]
#     }

#     response = requests.post(meeting_url, headers=headers, json=meeting_data)

#     if response.status_code == 201:
#         meeting_info = response.json()
#         print("Reunião criada com sucesso!")
#         return meeting_info.get("joinWebUrl")
#     else:
#         print("Erro ao criar a reunião:", response.text)