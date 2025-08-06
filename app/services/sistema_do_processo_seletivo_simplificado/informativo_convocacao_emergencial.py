# Imports padrão
import os
import logging
import calendar
import locale
import time
from datetime import datetime, timezone
from dateutil import parser
import unicodedata


# Imports de terceiros

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_consultar_documento, requisicao_consultar_processo, requisicao_reabrir_processo, requisicao_incluir_despacho, requisicao_incluir_documento_bloco, enviar_processo_analise, requisicao_incluir_infromacao

def gerar_informativo_convocacao_emergencial(disciplina: str, municipio: str, processo: str) -> dict:
    """
    Gera um informativo de convocação emergencial para uma inscrição específica.

    Args:
        inscricao (Inscricao): A inscrição para a qual o informativo será gerado.

    Returns:
        dict: Um dicionário contendo as informações do informativo.
    """
    # Busca a regional no banco
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_regional_convocacao", json={"municipio": municipio})
    data = response.json()

    if data["status"] == "error":
        raise Exception("Não foi possivel buscar a regional.")

    # Busca a regional
    regional = data['regional']
    regional_com_acentos = regional

    regional = unicodedata.normalize('NFD', data['regional']).encode('ascii', 'ignore').decode('utf-8')
    regional_link = regional.replace(" ", "-")
    link = f"https://goias.gov.br/educacao/{regional_link}"

    # Trata a regional para o caso de ser a CRE-GOIAS
    if link == f"https://goias.gov.br/educacao/CRE-GOIAS":
        link = f"https://goias.gov.br/educacao/cre-cidade-de-goias"
        
    # Trata a regional para o caso de ser a CRE-SAO-L-M-BELOS
    if link == f"https://goias.gov.br/educacao/CRE-SAO-L.-M.-BELOS":
        link = f"https://goias.gov.br/educacao/cre-sao-luis-de-montes-belos"
    
    # Trata a regional para o caso de ser a CRE-SAO-M-ARAGUAIA
    if link == f"https://goias.gov.br/educacao/CRE-SAO-M.-ARAGUAIA":
        link = f"https://goias.gov.br/educacao/cre-sao-miguel-do-araguaia"

    # Trata a regional para o caso de ser a CRE-AGUAS-LINDAS
    if link == f"https://goias.gov.br/educacao/CRE-AGUAS-LINDAS":
        link = f"https://goias.gov.br/educacao/cre-aguas-lindas-de-goias"
    
    # Trata a regional para o caso de ser a CRE-APARECIDA
    if link == f"https://goias.gov.br/educacao/CRE-APARECIDA":
        link = f"https://goias.gov.br/educacao/cre-aparecida-de-goiania"

    # Trata a regional para o caso de ser a CRE-PLANALTINA
    if link == f"https://goias.gov.br/educacao/CRE-PLANALTINA":
        link = f"https://goias.gov.br/educacao/cre-planaltina-de-goias"
    
    # Trata a regional para o caso de ser a CRE-SANTA-HELENA
    if link == f"https://goias.gov.br/educacao/CRE-SANTA-HELENA":
        link = f"https://goias.gov.br/educacao/cre-santa-helena-de-goias"
    
    # Trata a regional para o caso de ser a CRE-PALMEIRAS
    if link == f"https://goias.gov.br/educacao/CRE-PALMEIRAS":
        link = f"https://goias.gov.br/educacao/cre-palmeiras-de-goias"

    # Caminho para o texto do documento
    caminho_corpo = r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\informativo_convocacao_emergencial.html"

    # Busca o arquivo HTML do Corpo do texto da convocação dos aptos/inaptos
    with open(caminho_corpo, "r", encoding="utf-8") as f:
        # Define e lê o corpo do texto
        corpo_texto = f.read()
    
    # Troca os placeholders do corpo do texto aptos/inaptos
    corpoTextoProcessado = corpo_texto.replace("@funcao@", disciplina)
    corpoTextoProcessado = corpoTextoProcessado.replace("@cidade@", municipio)
    corpoTextoProcessado = corpoTextoProcessado.replace("@regional@", regional_com_acentos.replace("CRE-", ""))
    corpoTextoProcessado = corpoTextoProcessado.replace("@link@", link)

    unidadesTentar = ["10994", "15916"]
    
    for unidade in unidadesTentar:
        try:
            # Verifica se o processo está aberto
            response_consultar = requisicao_consultar_processo(unidade, processo, SinRetornarUnidadesProcedimentoAberto='S')

            # Busca a resposta da consulta       
            response_consultar_data = response_consultar.json()

            if response_consultar_data['status'] != 'error':
                # Faz requisição para API do SEI
                response_incluir = requisicao_incluir_infromacao(unidade, processo, corpoTextoProcessado, "", "", "Concessão inserida via API", "")
        
                # Guarda a resposta da API do SEI
                response_incluir_data = response_incluir.json()
                    
                # Pegando o status da resposta
                status_incluir = response_incluir_data.get("status", "").lower()

                # Verifico se o status é de sucesso
                if status_incluir in ["success", "sucesso"]:
                    return {"status": "success", "message": "Documento incluído com sucesso"}, 200                
                
        except Exception as e:
            pass

    return {"status": "error", "message": "Não foi possível incluir o documento"}, 500
        
    