

"""
- Nova Declaração de (Não) Acumulação de Cargos, ATUALIZADA, atendendo as orientações contidas no Ofício Circular Nº 39/2025/GOIASPREV, devidamente preenchida, de acordo com seus dados funcionais, assinada e datada;
- Nova Declaração de (Não) Acumulação de Benefícios, ATUALIZADA, atendendo as orientações contidas no Ofício Circular Nº 39/2025/GOIASPREV, devidamente preenchida, assinada e datada;
- Nova Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988, ATUALIZADA, atendendo as orientações contidas no Ofício Circular Nº 39/2025/GOIASPREV, devidamente preenchida, assinada e datada;
   - Cópia do Comprovante de Endereço atualizado;
   - Cópia de certidão Nascimento, casamento ou de óbito
   - Novo Cadastro Nacional de Informações Sociais – CNIS, ATUALIZADO, emitido pelo INSS.
                           Esclarecemos que, se no CNIS aparecerem vínculos com outros Órgãos Públicos, que não sejam com a Secretaria Estadual de Educação, deverá juntar documentos que esclareçam a natureza do vínculo, bem como documentação comprobatória da extinção ou manutenção do vínculo.           
- Cópias das frequências coletivas legíveis e sem cortes de todos os meses dos anos de xxxxxxxxxxxx, tendo em vista que não há histórico de Modulação dos referidos períodos no Sistema de Módulos Escolares, desta Pasta;
- Declarações de Carga Horárias emitidas pelos entes Estadual e Municipal (Atualizadas);
- Contracheque do cargo municipal (Atualizado);
-Cópia da frequência de xxxxxx, entre nomeação e posse.
- Cópia da Portaria que concedeu a aposentaria  
-Declaração, a ser expedida pelo Município de xxxx, que esclareça a natureza do vínculo mantido pela interessada com aquele órgão, no interregno de xxxxxxx, noticiado pelo Cadastro Nacional de Informações Sociais – CNIS;
- Declarações de Carga Horária, ATUALIZADAS, a serem emitidas tanto pela Escola Estadual, quanto pela Escola Municipal, onde encontra-se modulada, contendo: Carga horária semanal, turno, dias da semana e horários de entrada e saída em cada dia trabalhado, a fim de se averiguar a compatibilidade de horários entre Estado e Município;
- frequências coletivas dos meses de xxxx a xxxxx, para fins de informações do histórico da carga horária laborada pela servidora



- Tendo em vista que consta em seus assentamos funcionais que está usufruindo licença-prêmio pelo período de xxxxxxx, concedida por meio do processo nº xxxx, e que, de acordo com as orientações traçadas no Despacho nº xxxxxx, do Gabinete da Procuradora-Geral do Estado, especialmente o item 6, cujo excerto abaixo se transcreve:
“Recomendável ainda que, em casos tais, a Administração Pública intime o interessado para que se manifeste expressamente pelo sobrestamento dos autos de aposentadoria voluntária até o fim do período de gozo de licença-prêmio, advertindo-o de que sem essa medida, não lhe tocará direito à conversão em pecúnia do lapso de licenciamento eventualmente não usufruído com a concessão da aposentadoria. ”
Ante a orientação imprimida, somos pelo encaminhamento dos autos à Coordenação Regional de Educação de xxxxx, a fim de notificar a servidora sobre a necessidade de manifestar-se abaixo, quanto à opção desejada, ressaltando ainda que a ciência deverá ser materializada com a assinatura da requerente ou de seu procurador(a), devidamente datada:
(     ) Estou ciente das informações retromencionadas, quanto ao gozo da licença-prêmio e faço opção para aposentar-me, mesmo não usufruindo integralmente do benefício que me foi concedido, e tendo conhecimento de que não terei direito à conversão em pecúnia do lapso de licenciamento eventualmente não usufruído com a concessão da aposentadoria.
(      ) Estou ciente das informações retromencionadas e faço opção pelo sobrestamento do Processo de Aposentadoria, até que eu usufrua do meu direito do gozo da licença-prêmio a qual me foi concedida.
"""

from flask import session
from datetime import date, datetime
from app.config.requests import requests_session
import traceback
import re
import os
from app.services.sistema_de_cadastro_de_processos.historico_funcional import (
    enviar_media_carga_horaria_sei_service,
    enviar_planilha_de_calculo_sei_service,
    enviar_termo_de_ciencia_sei_service,
    calcular_carga_horaria_service,
    classe_mapping
)

