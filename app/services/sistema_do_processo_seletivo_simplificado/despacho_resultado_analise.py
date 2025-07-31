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
from app.utils.sei_API_utils import requisicao_incluir_despacho
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

def resultado_analise_contratacao(municipio, mdl, processo):
    """
    Faz a inclusão do despacho no SEI via API
    """
    # Busca o número de inscrição no banco
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_regional_convocacao", json={"municipio": municipio})
    data = response.json()
    
    # Verifica se a requisição foi bem sucedida
    if data["status"] == "error":
        return {"status": "error", "message": data['message']}
    
    # Armazena a regional
    regional = data['regional']
    
    # Tira o "CRE-" da regional
    regional = regional.replace("CRE-", "")

    # Busca o arquivo HTML do assunto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\assunto_Resultado_analise_da_modulação_GEMORF.html", "r", encoding="utf-8") as f:
        # Define o assunto
        assunto = f.read()
        
        # Busca o HTML do Corpo do texto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Resultado_analise_da_modulação_GEMORF.html", "r", encoding="utf-8") as f:
        # Define o assunto
        corpo_texto = f.read()
        
    # Troca os placeholders do corpo do texto
    corpoTextoProcessado = corpo_texto.replace("@regional@", regional)
        
    # Faz requisição para API do SEI
    response_incluir = requisicao_incluir_despacho(mdl, "202500006017260", "Regional", assunto, corpoTextoProcessado, "", "Concessão inserida via API")
    
    # Guarda a resposta da API do SEI
    response_incluir_data = response_incluir.json()
        
    # Pegando o status da resposta
    status_incluir = response_incluir_data.get("status", "").lower()

    # Verifico se o status é de sucesso
    if not status_incluir in ["success", "sucesso"]:
        return {"status": "error", "message": "Não foi possível incluir o documento"}, 500
    
    return {"status": "success", "message": "Documento criado com sucesso!"}, 200