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
from app.utils.sei_API_utils import requisicao_consultar_documento, requisicao_consultar_processo, requisicao_reabrir_processo, requisicao_incluir_despacho, requisicao_incluir_documento_bloco, enviar_processo_analise
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

def inserir_despacho_convocacao(nome, inscricao, posicao, disciplina, municipio, diaReuniao, horaInicio, processo, mdl):
    """
    Faz a inclusão do despacho no SEI via API
    """
    # Busca a regional no banco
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
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\assunto_Despacho_Convocacao-PSS.html", "r", encoding="utf-8") as f:
        # Define o assunto
        assunto = f.read()
    
    # Busca o HTML do Corpo do texto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Despacho_Convocacao-PSS.html", "r", encoding="utf-8") as f:
        # Define o assunto
        corpo_texto = f.read()
    
    # Converte a string para objetor datetime
    dataobjeto = datetime.strptime (diaReuniao, r"%Y-%m-%d")
    
    # Formatação data
    data_formatada = dataobjeto.strftime(r"%d/%m/%Y")
     
    # Troca os placeholders do corpo do texto
    corpoTextoProcessado = corpo_texto.replace("@nome@", nome)
    corpoTextoProcessado = corpoTextoProcessado.replace("@inscricao@", inscricao)
    corpoTextoProcessado = corpoTextoProcessado.replace ("@classificado@", posicao)
    corpoTextoProcessado = corpoTextoProcessado.replace ("@disciplina@", disciplina)
    corpoTextoProcessado = corpoTextoProcessado.replace ("@municipio@", municipio) 
    corpoTextoProcessado = corpoTextoProcessado.replace ("@regional@", regional)
    corpoTextoProcessado = corpoTextoProcessado.replace ("@data_entrevista@", data_formatada)
    corpoTextoProcessado = corpoTextoProcessado.replace ("@hora_entrevista@", horaInicio)
    
    # Faz requisição para API do SEI
    response_incluir = requisicao_incluir_despacho(mdl, "202500006017260", nome, assunto, corpoTextoProcessado, "", "Concessão inserida via API")
    
    # Guarda a resposta da API do SEI
    response_incluir_data = response_incluir.json()
        
    # Pegando o status da resposta
    status_incluir = response_incluir_data.get("status", "").lower()

    # Verifico se o status é de sucesso
    if not status_incluir in ["success", "sucesso"]:
        return {"status": "error", "message": "Não foi possível incluir o documento"}, 500
    
    return {"status": "success", "message": "Documento criado com sucesso!"}, 200