def inserir_documento_service(id_unidade, numero_processo, nome_servidor, detalhes_declaracao, texto_intro=None, texto_status=None, nome_analista=None, tipo_documento='diligencia', tipo_certidao=None, tipo_aposentadoria=None, lp_processo=None, evento_certidao_aposentadoria=None, evento_certidao_lp=None, evento_despacho_lp=None, artigo_goiasprev=None, subtipo_hf=None, dados_tabela_hf=None, vinculo_id_interessado=None):
    """
    Gera o documento (Diligência ou Corset) no SEI.
    """
    try:
        # ==============================================================================
        # 1. PREPARAÇÃO DE TEXTOS COMUNS E LINKS
        # ==============================================================================
        id_bloco = None
        def clean_html(text):
            if not text: return ""
            t = text.replace('\n', '<br>')
            t = t.replace('<b>', '<strong>').replace('</b>', '</strong>')
            return t

        def processar_links_evento(text):
            if not text: return ""
            pattern = r"\{n°evento\((\d+)\)\}"
            def replace_link(match):
                numero_evento = match.group(1)
                link = f'<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=41791109&id_documento=42857388" target="_blank" style="color: blue; text-decoration: underline;">{numero_evento}</a>'
                return link
            return re.sub(pattern, replace_link, text)
        
        def processar_links_fixos(text):
            if not text: return ""
            processo_alvo = "202100016031193"
            link_fixo = "http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=76529760"
            if processo_alvo in text:
                link_html = f'<a href="{link_fixo}" target="_blank" style="color: blue; text-decoration: underline;">{processo_alvo}</a>'
                text = text.replace(processo_alvo, link_html)
            return text

        # --- FORMATO CORRIGIDO ---
        def formatar_despacho_evento(evento, unidade_busca):
            if not evento:
                return "" 
            
            e_texto = evento
            d_texto = "___" # Valor padrão se não achar despacho
            
            link_evento = None
            numero_despacho_api = None

            try:
                payload = {
                    "IdUnidade": str(unidade_busca),
                    "ProtocoloDocumento": str(evento),
                    "SinRetornarAndamentoGeracao": "",
                    "SinRetornarAssinaturas": "",
                    "SinRetornarPublicacao": "",
                    "SinRetornarCampos": "",
                    "SinRetornarBlocos": ""
                }
                resp = requests_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento", json=payload)
                if resp.ok:
                    data = resp.json()
                    if data.get("status") == "success" or "LinkAcesso" in data:
                        link_evento = data.get("LinkAcesso")
                        numero_despacho_api = data.get("Numero")
                        
                        if not link_evento and "data" in data and isinstance(data["data"], dict):
                            link_evento = data["data"].get("LinkAcesso")
                            numero_despacho_api = data["data"].get("Numero")
            except Exception as e:
                print(f"Erro ao buscar link evento {evento}: {e}")

            # Se achou número do despacho na API, usa ele
            if numero_despacho_api:
                d_texto = numero_despacho_api

            # Formata o evento com link se encontrado
            if link_evento:
                e_texto = f'<a href="{link_evento}" target="_blank" style="color: blue; text-decoration: underline;">{e_texto}</a>'
            
            # FORMATO SOLICITADO: "Despacho nº (160) 83906181"
            return f"Despacho nº {d_texto} ({e_texto})"

        # --------------------------------------------------------------------------
        # 1.1 PROCESSAMENTO FINAL DO TEXTO
        # --------------------------------------------------------------------------
        texto_intro_processado = clean_html(texto_intro)
        texto_intro_processado = processar_links_evento(texto_intro_processado)
        texto_intro_processado = processar_links_fixos(texto_intro_processado)

        # ==============================================================================
        # 2.1 LÓGICA ESPECÍFICA: Certidão p/ CORSET ou SUAP
        # ==============================================================================
        if tipo_documento == 'certidao_corset':
            if tipo_certidao == 'aposentadoria':
                id_unidade_sei = "16095" 
                id_bloco = "288443" 
                
                link_evento_certidao = None
                if evento_certidao_aposentadoria:
                    id_unidade_evento = "06631"
                    try:
                        payload_evento_certidao = {
                            "IdUnidade": id_unidade_evento,
                            "ProtocoloDocumento": str(evento_certidao_aposentadoria),
                            "SinRetornarAndamentoGeracao": "", "SinRetornarAssinaturas": "", "SinRetornarPublicacao": "", "SinRetornarCampos": "", "SinRetornarBlocos": ""
                        }
                        response_evento_certidao = requests_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/consultar_documento", json=payload_evento_certidao)
                        if response_evento_certidao.ok:
                            data_resp = response_evento_certidao.json()
                            if data_resp.get("status") == "success" or "LinkAcesso" in data_resp:
                                link_evento_certidao = data_resp.get("LinkAcesso") or (data_resp.get("data") or {}).get("LinkAcesso")
                    except Exception as e:
                        print(f"Erro ao buscar link do processo LP: {e}")

                numero_formatado = evento_certidao_aposentadoria if evento_certidao_aposentadoria else "NÃO INFORMADO"
                if evento_certidao_aposentadoria and link_evento_certidao:
                    numero_formatado = f'<a href="{link_evento_certidao}" target="_blank" style="color: blue; text-decoration: underline;">{evento_certidao_aposentadoria}</a>'
                             
                if texto_intro:
                    # Fallback: substitui o número cru se ele estiver no texto
                    texto_intro_processado = texto_intro_processado.replace(f"{evento_certidao_aposentadoria}", numero_formatado)

            else: # Certidão LP
                id_unidade_sei = "16095" 
                id_bloco = "288443" 
                
                id_unidade_evento = "12479"
                # Gera o texto formatado correto: "Despacho nº (160) 83906181"
                texto_substituicao = formatar_despacho_evento(evento_certidao_lp, id_unidade_evento)

                if texto_intro_processado and texto_substituicao:
                    # LIMPEZA DE PREVIEW DO FRONT-END
                    # O front manda algo como "Despacho nº [GERADO] (83906181)" ou "{DESPACHO_CERTIDAO_LP}"
                    
                    # 1. Substitui o placeholder padrão
                    texto_intro_processado = texto_intro_processado.replace("{DESPACHO_CERTIDAO_LP}", texto_substituicao)
                    
                    # 2. Substitui o preview visual que o JS gerou (Despacho nº [GERADO]...)
                    # Regex para pegar qualquer variação de "Despacho... (83906181)"
                    if evento_certidao_lp:
                        # Remove o trecho antigo inteiro para evitar duplicação
                        # Procura por: "Despacho" seguido de qualquer coisa até o número do evento
                        padrao_preview = re.compile(r"Despacho.*?" + re.escape(str(evento_certidao_lp)) + r"\)?")
                        texto_intro_processado = padrao_preview.sub(texto_substituicao, texto_intro_processado)

            serie_documento = "344"
            html_status = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{clean_html(texto_status)}</p>" if texto_status else ""
            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""

            if tipo_certidao == 'aposentadoria':
                corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""
            else:
                corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [{"Nome": "Corpo do Texto", "Conteudo": corpo_texto}, {"Nome": "Rodapé", "Conteudo": ""}]
                }
            }

        # ==============================================================================
        # 2.2 LÓGICA ESPECÍFICA: DESPACHO p/ CORSET ou SUAP
        # ==============================================================================
        elif tipo_documento == 'despacho_corset':
            if tipo_certidao == 'aposentadoria':
                id_unidade_sei = "06631"
                assunto = "Aposentadoria"
            else:
                id_unidade_sei = "06631"
                assunto = "Licença-Prêmio"

                # Gera o texto formatado correto: "Despacho nº (160) 83906181"
                texto_substituicao = formatar_despacho_evento(evento_despacho_lp, id_unidade_sei)
                
                if texto_intro_processado and texto_substituicao:
                    # Substitui o preview visual que o JS gerou
                    if evento_despacho_lp:
                        padrao_preview = re.compile(r"Despacho.*?" + re.escape(str(evento_despacho_lp)) + r"\)*")

                        # Se encontrar o padrão complexo, substitui
                        if padrao_preview.search(texto_intro_processado):
                            texto_intro_processado = padrao_preview.sub(texto_substituicao, texto_intro_processado)
                        else:
                            # Verifica se o placeholder está entre parênteses no texto original
                            if f"({evento_despacho_lp})" in texto_intro_processado:
                                texto_intro_processado = texto_intro_processado.replace(f"({evento_despacho_lp})", texto_substituicao)
                            else:
                                texto_intro_processado = texto_intro_processado.replace(f"{evento_despacho_lp}", texto_substituicao)

            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""
            serie_documento = "291"
            corpo_texto = f"""
                {html_intro}
            """

            rodape = f"""
                <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p><br>
                <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": ''},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": ''},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": rodape}
                    ]
                }
            }

        # ==============================================================================
        # 2.3 LÓGICA ESPECÍFICA: DILIGÊNCIA p/ SUAP
        # ==============================================================================
        elif tipo_documento == 'diligencia':
            id_unidade_sei = id_unidade
            serie_documento = "1125"

            link_processo_lp = None
            if lp_processo:
                try:
                    unidade_busca = str(id_unidade) if id_unidade else "16095"
                    payload_lp = {
                        "IdUnidade": unidade_busca, "ProtocoloProcedimento": str(lp_processo), 
                        "SinRetornarAndamentoGeracao": "", "SinRetornarAssinaturas": "", "SinRetornarPublicacao": "", "SinRetornarCampos": "", "SinRetornarBlocos": ""
                    }
                    resp_lp = requests_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento", json=payload_lp)
                    if resp_lp.ok:
                        data_lp = resp_lp.json()
                        if data_lp.get("status") == "success" or "LinkAcesso" in data_lp:
                            link_processo_lp = data_lp.get("LinkAcesso") or (data_lp.get("data") or {}).get("LinkAcesso")
                except Exception as e:
                    print(f"Erro ao buscar link LP: {e}")

            if texto_intro_processado and lp_processo:
                numero_formatado = lp_processo
                if link_processo_lp:
                    numero_formatado = f'<a href="{link_processo_lp}" target="_blank" style="color: blue; text-decoration: underline;">{lp_processo}</a>'
                texto_intro_processado = texto_intro_processado.replace(str(lp_processo), numero_formatado)

            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""

            # Links das Declarações
            LINK_CARGO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-cargos-atualizada-3.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Cargos</strong></a>'
            LINK_BENEFICIO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-beneficios-atualizada-4.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Benefícios</strong></a>'
            LINK_REQ_APOSENTADORIA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Requerimento-de-Aposentadoria.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria</strong></a>'
            LINK_PREV_COMP = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-sobre-previdencia-complementar-Atualizada-2.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988</strong></a>'
            LINK_REQ_APOSENTADORIA_PCD = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/02/Requerimento-para-Aposentadoria-pessoa-com-deficiencia.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria PcD</strong></a>'
            LINK_LAUDO_MEDICO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o Grau da deficiência</strong></a>'
            LINK_LAUDO_CID_DATA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o CID e data da incapacidade</strong></a>'

            html_declaracoes = ""
            if detalhes_declaracao:
                for detalhe in detalhes_declaracao:
                    if detalhe:
                        texto_item = detalhe.strip()
                        if "Requerimento de Aposentadoria" in texto_item: texto_item = texto_item.replace("Declaração de Requerimento de Aposentadoria", LINK_REQ_APOSENTADORIA)
                        elif "Acumulação de Cargos" in texto_item: texto_item = texto_item.replace("Declaração de (Não) Acumulação de Cargos", LINK_CARGO).replace("Declaração de Acumulação de Cargos", LINK_CARGO)
                        elif "Acumulação de Benefícios" in texto_item: texto_item = texto_item.replace("Declaração de (Não) Acumulação de Benefícios", LINK_BENEFICIO).replace("Declaração de Acumulação de Benefícios", LINK_BENEFICIO)
                        elif "Previdência Complementar" in texto_item or "§ 16 do art. 40" in texto_item: texto_item = texto_item.replace("Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988", LINK_PREV_COMP)
                        elif "Requerimento de Aposentadoria PcD" in texto_item: texto_item = texto_item.replace("Declaração de Requerimento de Aposentadoria PcD", LINK_REQ_APOSENTADORIA_PCD)
                        elif "Laudo médico especificando o Grau da deficiência" in texto_item: texto_item = texto_item.replace("Laudo médico especificando o Grau da deficiência", LINK_LAUDO_MEDICO)
                        elif "Laudo médico especificando o CID e data da incapacidade" in texto_item: texto_item = texto_item.replace("Laudo médico especificando o CID e data da incapacidade", LINK_LAUDO_CID_DATA)
                        
                        html_declaracoes += f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>- {texto_item}</p>"
            else:
                html_declaracoes = "<p class='Texto_Justificado_Recuo_Primeira_Linha'>Nenhuma declaração adicional solicitada.</p>"

            corpo_texto = f"""{html_intro}<br>{html_declaracoes}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Após, ultimadas as providências, retornem-nos para prosseguimento do feito.</p>"""

            data_assinatura = """<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p><p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>"""
            nome_funcao = """<br><br><br><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p><p class='Texto_Centralizado'>Supervisora de Aposentadoria</p><br><p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p><p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p><br>"""
            rodape = """<p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>"""
            tipo_aposentadoria_assunto = f"<p class='Texto_Alinhado_Esquerda'>Assunto: {tipo_aposentadoria}</p>"

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": tipo_aposentadoria_assunto},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": data_assinatura},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": nome_funcao},
                        {"Nome": "Rodapé", "Conteudo": rodape}
                    ]
                }
            }

        # ==============================================================================
        # 2.4 LÓGICA ESPECÍFICA: Ofício compulsória
        # ==============================================================================
        elif tipo_documento == 'oficio_compulsoria':
            id_unidade_sei = id_unidade
            serie_documento = "290"

            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""

            # Links das Declarações
            LINK_CARGO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-cargos-atualizada-3.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Cargos</strong></a>'
            LINK_BENEFICIO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-beneficios-atualizada-4.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Benefícios</strong></a>'
            LINK_REQ_APOSENTADORIA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Requerimento-de-Aposentadoria.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria</strong></a>'
            LINK_PREV_COMP = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-sobre-previdencia-complementar-Atualizada-2.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988</strong></a>'
            LINK_REQ_APOSENTADORIA_PCD = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/02/Requerimento-para-Aposentadoria-pessoa-com-deficiencia.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria PcD</strong></a>'
            LINK_LAUDO_MEDICO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o Grau da deficiência</strong></a>'
            LINK_LAUDO_CID_DATA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o CID e data da incapacidade</strong></a>'

            html_declaracoes = ""
            if detalhes_declaracao:
                for detalhe in detalhes_declaracao:
                    if detalhe:
                        texto_item = detalhe.strip()
                        if "Requerimento de Aposentadoria" in texto_item: texto_item = texto_item.replace("Declaração de Requerimento de Aposentadoria", LINK_REQ_APOSENTADORIA)
                        elif "Acumulação de Cargos" in texto_item: texto_item = texto_item.replace("Declaração de (Não) Acumulação de Cargos", LINK_CARGO).replace("Declaração de Acumulação de Cargos", LINK_CARGO)
                        elif "Acumulação de Benefícios" in texto_item: texto_item = texto_item.replace("Declaração de (Não) Acumulação de Benefícios", LINK_BENEFICIO).replace("Declaração de Acumulação de Benefícios", LINK_BENEFICIO)
                        elif "Previdência Complementar" in texto_item or "§ 16 do art. 40" in texto_item: texto_item = texto_item.replace("Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988", LINK_PREV_COMP)
                        elif "Requerimento de Aposentadoria PcD" in texto_item: texto_item = texto_item.replace("Declaração de Requerimento de Aposentadoria PcD", LINK_REQ_APOSENTADORIA_PCD)
                        elif "Laudo médico especificando o Grau da deficiência" in texto_item: texto_item = texto_item.replace("Laudo médico especificando o Grau da deficiência", LINK_LAUDO_MEDICO)
                        elif "Laudo médico especificando o CID e data da incapacidade" in texto_item: texto_item = texto_item.replace("Laudo médico especificando o CID e data da incapacidade", LINK_LAUDO_CID_DATA)
                        
                        html_declaracoes += f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>- {texto_item}</p>"
            else:
                html_declaracoes = "<p class='Texto_Justificado_Recuo_Primeira_Linha'>Nenhuma declaração adicional solicitada.</p>"

            corpo_texto = f"""
            {html_intro}<br>{html_declaracoes}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Após, ultimadas as providências, retornem-nos para prosseguimento do feito.</p>
            <br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p><p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>
            <br><br><br><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p><p class='Texto_Centralizado'>Supervisora de Aposentadoria</p><br><p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p><p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p><br>
            <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            # data_assinatura = """<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p><p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>"""
            # nome_funcao = """<br><br><br><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p><p class='Texto_Centralizado'>Supervisora de Aposentadoria</p><br><p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p><p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p><br>"""
            # rodape = """<p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>"""
            # tipo_aposentadoria_assunto = f"<p class='Texto_Alinhado_Esquerda'>Assunto: {tipo_aposentadoria}</p>"

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Data do Documento", "Conteudo": '' },
                        {"Nome": "Endereçamento-Vocativo-Destinatario", "Conteudo": corpo_texto},
                        {"Nome": "Endereçamento-assunto", "Conteudo": ''},
                        {"Nome": "Vocativo", "Conteudo": ''},
                        {"Nome": "Endereçamento-assunto", "Conteudo": ''},
                        {"Nome": "Corpo do Texto", "Conteudo": ''}
                    ]
                }
            }

        # ==============================================================================
        # 2.5 NOVA LÓGICA: DESPACHO GOIÁSPREV
        # ==============================================================================
        elif tipo_documento == 'despacho_goiasprev':
            id_unidade_sei = "06631"  # SUAP
            serie_documento = "291"   # Série para despachos
            
            # Validação do artigo
            if not artigo_goiasprev or not artigo_goiasprev.strip():
                return {"status": "error", "message": "Artigo do Goiásprev não informado."}
            
            assunto = f"<p class='Texto_Justificado_Esp15'><b>Assunto: Aposentadoria</b></p>"

            # Corpo do texto: Inclui o artigo como destaque
            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""
            
            corpo_texto = f"""
                {html_intro}
            """
            
            # Assinatura e rodapé padrão para despachos
            rodape = f"""
                <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p>
                <br>
                <p class='Texto_Centralizado'><b>{nome_analista}</b></p>
                <p class='Texto_Centralizado'>Supervisora de Aposentadoria</p>
                <br>
                <p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p>
                <p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p>
                <br>
                <p class='Texto_Centralizado'><b>Hudson Amarau de Oliveira</b></p>
                <p class='Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
            """
            
            # Payload para API SEI (estrutura similar aos despachos)

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": assunto},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": ''},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": rodape}
                    ]
                }
            }

        elif tipo_documento == 'historico_funcional':
            # CHAMADA DAS FUNÇÕES ORIGINAIS
            try:
                id_unidade_sei = "06631"  # SUAP
                payload = None
                
                # Nota: As funções originais usam ID fixo 6631 internamente. 
                # Se você precisar mudar isso, teria que alterar o historico_funcional.py.
                # Como não podemos alterar, usamos como está.
                
                if subtipo_hf == 'texto_hf_calculo_media_ch':
                    # Prioriza os dados que vieram do modal (caso o usuário tenha editado a tabela)
                    dados_final = dados_tabela_hf if dados_tabela_hf else session.get('cargas_horarias')
                    
                    if not dados_final:
                        return {"status": "error", "message": "Tabela vazia."}
                    
                    # Chama a função original
                    payload = enviar_media_carga_horaria_sei_service(dados_final, numero_processo, id_unidade_sei)
                    
                elif subtipo_hf == 'texto_hf_planilha_calculo':
                    # Chama a função original
                    payload = enviar_planilha_de_calculo_sei_service(numero_processo, id_unidade_sei)
                    
                elif subtipo_hf == 'texto_hf_termo_ciencia':
                    # Chama a função original
                    payload = enviar_termo_de_ciencia_sei_service(numero_processo, id_unidade_sei)
                
                else:
                    return {"status": "error", "message": "Tipo de documento inválido."}

            except Exception as e:
                return {"status": "error", "message": f"Erro na geração: {str(e)}"}

        # ==============================================================================
        # 4. ENVIO PARA API
        # ==============================================================================
        response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

        if response.status_code != 200:
             return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

        data_resp = response.json()
        
        if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
            documento_gerado = data_resp.get("DocumentoFormatado")
            if not documento_gerado and "data" in data_resp and isinstance(data_resp["data"], dict):
                documento_gerado = data_resp["data"].get("DocumentoFormatado")

            msg_bloco = ""
            if id_bloco and documento_gerado:
                try:
                    payload_bloco = {"IdUnidade": str(id_unidade_sei), "IdBloco": str(id_bloco), "ProtocoloDocumento": str(documento_gerado)}
                    response_bloco = requests_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco)
                    if response_bloco.status_code == 200: msg_bloco = " e incluído no bloco com sucesso."
                    else: msg_bloco = f", mas erro ao incluir no bloco: {response_bloco.text}"
                except Exception as e_bloco: msg_bloco = f", mas erro ao incluir no bloco: {str(e_bloco)}"

            return {"status": "success", "message": f"Documento {documento_gerado} criado com sucesso{msg_bloco}!"}
        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}

    except Exception as e:
        print(f"Erro no service: {e}")
        return {"status": "error", "message": str(e)}