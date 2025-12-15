# Imports padrão
import os
import logging
import calendar
import locale
import time
from datetime import datetime, timezone
from dateutil import parser

# Imports de terceiros

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_incluir_declaracao
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

def declaracao_aptos_inaptos(inscricao, mdl, situacao, processo):
    """
    Faz a inclusão do despacho no SEI via API
    """
    edital = '020/2024'
    
     # Caminho dos arquivos
    caminho_aptos = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Desicao_entrevista_aptos_pss.html"
    caminho_inaptos = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Desicao_entrevista_inapto_pss.html"
    
    # Verificando se foi aprovado ou reprovado
    if situacao.lower() == "aprovado na entrevista":
        caminho_corpo = caminho_aptos
    else:
        caminho_corpo = caminho_inaptos
        
    # Busca o arquivo HTML do Corpo do texto da convocação dos aptos/inaptos
    with open(caminho_corpo, "r", encoding="utf-8") as f:
        # Define e lê o corpo do texto
        corpo_texto = f.read()
     
    # Busca os dados da inscrição no banco
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_inscricao", json={"nInscricao": inscricao})
    data = response.json()
     
        # Verifica se a requisição foi bem sucedida
    if data["status"] == "error":
        return {"status": "error", "message": data['message']}
     
    # Troca os placeholders do corpo do texto aptos/inaptos
    corpoTextoProcessado = corpo_texto.replace("&nome&", data['data']['nome'])
    corpoTextoProcessado = corpoTextoProcessado.replace("&inscricao&", inscricao)
    corpoTextoProcessado = corpoTextoProcessado.replace("&edital&", edital)
    
    
    # Faz requisição para API do SEI
    response_incluir = requisicao_incluir_declaracao(mdl, processo, corpoTextoProcessado, "", "", "Concessão inserida via API", data['data']['nome'])
    
    # Guarda a resposta da API do SEI
    response_incluir_data = response_incluir.json()
        
    # Pegando o status da resposta
    status_incluir = response_incluir_data.get("status", "").lower()

    # Verifico se o status é de sucesso
    if not status_incluir in ["success", "sucesso"]:
        return {"status": "error", "message": "Não foi possível incluir o documento"}, 500
    
    return {"status": "success", "message": "Documento criado com sucesso!"}, 200