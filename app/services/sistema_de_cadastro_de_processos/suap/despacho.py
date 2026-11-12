import logging
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from app.config.requests import requests_session
from flask import session
import os

# Constants
MAX_RETRIES = 3
RETRY_DELAY = 2
TEXT_AREA_XPATH = '//*[@id="txaEditor_474"]/p/strong'

def automate_Despacho(cpf_number, process_number, 
                      bloco_assinatura, nome_sgdp, cargo_sgdp, 
                      nome_gevan, cargo_gevan, bloco_interno, 
                      idUnidade, person_name, bloco_despacho):
    """Automates Despacho document creation and verification with retry logic"""
    try:
        cabecalho = f"""
            <p class='Texto_Alinhado_Esquerda'>CPF: <b>{cpf_number}</b></p>
        """

        # Links
        # 002/2001/TCE
        # 16.168/2007
        # 17.260/2011

        link_tce = '<a href="https://tcenet.tce.go.gov.br/Downloads/Arquivos/000102/Resolu%c3%a7%c3%a3o%20002-01_noPW.pdf" target="_blank" style="color: blue; text-decoration: underline;">002/2001/TCE</a>'
        link_2007 = '<a href="https://legisla.casacivil.go.gov.br/pesquisa_legislacao/86708/lei-16168" target="_blank" style="color: blue; text-decoration: underline;">16.168/2007</a>'
        link_2011 = '<a href="https://legisla.casacivil.go.gov.br/api/v2/pesquisa/legislacoes/89254/pdf" target="_blank" style="color: blue; text-decoration: underline;">17.260/2011</a>'

        corpo_texto = f"""
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Com respeito aos §§ 1° e 2º, do artigo 3º, da Resolução Normativa nº {link_tce}, temos a informar que não foi possível oferecermos os dados anteriores a 1993, solicitados nas alíneas de "a" a "d", do inciso II, pois não existem, em nossos arquivos, documentos relativos a concursos há tempos realizados, como também não temos condições de informar o que se solicita nas alíneas "a" e "b" do inciso IV, considerando o lapso de tempo decorrido.</p>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Informamos que a admissão da servidora deu-se sob a forma de nomeação, cuja natureza do cargo é estatutário, portanto, todos os documentos referentes à sua admissão, extraídos dos registros funcionais, estão anexados.</p>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Encaminhe-se o presente processo ao Egrégio Tribunal de Contas do Estado, para o competente registro, conforme disposto no art. 110 da Lei nº {link_2007}, com alterações provocadas pelo art. 105, da Lei nº {link_2011}.</p>
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p>
            <br>
        """    

        format_assinaturas = f"""
            <br>
            <br>
            <p class='Texto_Centralizado'><b>{nome_sgdp}</b></p>
            <p class='Texto_Centralizado'>{cargo_sgdp}</p>
            <br>
            <p class='Texto_Centralizado'><b>{nome_gevan}</b></p>
            <p class='Texto_Centralizado'>{cargo_gevan}</p>
            <br>
        """

        payload={
        "IdUnidade": idUnidade,
        "Documento": {
            "Tipo": "G",
            "IdProcedimento": process_number,
            "IdSerie": "291",
            "Descricao": "Documento inserido via API",
            "NivelAcesso": 0,
            "Remetente": {"Nome": "PSGDP"},
            "Interessados":  [
                    {"Nome": person_name}
                ],
            "ConteudoSecoes": [
                {
                    "Nome": "Endereçamento-assunto", "Conteudo": cabecalho
                },
                {
                    "Nome": "Corpo do Texto", "Conteudo": corpo_texto
                },
                {
                    "Nome": "Data do Documento", "Conteudo": format_assinaturas
                },
                {
                    "Nome": "Nome e cargo/função do servidor", "Conteudo": ""
                }
            ]
        }
        }

        response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

        # Erro do SEI devolve False, para o despacho não ser contado como gerado
        if response.status_code != 200:
            logging.error(f"Erro ao criar o Despacho no SEI ({response.status_code}): {response.text}")
            return False

        data_resp = response.json()
        
        if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
            evento = data_resp.get("DocumentoFormatado")
            if not evento and "data" in data_resp and isinstance(data_resp["data"], dict):
                evento = data_resp["data"].get("DocumentoFormatado")
                link_acesso = data_resp["data"].get("LinkAcesso")

            servidor_id = session["servidor"]["id"]

            # Enviar p/ bloco de assinatura Apostila & Despacho
            payload_bloco_assinatura = {
                "IdUnidade": idUnidade,
                "IdBloco": bloco_assinatura,
                "ProtocoloDocumento": evento
            }

            response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura)

            # Enviar p/ bloco de assinatura Despacho
            payload_bloco_assinatura = {
                "IdUnidade": idUnidade,
                "IdBloco": bloco_despacho,
                "ProtocoloDocumento": evento
            }

            response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura)

            # # Enviar p/ bloco interno
            # payload_bloco_interno = {
            #     "IdUnidade": idUnidade,
            #     "IdBloco": bloco_interno,
            #     "ProtocoloProcedimento": process_number
            # }

            # response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_processo_bloco", json=payload_bloco_interno)

            # Salvar no banco de dados
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": process_number, 
                    "evento": evento,
                    "idUnidade": idUnidade,
                    "documento_gerado": "Despacho",
                    "conteudo_documento": corpo_texto,
                    "status": "apostilamento",
                    "link_acesso": link_acesso,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": bloco_assinatura
                }
            )
        
            return True

        else:
            logging.error(f"Erro ao criar o Despacho no SEI: {data_resp.get('message')}")
            return False
        
    except Exception as e:
        logging.error(f"Failed to edit Apostila: {str(e)}")
        return False
