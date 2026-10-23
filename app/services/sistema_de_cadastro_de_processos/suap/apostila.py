import logging
import time
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from datetime import datetime
from app.config.requests import requests_session
from flask import session
import re

def limpar_texto_especial(texto: str) -> str:
    """
    Limpa texto extraído do SEI substituindo caracteres especiais:
    - Aspas curvas (“, ”) por aspas duplas padrão (")
    - Travessões (–, —) por hífens comuns (-)
    - Espaço não-quebrável ( ) por espaço comum
    """
    replacements = {
        '\u201c': '"',
        '\u201d': '"',
        '\u2013': '-',
        '\u2014': '-',
        '\xa0': ' '
    }

    for char, replacement in replacements.items():
        texto = texto.replace(char, replacement)

    # 2. Converter **texto** para <b>texto</b> usando Regex
    # O padrão r'\*\*(.*?)\*\*' encontra tudo que estiver entre dois pares de asteriscos
    # O \1 refere-se ao conteúdo capturado dentro dos parênteses (o texto original)
    texto_formatado = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', texto)
    return texto_formatado

def processar_links_evento(text, id_procedimento):
    """
    Substitui o padrão {n°evento(12345)} por um link HTML clicável para o SEI.
    Exige o id_procedimento (ID do processo pai).
    """
    if not text:
        return text

    # Regex para encontrar o padrão {n°evento(NÚMEROS)}
    pattern = r"\{n°evento\((\d+)\)\}"

    def replace_link(match):
        # 1. Extrai o número do evento (ex: 86582686)
        numero_evento = match.group(1)

        # 2. Busca o ID interno (id_documento) via API
        # Sem o id do processo não há link: o marcador vira só o número, em vez de ficar escrito na apostila
        id_documento = buscar_id_documento(numero_evento) if id_procedimento else None

        if id_documento:
            # 3. Retorna o link formatado com os dois IDs (Processo e Documento)
            return (
                f'<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar'
                f'&id_procedimento={id_procedimento}&id_documento={id_documento}" '
                f'target="_blank" style="color: blue; text-decoration: underline;">{numero_evento}</a>'
            )
        
        # Caso a API falhe em encontrar o ID, retorna apenas o número para não quebrar o texto
        return numero_evento

    # Executa a substituição em toda a string
    return re.sub(pattern, replace_link, text)

def processar_links_fixos(text, process_number, id_procedimento=None):
    if not text: return ""
    # Sem o id do processo, o número fica sem link
    if process_number in text and id_procedimento:
        link_html = f'<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento={id_procedimento}" target="_blank" style="color: blue; text-decoration: underline;">{process_number}</a>'
        text = text.replace(process_number, link_html)
    return text

