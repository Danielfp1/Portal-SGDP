import os
import logging

from app.config.requests import requests_session
import re
from flask import session

def processar_links_evento(text, id_procedimento):
    """
    Substitui o padrão (89338003) por um link HTML clicável para o SEI.
    Lida com possíveis tags HTML dentro dos parênteses.
    """
    if not text or not id_procedimento:
        return text

    # Regex aprimorada: ignora tags HTML e espaços dentro dos parênteses
    # Procura por: ( [tags opcionais] NÚMEROS [tags opcionais] )
    pattern = r"\(\s*(?:<[^>]+>)*(\d+)(?:<[^>]+>)*\s*\)"

    def replace_link(match):
        numero_evento = match.group(1)
        
        # Busca o ID interno via API
        id_documento, numero_documento = buscar_documento(numero_evento)

        if id_documento:
            # Retorna o link mantendo os parênteses no visual
            return (
                f'(<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar'
                f'&id_procedimento={id_procedimento}&id_documento={id_documento}" '
                f'target="_blank" style="color: blue; text-decoration: underline;">{numero_evento}</a>)'
            )
        
        return f"({numero_evento})"

    return re.sub(pattern, replace_link, text)

def buscar_id_procedimento(process_number):
    payload = {
        "IdUnidade": "15916",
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

    if response.status_code != 200:
        return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

    data_resp = response.json()
    
    if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
        id_procedimento = data_resp["data"].get("IdProcedimento")
    
        return id_procedimento
    else:
        return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao consultar documento")}

def buscar_documento(numero_evento):
    payload = {
        "IdUnidade": "15916",
        "ProtocoloDocumento": numero_evento,
        "SinRetornarAndamentoGeracao": "N",
        "SinRetornarAssinaturas": "N",
        "SinRetornarPublicacao": "N",
        "SinRetornarCampos": "N",
        "SinRetornarBlocos": "N"
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento", json=payload)

    if response.status_code != 200:
        return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

    data_resp = response.json()
    
    if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
        numero_documento = data_resp["data"].get("Numero")
        id_documento = data_resp["data"].get("IdDocumento")
    
        return id_documento, numero_documento
    else:
        return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao consultar documento")}

def inserir_documento_service_sgdp(dados):
    """
    Envia o HTML processado pelo frontend para a API do SEI.
    """
    try:

        tipo_documento = dados.get("tipo_documento")

        numero_processo = dados.get("numero_processo")
        corpo_html = dados.get("html_conteudo")
        nome_servidor = dados.get("nome_servidor")
        evento_oficio = dados.get("evento_oficio")
        evento_decisao = dados.get("evento_decisao")
        evento_ficha = dados.get("evento_ficha")

        id_marcador = dados.get("id_marcador")
        num_bloco_assinatura = dados.get("num_bloco_assinatura")

        id_unidade_sei = "15916" # ID da Unidade SGDP no SEI
        id_serie_despacho = "291" # ID da Série Despacho

        id_procedimento = buscar_id_procedimento(numero_processo)

        id_oficio, numero_oficio = buscar_documento(evento_oficio)

        evento_oficio_formatado = f"({evento_oficio})"

        evento_link_oficio = processar_links_evento(evento_oficio_formatado, id_procedimento)

        if tipo_documento == "despacho_sgdp_1":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            # assunto_doc = f"""
            #     <p class='Texto_Alinhado_Esquerda'>Assunto: Atendimento ao Ofício n° {numero_oficio} {evento_link_oficio}.</p>
            #     <br>
            #     <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E !  P R A Z O - 2 ( D O I S ) D I A S  Ú T E I S</b></span></p>
            # """

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: Atendimento ao Ofício n° {numero_oficio} {evento_link_oficio}.</p>
            """

            data_documento = """
                <br>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Goiânia, data da assinatura eletrônica.</p>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_2":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: <b>Informações funcionais</b></p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E !  P R A Z O - 2 ( D O I S ) D I A S  Ú T E I S</b></span></p>
            """

            data_documento = """
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Superintendência de Gestão e Desenvolvimento de Pessoas, da Secretaria de Estado a Educação, em Goiânia, <b>data da assinatura eletrônica.</b></p>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_3":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: <b>Informações funcionais</b></p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E !  P R A Z O - 2 ( D O I S ) D I A S  Ú T E I S</b></span></p>
            """

            data_documento = """
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Superintendência de Gestão e Desenvolvimento de Pessoas, da Secretaria de Estado a Educação, em Goiânia, <b>data da assinatura eletrônica.</b></p>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_4":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'><b>Assunto: Solicitação Atendida</b></p>
            """

            data_documento = """
                <br>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Goiânia, data da assinatura eletrônica.</p>
                <br>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_5":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: <b>Informações funcionais</b></p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E !  P R A Z O - 2 ( D O I S ) D I A S  Ú T E I S</b></span></p>
            """

            data_documento = """
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Superintendência de Gestão e Desenvolvimento de Pessoas, da Secretaria de Estado a Educação, em Goiânia, <b>data da assinatura eletrônica.</b></p>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_6":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: <b>Informações funcionais</b></p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E !  P R A Z O - 1 ( U M ) D I A  Ú T E I S</b></span></p>
            """

            data_documento = """
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Superintendência de Gestão e Desenvolvimento de Pessoas, da Secretaria de Estado a Educação, em Goiânia, <b>data da assinatura eletrônica.</b></p>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        elif tipo_documento == "despacho_sgdp_7":
            # Configurações Padrão para SGDP
            if not numero_processo or not corpo_html:
                return {"status": "error", "message": "Dados insuficientes para gerar o documento."}

            # 1. Substitui a tag {numero_oficio} no corpo do texto
            if numero_oficio:
                corpo_html = corpo_html.replace("{numero_oficio}", str(numero_oficio))
            
            # 2. Processa os links de eventos (89338003)
            text_with_events = processar_links_evento(corpo_html, id_procedimento)

            assunto_doc = f"""
                <p class='Texto_Alinhado_Esquerda'><b>Assunto: Solicitação Atendida</b></p>
            """

            data_documento = """
                <br>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Goiânia, data da assinatura eletrônica.</p>
                <br>
                <br>
            """

            format_assinaturas = f"""
                <p class='Tabela_Texto_Centralizado'>HUDSON AMARAU DE OLIVEIRA</p>
                <p class='Tabela_Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
            """

        # Monta o Payload para a API do SEI
        payload = {
            "IdUnidade": id_unidade_sei,
            "Documento": {
                "IdProcedimento": str(numero_processo),
                "Tipo": "G", # Gerado
                "IdSerie": id_serie_despacho,
                "NivelAcesso": "0", # Público
                "Interessados": [{"Nome": nome_servidor}],
                "ConteudoSecoes": [
                    {"Nome": "Endereçamento-assunto", "Conteudo": assunto_doc},
                    {"Nome": "Corpo do Texto", "Conteudo": text_with_events},
                    {"Nome": "Data do Documento", "Conteudo": data_documento},
                    {"Nome": "Nome e cargo/função do servidor", "Conteudo": format_assinaturas}
                ]
            }
        }

        # Chama a API de inclusão
        url_api = "https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento"
        response = requests_session.post(url_api, json=payload, timeout=30)

        if response.status_code == 200:            
            data_resp = response.json()
            if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
                #doc_numero = data_resp.get("DocumentoFormatado") or data_resp.get("data", {}).get("DocumentoFormatado")

                evento = data_resp["data"].get("DocumentoFormatado")
                link_acesso = data_resp["data"].get("LinkAcesso")

            # Inserir Marcador
            if id_marcador == "117867":

                payload_marcador = {
                        "IdUnidade": "15916",
                        "Definicoes": [
                            {
                            "ProtocoloProcedimento": str(numero_processo),
                            "IdMarcador": id_marcador,
                            "Texto": "Aguardando assinatura Hudson"
                            }
                        ]
                    }

                url_api = "https://sgdp.educacao.go.gov.br/api/sei_api/definir_marcador"
                response = requests_session.post(url_api, json=payload_marcador, timeout=30)

            # Inserir no Bloco de Assinatura
            if num_bloco_assinatura:

                payload_bloco = {
                    "IdUnidade": "15916",
                    "IdBloco": str(num_bloco_assinatura),
                    "ProtocoloDocumento": evento
                }

                url_api = "https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco"
                response = requests_session.post(url_api, json=payload_bloco, timeout=30)

            servidor_id = session["servidor"]["id"]

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": numero_processo, 
                    "evento": evento,
                    "idUnidade": id_unidade_sei,
                    "documento_gerado": tipo_documento,
                    "conteudo_documento": text_with_events,
                    "status": "PGE SGDP",
                    "link_acesso": link_acesso,
                    "bloco_interno": "",
                    "bloco_assinatura": ""
                }
            )

            return {"status": "success", "message": f"Documento {evento} gerado com sucesso!"}
        
        return {"status": "error", "message": f"Erro na API SEI: {response.text}"}
    
    except Exception as e:
        logging.error(f"Erro ao inserir documento SGDP: {str(e)}")
        return {"status": "error", "message": str(e)}