def buscar_id_procedimento(process_number):
    payload = {
        "IdUnidade": "06631",
        "ProtocoloProcedimento": process_number,
        "SinRetornarAssuntos": "N",
        "SinRetornarInteressados": "N",
        "SinRetornarObservacoes": "N",
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAndamentoConclusao": "N",
        "SinRetornarUltimoAndamento": "N",
        "SinRetornarUnidadesProcedimentoAberto": "N",
        "SinRetornarProcedimentosRelacionados": "N",
        "SinRetornarProcedimentosAnexados": "N"
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento", json=payload)

    # Erro do SEI devolve None: um dict aqui viraria um link quebrado dentro da apostila
    if response.status_code != 200:
        logging.error(f"Erro ao consultar o processo {process_number} no SEI ({response.status_code}): {response.text}")
        return None

    data_resp = response.json()

    if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
        id_procedimento = data_resp["data"].get("IdProcedimento")

        return id_procedimento
    else:
        logging.error(f"Erro ao consultar o processo {process_number} no SEI: {data_resp.get('message')}")
        return None

def buscar_id_documento(numero_evento):
    payload = {
        "IdUnidade": "06631",
        "ProtocoloDocumento": numero_evento,
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAssinaturas": "N",
        "SinRetornarPublicacao": "N",
        "SinRetornarCampos": "N",
        "SinRetornarBlocos": "N"
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento", json=payload)

    # Erro do SEI devolve None: um dict aqui viraria um link quebrado dentro da apostila
    if response.status_code != 200:
        logging.error(f"Erro ao consultar o documento {numero_evento} no SEI ({response.status_code}): {response.text}")
        return None

    data_resp = response.json()

    if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
        id_documento = data_resp["data"].get("IdDocumento")

        return id_documento
    else:
        logging.error(f"Erro ao consultar o documento {numero_evento} no SEI: {data_resp.get('message')}")
        return None

# Função Principal
def automate_Apostila(titulo_portaria, evento_portaria, process_number, 
                       person_name, cpf_number, texto_despacho, titulo_despacho, 
                       evento_despacho, vinculo_number, diario_date, evento_planilha, idUnidade, 
                       bloco_assinatura, nome_sgdp, cargo_sgdp, bloco_interno):
    """Automates Apostila document creation and verification with retry logic"""
    try:
        # Construct Text #
        id_procedimento = buscar_id_procedimento(process_number)

        if evento_planilha and str(evento_planilha) in texto_despacho:
            # Substitui o número puro pelo placeholder {n°evento(numero)}
            placeholder = f"{{n°evento({evento_planilha})}}"
            texto_despacho = texto_despacho.replace(str(evento_planilha), placeholder)

        replacement_text = (
            f"O Superintendente de Gestão e Desenvolvimento de Pessoas, da Secretaria de Estado da Educação, "
            f"no uso das atribuições que lhe confere o Decreto de 23/04/2020, publicado no Diário Oficial de 24/04/2020, "
            f"declara que, por Portaria nº {titulo_portaria}, evento SEI {{n°evento({evento_portaria})}}, "
            f"publicada no Diário Oficial de {diario_date}, conforme Processo nº {process_number}, "
            f"foi concedida a **{person_name}, CPF nº {cpf_number}**, aposentadoria em seu único vínculo "
            f"({vinculo_number}){texto_despacho}, e conforme informações constantes do Despacho nº {titulo_despacho} "
            f"(Código SEI nº {{n°evento({evento_despacho})}})."
        )

        # 3. Processa os links de Eventos (Portaria e Despacho)
        text_with_events = processar_links_evento(replacement_text, id_procedimento)
        
        # 4. Processa o link do Processo Fixo
        text_with_links = processar_links_fixos(text_with_events, process_number, id_procedimento)
        
        # 5. Limpa caracteres especiais e converte ** para <b>
        texto_formatado = limpar_texto_especial(text_with_links)

        corpo_texto = f"""
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>{texto_formatado}</p>
            <br>
        """

        data_doc = f"""
            <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Superintendente de Gestão e Desenvolvimento de Pessoas da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p>
        """

        format_assinaturas = f"""
            <br>
            <br>
            <p class='Texto_Centralizado'><b>{nome_sgdp}</b></p>
            <p class='Texto_Centralizado'>{cargo_sgdp}</p>
            <br>
            """

        payload={
            "IdUnidade": idUnidade,
            "Documento": {
                "Tipo": "G",
                "IdProcedimento": process_number,
                "IdSerie": "30",
                "Descricao": "Documento inserido via API",
                "NivelAcesso": 0,
                "Remetente": {"Nome": "PSGDP"},
                "ConteudoSecoes": [
                    {
                        "Nome": "Corpo do Texto", "Conteudo": corpo_texto
                    },
                    {
                        "Nome": "Data do documento", "Conteudo": data_doc
                    },
                    {
                        "Nome": "Rodapé", "Conteudo": format_assinaturas
                    }
                ]
            }
        }

        response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

        # Erro do SEI devolve False, para a apostila não ser contada como gerada
        if response.status_code != 200:
            logging.error(f"Erro ao criar a Apostila no SEI ({response.status_code}): {response.text}")
            return False

        data_resp = response.json()
        
        if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
            evento = data_resp.get("DocumentoFormatado")
            if not evento and "data" in data_resp and isinstance(data_resp["data"], dict):
                evento = data_resp["data"].get("DocumentoFormatado")
                link_acesso = data_resp["data"].get("LinkAcesso")

            servidor_id = session["servidor"]["id"]

            # assinatura
            payload_bloco_sgdp = {
                "IdUnidade": idUnidade,
                "IdBloco": bloco_assinatura,
                "ProtocoloDocumento": evento
            }

            response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_sgdp)

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": process_number, 
                    "evento": evento,
                    "idUnidade": idUnidade,
                    "documento_gerado": "Apostila",
                    "conteudo_documento": texto_formatado,
                    "status": "apostilamento",
                    "link_acesso": link_acesso,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": bloco_assinatura
                }
            )
            return True

        else:
            logging.error(f"Erro ao criar a Apostila no SEI: {data_resp.get('message')}")
            return False

    except Exception as e:
        logging.error(f"Failed to edit Apostila: {str(e)}")
        return False