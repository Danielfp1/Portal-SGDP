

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
import logging
import traceback
import re
import os
from app.services.sistema_de_cadastro_de_processos.historico_funcional import (
    enviar_media_carga_horaria_sei_service,
    enviar_planilha_de_calculo_sei_service,
    enviar_termo_de_ciencia_sei_service,
    calcular_carga_horaria_service,
    classe_mapping,
    registrar_log_documento_aposentadoria,
    _extrair_documento_formatado_sei,
    _extrair_link_acesso_sei,
    SEI_UNIDADE_SUAP,
    STATUS_LOG_APOSENTADORIA,
)

NOMES_DOCUMENTOS_LOG_APOSENTADORIA = {
    "certidao_corset": "Certidão CORSET",
    "despacho_corset": "Despacho CORSET",
    "diligencia": "Diligência",
    "oficio_compulsoria": "Ofício Compulsória",
    "despacho_goiasprev": "Despacho GoiásPrev",
    "tabela_carga_horaria": "Tabela de Carga Horária",
    "planilha_carga_horaria": "Planilha de Carga Horária",
    "retificacao_casa_civil": "Ofício Retificação Casa Civil",
    "despacho_suplic": "Despacho SUPLIC",
    "despacho_gevan": "Despacho GEVAN",
    "notificacao_lp": "Notificação Licença-Prêmio",
}

def inserir_documento_service(
        id_unidade, 
        numero_processo, 
        nome_servidor, 
        detalhes_declaracao, 
        texto_intro=None, 
        texto_status=None, 
        nome_analista=None, 
        tipo_documento='diligencia', 
        tipo_certidao=None, 
        tipo_aposentadoria=None, 
        evento_certidao_aposentadoria=None, 
        evento_certidao_lp=None, 
        evento_despacho_lp=None, 
        artigo_goiasprev=None,
        dados_tabela_hf=None,
        dados_planilha_ch=None,
        numero_vinculo=None,
        cargo_servidor=None,
        nivel_progressao=None,
        cargo_id=None,
        artigo_termo_ciencia=None,
        cpf_raw=None,
        servidor_id_raw=None,

        cargo_editavel=None,
        classe_editada=None,
        tipo_nivel_ref=None,
        nivel_ref_editado=None

    ):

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

        def limpar_caracteres_html(texto):
            if not texto:
                return ""
            mapeamento = {
                '—': '&mdash;',  # Travessão longo (Em dash)
                '–': '&ndash;',  # Meio travessão (En dash)
                '“': '&ldquo;',  # Aspas curvas abrindo
                '”': '&rdquo;',  # Aspas curvas fechando
                '"': '&quot;',   # Aspas retas
                '‘': '&lsquo;',  # Aspa simples curva abrindo
                '’': '&rsquo;',  # Aspa simples curva fechando
            }
            for char, html_entity in mapeamento.items():
                texto = texto.replace(char, html_entity)
            return texto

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
                logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")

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
                        logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")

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

            if servidor_id_raw == 24938:
                if tipo_certidao == 'aposentadoria':
                    corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Coordenadora de Informações Correcionais</p>"""
                    # if nome_analista == "ANA PAULA DE OLIVEIRA":
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p>"""
                    # else:
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Coordenadora de Informações Correcionais</p>"""

                else:
                    corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Coordenadora de Informações Correcionais</p>"""
                    # if nome_analista == "ANA PAULA DE OLIVEIRA":
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p>"""
                    # else:
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Coordenadora de Informações Correcionais</p>"""
            else:
                if tipo_certidao == 'aposentadoria':
                    corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""
                    # if nome_analista == "ANA PAULA DE OLIVEIRA":
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p>"""
                    # else:
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Aposentadoria-SUAP/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)<p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""
                else:
                    corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p><p class='Texto_Centralizado'>Corregedora Setorial</p><br><p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""
                    # if nome_analista == "ANA PAULA DE OLIVEIRA":
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)</p>"""
                    # else:
                    #     corpo_texto = f"""{html_intro}<br>{html_status}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Retorne-se <u>à Supervisão de Licenças-SUPLIC/GEVAN.</u></p><br><p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>ANA PAULA DE OLIVEIRA</b></p><p class='Texto_Centralizado'>Corregedora Setorial em Substituição Portaria nº 0552 de 26 de janeiro de 2026 (<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=89167157&id_documento=89670083" target="_blank" style="color: blue; text-decoration: underline;">85422085</a>)<p class='Texto_Centralizado'><b>{nome_analista}</b></p><p class='Texto_Centralizado'>Assessor(a)</p>"""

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
            id_unidade_sei = "06631"
            serie_documento = "1125"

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
                        
                        if "frequências coletivas legíveis" in texto_item: 
                            html_declaracoes += f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_item}</p>"
                        else:
                            html_declaracoes += f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>- {texto_item}</p>"
            else:
                html_declaracoes = "<p class='Texto_Justificado_Recuo_Primeira_Linha'>Nenhuma declaração adicional solicitada.</p>"

            corpo_texto = f"""{html_intro}<br>{html_declaracoes}<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Após, ultimadas as providências, retornem-nos para prosseguimento do feito.</p>"""

            data_assinatura = """<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p><p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>"""
            nome_funcao = """<br><br><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p><br><p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p><p class='Texto_Centralizado'>Supervisora de Aposentadoria</p><br><p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p><p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p><br>"""
            # rodape = """<p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>"""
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
                        {"Nome": "Rodapé", "Conteudo": ""}
                    ]
                }
            }

        # ==============================================================================
        # 2.4 LÓGICA ESPECÍFICA: Ofício compulsória
        # ==============================================================================
        elif tipo_documento == 'oficio_compulsoria':
            id_unidade_sei = "06631"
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
                <p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p>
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

        elif tipo_documento == 'tabela_carga_horaria':
            # CHAMADA DAS FUNÇÕES ORIGINAIS
            try:
                id_unidade_sei = "06631"  # SUAP
                payload = None
                
                style_calibri = 'font-family: Calibri, sans-serif; font-size: 11pt; color: #000;'

                # =========================================================
                # 1. CABEÇALHO (Dinâmico e Editável)
                # =========================================================
                
                # Pega os valores que vieram do formulário. Se estiverem vazios, usa os originais como fallback.
                cargo_final = cargo_editavel.strip() if cargo_editavel else (cargo_servidor or "")
                classe_final = classe_editada.strip() if classe_editada else ""
                tipo_nivel_final = tipo_nivel_ref.strip() if tipo_nivel_ref else "NÍVEL"
                nivel_ref_final = nivel_ref_editado.strip() if nivel_ref_editado else (nivel_progressao or "")

                # Se o usuário deixou a classe preenchida, monta a tag. Se apagou (ou se é Assistente), fica vazio.
                str_classe = f" <strong>CLASSE:&nbsp;</strong>{classe_final}" if classe_final else ""

                html_header = f"""
                <div style="{style_calibri}">
                    <br>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; NOME:&nbsp;</strong>{nome_servidor}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; CARGO:&nbsp;</strong>{cargo_final}{str_classe} <strong>{tipo_nivel_final}:&nbsp;</strong>{nivel_ref_final}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; CPF:&nbsp;</strong>{cpf_raw}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; VÍNCULO:&nbsp;</strong>{numero_vinculo}</p>
                </div>
                <br>
                """
                    
                # Prioriza os dados que vieram do modal (caso o usuário tenha editado a tabela)
                dados_final = dados_tabela_hf if dados_tabela_hf else session.get('cargas_horarias')
                
                if not dados_final:
                    return {"status": "error", "message": "Tabela vazia."}

                # --- 2. CONVERT LIST TO HTML TABLE ---
                html_table = (
                    '<table align="center" border="1" cellspacing="0" cellpadding="3" '
                    'style="border-collapse:collapse; width:55%; margin-left: auto; margin-right: auto; font-family:Calibri, sans-serif; font-size:10pt; text-align:center;">'
                    '<thead>'
                    '<tr style="background-color:#f0f0f0;">'
                    
                    # --- CÉLULA ANO/MÊS SIMULADA ---
                    # Usamos uma tabela interna para posicionar "MÊS" no topo-direita e "ANO" no base-esquerda.
                    # O background-image é um truque: um gradiente linear para fazer a linha diagonal.
                    # Se o SEI remover o gradiente, os textos ainda estarão lá posicionados corretamente.
                    '<th width="6%" style="padding:0; vertical-align:middle; background-image: linear-gradient(to top right, transparent 48%, #aaa 50%, transparent 52%);">'
                        '<div style="display:flex; justify-content:space-between; flex-direction:column; height:100%; min-height:30px; padding:5px;">'
                            '<div style="text-align:right; font-size:8pt; margin-bottom:5px;">MÊS</div>'
                            '<div style="text-align:left; font-size:8pt; margin-top:5px;">ANO</div>'
                        '</div>'
                    '</th>'
                    
                    '<th width="6%">JAN</th><th width="6%">FEV</th><th width="6%">MAR</th>'
                    '<th width="6%">ABR</th><th width="6%">MAI</th><th width="6%">JUN</th>'
                    '<th width="6%">JUL</th><th width="6%">AGO</th><th width="6%">SET</th>'
                    '<th width="6%">OUT</th><th width="6%">NOV</th><th width="6%">DEZ</th>'
                    '</tr>'
                    '</thead>'
                    '<tbody>'
                )

                for row in dados_final:
                    ano = row.get('ano', '-')
                    meses = row.get('meses', [])
                    
                    while len(meses) < 12:
                        meses.append('-')

                    html_table += f'<tr><td style="font-weight:bold; background-color:#fafafa;">{ano}</td>'

                    for mes_val in meses:
                        val_display = str(mes_val) if mes_val else '-'
                        bg_style = ''
                        
                        if mes_val:
                            valor_str = str(mes_val)


                            # Lógica de Formatação Numérica
                            # Verifica se é um número (ignora 'LIP', 'LAC', etc)
                            if valor_str.replace('.', '', 1).isdigit():
                                try:
                                    valor_float = float(valor_str)
                                    # Regra: Se for inteiro (ex: 200.0), mostra sem decimais
                                    if valor_float.is_integer():
                                        val_display = f"{int(valor_float)}"
                                    else:
                                        # Regra: Se tem decimais (ex: 157.5), formata com vírgula e 2 casas
                                        val_display = f"{valor_float:.2f}".replace('.', ',')
                                except:
                                    val_display = valor_str # Fallback
                            else:
                                val_display = valor_str # Mantém textos como LIP, LAC

                        # Lógica de Cores
                        if val_display == 'LIP':
                            bg_style = 'background-color:#cfe2ff;' 
                        elif val_display == 'LAC':
                            bg_style = 'background-color:#d1e7dd;' 
                        elif val_display == 'LPF':
                            bg_style = 'background-color:#fff3cd;'
                        elif val_display == 'LAPOL':
                            bg_style = 'background-color:#f8d7da;'
                        
                            
                        html_table += f'<td style="{bg_style}">{val_display}</td>'
                    html_table += "</tr>"

                html_table += "</tbody></table>"
                
                # --- 3. LEGEND HTML (Subtitle) ---
                # ALTERAÇÃO: Adicionado 'text-align: center;' para centralizar a legenda também
                html_legend = (
                    '<div style="font-family:Calibri, sans-serif; font-size:9pt; margin-top:5px; text-align:center;">'
                    '<span style="background-color:#cfe2ff; border:1px solid #ccc; padding:0px 4px;"><b>LIP</b></span> Licença por interesse particular &nbsp; '
                    '<span style="background-color:#d1e7dd; border:1px solid #ccc; padding:0px 4px;"><b>LAC</b></span> Licença por afastamento de cônjuge &nbsp; '
                    '<span style="background-color:#fff3cd; border:1px solid #ccc; padding:0px 4px;"><b>LPF</b></span> Licença para acompanhamento de pessoa da família sem remuneração'
                    '<br>'
                    '</div>'
                    '<div style="font-family:Calibri, sans-serif; font-size:9pt; margin-top:5px;">'
                    '&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&ensp;&ensp;&ensp;<span style="background-color:#f8d7da; border:1px solid #ccc; padding:0px 4px;"><b>LAPOL</b></span> Licença para Atividade Política sem Remuneração'
                    '</div>'
                )
                
                html_data = f"""
                <br><br>
                <div style="{style_calibri}">
                <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;</strong>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, data da assinatura eletrônica.</p>
                <br><br><br>
                <div style="{style_calibri}">
                <p class="Texto_Centralizado"><b>Elisangela Silva Moreira</b></p>
                <p class="Texto_Centralizado">Supervisora de Aposentadoria</p>
                <br>
                <p class="Texto_Centralizado"><b>Jaqueline Batista Lago</b></p>
                <p class="Texto_Centralizado">Gerente de Direitos e Vantagens</p>
                </div>
                </div>
                """

                # --- 3. FOOTER HTML ---
                # html_footer = f"""
                # """

                # --- 4. COMBINE ---
                corpo_texto = html_header + html_table + html_legend
                
                # IMPORTANT: Ensure it's a clean string
                corpo_texto = corpo_texto.replace('\n', '').strip()

                # Chama a função original
                # payload = enviar_media_carga_horaria_sei_service(dados_final, numero_processo, id_unidade_sei)

                # Payload
                payload = {
                        "IdUnidade": id_unidade_sei,
                        "Documento": {
                            "IdProcedimento": numero_processo,
                            "Tipo": "G",
                            "IdSerie": 5840,
                            "Descricao": "Documento inserido via API",
                            "NivelAcesso": "1",
                            "IdHipoteseLegal": "19",
                            "ConteudoSecoes": [
                                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                                {"Nome": "Data do documento", "Conteudo": html_data},
                                {"Nome": "Rodapé", "Conteudo": ""}
                            ]
                        }
                    }
                
        # elif tipo_documento == 'planilha_calculo':

                # elif subtipo_hf == 'texto_hf_planilha_calculo':
                #     # Chama a função original
                #     # payload = enviar_planilha_de_calculo_sei_service(numero_processo, id_unidade_sei)

                #     # Payload
                #     payload = {
                #             "IdUnidade": IdUnidade,
                #             "Documento": {
                #                 "IdProcedimento": numero_processo,
                #                 "Tipo": "G",
                #                 "IdSerie": IdSerie,
                                # "NomeArvore": "Tabela de Carga Horária Anual",
                #                 "Descricao": "Documento inserido via API",
                #                 "NivelAcesso": NivelAcesso,
                #                 "IdHipoteseLegal": IdHipoteseLegal,
                #                 "ConteudoSecoes": ConteudoSecoes
                #             }
                #         }

        # elif tipo_documento == 'termo_ciencia':
                # elif subtipo_hf == 'texto_hf_termo_ciencia':
                #     # Chama a função original
                #     # payload = enviar_termo_de_ciencia_sei_service(numero_processo, id_unidade_sei)

                #     # Payload
                #     payload = {
                #         "IdUnidade": IdUnidade,
                #         "Documento": {
                #             "IdProcedimento": numero_processo,
                #             "Tipo": "G",
                #             "IdSerie": IdSerie,
                            # "NomeArvore": "Tabela de Carga Horária Anual",
                #             "Descricao": "Documento inserido via API",
                #             "NivelAcesso": NivelAcesso,
                #             "IdHipoteseLegal": IdHipoteseLegal,
                #             "ConteudoSecoes": ConteudoSecoes
                #         }
                #     }
                
            except Exception as e:
                logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")
                return {"status": "error", "message": f"Erro na geração: {str(e)}"}

        elif tipo_documento == 'planilha_carga_horaria':
            try:
                id_unidade_sei = "06631" # SUAP
                
                # ESTILOS GERAIS ATUALIZADOS (Preto padrão, fonte 10pt, largura 90% centralizada)
                style_calibri = 'font-family: Calibri, sans-serif; font-size: 11pt; color: #000;'
                style_table = 'border-collapse:collapse; width:80%; margin-left:auto; margin-right:auto; font-family:Calibri, sans-serif; font-size:10pt; color: #000;'
                style_th = 'background-color:#f0f0f0; font-weight:bold; padding: 4px;'
                style_td = 'padding: 4px;'
                
                fin = dados_planilha_ch.get('financeiro', dados_planilha_ch)
                rubricas_calculadas = dados_planilha_ch.get('rubricas_calculadas', [])

                tabela_venc = dados_planilha_ch.get('tabela_vencimento') or \
                              dados_planilha_ch.get('tabela_vencimentos') or \
                              fin.get('tabela_vencimento') or \
                              {}

                linhas_memoria = dados_planilha_ch.get('detalhes', [])
                total_meses_acumulados = dados_planilha_ch.get('total_meses', 0)
                total_horas_acumuladas = dados_planilha_ch.get('total_horas', 0)

                media_final_val = fin.get('media_final')
                if not media_final_val or media_final_val == 'None':
                    val_float = dados_planilha_ch.get('media_final', 0)
                    media_final_val = f"{float(val_float):.2f}".replace('.', ',') if val_float else "0,00"

                # --- HELPERS ---
                def formatar_valor(valor, casas=2):
                    try:
                        if not valor: return "R$ 0,00"
                        v_str = str(valor).replace('R$', '').replace(' ', '').strip()
                        v_float = float(v_str)
                        if casas == 4: formato_us = f"{v_float:,.4f}"
                        else: formato_us = f"{v_float:,.2f}"
                        return f"R$ {formato_us.replace(',', 'X').replace('.', ',').replace('X', '.')}"
                    except: return str(valor)

                def fmt_total_horas(valor):
                    try:
                        v_float = float(valor)
                        if v_float.is_integer(): return f"{v_float:,.0f}".replace(',', '.')
                        val_str = f"{v_float:,.2f}"
                        return val_str.replace(',', 'X').replace('.', ',').replace('X', '.')
                    except: return str(valor)

                # =========================================================
                # 1. CABEÇALHO (Dinâmico e Editável)
                # =========================================================
                
                # Pega os valores que vieram do formulário. Se estiverem vazios, usa os originais como fallback.
                cargo_final = cargo_editavel.strip() if cargo_editavel else (cargo_servidor or "")
                classe_final = classe_editada.strip() if classe_editada else ""
                tipo_nivel_final = tipo_nivel_ref.strip() if tipo_nivel_ref else "NÍVEL"
                nivel_ref_final = nivel_ref_editado.strip() if nivel_ref_editado else (nivel_progressao or "")

                # Se o usuário deixou a classe preenchida, monta a tag. Se apagou (ou se é Assistente), fica vazio.
                str_classe = f" <strong>CLASSE:&nbsp;</strong>{classe_final}" if classe_final else ""

                html_header = f"""
                <div style="{style_calibri}">
                    <br>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; NOME:&nbsp;</strong>{nome_servidor}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; CARGO:&nbsp;</strong>{cargo_final}{str_classe} <strong>{tipo_nivel_final}:&nbsp;</strong>{nivel_ref_final}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; CPF:&nbsp;</strong>{cpf_raw}</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; VÍNCULO:&nbsp;</strong>{numero_vinculo}</p>
                </div>
                <br>
                """

                # 2. TABELA 1: MEMÓRIA DE CÁLCULO
                # html_memoria = f"""
                # <table border="1" style="{style_table} text-align:center;">
                #     <tr style="{style_th}">
                #         <th width="40%">DESCRIÇÃO</th>
                #         <th width="20%">CH</th>
                #         <th width="15%">MESES</th>
                #         <th width="25%">TOTAL</th>
                #     </tr>
                # """
                html_memoria = f"""
                <table border="1" style="{style_table} text-align:center;">
                    <tr style="{style_th}">
                        <th width="35%">SOMATÓRIA DA CARGA HORÁRIA GLOBAL</th>
                        <th width="15%">Carga Horária</th>
                        <th width="20%">Carga Horária Equivalente</th>
                        <th width="10%">Quantidade</th>
                        <th width="20%">Total</th>
                    </tr>
                """
                for row in linhas_memoria:
                    ch_original = row.get('carga_horaria_original', 0)
                    ch_calculada = row.get('carga_horaria_calculada', 0)
                    qtd_meses = row.get('qtd_meses', 0)
                    total_linha = row.get('total', 0)
                    
                    # Formata a CH Original
                    ch_original_display = f"{float(ch_original):.2f}".replace('.', ',')
                    
                    # Formata a CH Equivalente
                    ch_calc_display = f"{float(ch_calculada):.2f}".replace('.', ',')
                    
                    # Estilo condicional se houve ajuste
                    style_ch_original = ""
                    if abs(float(ch_original) - float(ch_calculada)) > 0.1:
                        style_ch_original = "font-weight:bold; color: #000;"
                        
                        # Verifica qual regra foi aplicada baseada no dicionário frontend
                        tipo_ajuste = str(row.get('tipo_ajuste', '')).strip().lower()
                        if tipo_ajuste == 'iii':
                            ch_original_display += "<sup> (iii)</sup>"
                        else:
                            ch_original_display += "<sup> (i)</sup>"
                    
                    total_display = fmt_total_horas(total_linha)

                    html_memoria += f"""
                    <tr>
                        <td style="text-align:left; padding-left:10px; font-style:italic; {style_td}">CARGA HORÁRIA X QUANTIDADE DE MESES:</td>
                        <td style="{style_ch_original} {style_td}">{ch_original_display}</td>
                        <td style="font-weight:bold; {style_td}">{ch_calc_display}</td>
                        <td style="{style_td}">{qtd_meses}</td>
                        <td style="text-align:right; padding-right:10px; font-weight:bold; {style_td}">{total_display}</td>
                    </tr>
                    """
                
                total_geral_display = fmt_total_horas(total_horas_acumuladas)
                media_final_display = f"{media_final_val} <sup>(ii)</sup>"

                html_memoria += f"""
                    <tr style="font-weight:bold; background-color:#f9f9f9;">
                        <td style="text-align:left; padding-left:10px; {style_td}">-</td>
                        <td style="{style_td}">-</td>
                        <td style="{style_td}">-</td>
                        <td style="{style_td}">{total_meses_acumulados}</td>
                        <td style="text-align:right; padding-right:10px; {style_td}">{total_geral_display}</td>
                    </tr>
                    <tr style="font-weight:bold;">
                        <td colspan="4" style="text-align:center; {style_td}">MÉDIA DA CARGA HORÁRIA DO PERÍODO LABORADO
                            <div style="font-weight:normal; font-size: 0.85em; margin-top: 2px;">
                                (somatório da carga horária dividido pelo total de meses)
                            </div>
                        </td>
                        <td style="text-align:right; padding-right:10px; {style_td}">{media_final_display}</td>
                    </tr>
                </table>
                <br>
                """

                # 3. TABELA 2: VENCIMENTO (Ajustada para 50/25/25)
                val_hora_aula = formatar_valor(fin.get('hora_aula'), casas=4)
                val_venc_mensal = formatar_valor(fin.get('vencimento_mensal'), casas=2)

                html_vencimento = f"""
                <table border="1" style="{style_table} text-align:center;">
                    <tr>
                        <th style="{style_td} width: 50%;">MÉDIA CH</th>
                        <th style="{style_td} width: 25%;">VALOR HORA AULA</th>
                        <th style="{style_td} width: 25%;">VENCIMENTO MENSAL</th>
                    </tr>
                    <tr style="font-weight:bold;">
                        <td style="{style_td}">{media_final_display}</td>
                        <td style="{style_td}">{val_hora_aula}</td>
                        <td style="{style_td}">{val_venc_mensal}</td>
                    </tr>
                </table>
                <br>
                """

                # 4. TABELA 3: CÁLCULO ANUAL INTEGRAL (Separada)
                val_venc_anual = formatar_valor(fin.get('vencimento_anual'))
                val_vencimento = formatar_valor(fin.get('vencimento_mensal'))
                # Salário mínimo e ano vêm da API, para o documento não ficar preso a um ano fixo
                val_salario_minimo = f"R$ {fin.get('salario_minimo')}"
                ano_salario_minimo = dados_planilha_ch.get('ano_salario_minimo')
                
                html_integral = f"""
                <p class="Texto_Centralizado"><b>CÁLCULO ANUAL DOS PROVENTOS</b></p>
                <br>

                <!-- TABELA 1: VENCIMENTO E SALÁRIO MÍNIMO (3 Colunas: 50/25/25) -->
                <table border="1" style="{style_table}">
                    <tr style="{style_th}">
                        <th style="text-align:left; width: 50%;">VALOR DO VENCIMENTO</th>
                        <th style="text-align:center; width: 25%;">QTDE</th>
                        <th style="text-align:right; width: 25%;">VALOR</th>
                    </tr>
                    <tr>
                        <td style="padding-left:10px; {style_td}">VENCIMENTO</td>
                        <td style="text-align:center; font-weight:bold; {style_td}">{media_final_val}</td>
                        <td style="text-align:right; padding-right:10px; font-weight:bold; {style_td}">{val_vencimento}</td>
                    </tr>
                    <tr>
                        <td style="padding-left:10px; {style_td}">VALOR DO SALÁRIO MÍNIMO DE {ano_salario_minimo}</td>
                        <td style="text-align:center; font-weight:bold; {style_td}">-</td>
                        <td style="text-align:right; padding-right:10px; font-weight:bold; {style_td}"><b>{val_salario_minimo}</b></td>
                    </tr>
                </table>
                <br>

                <!-- TABELA 2: CÁLCULO ANUAL INTEGRAL (2 Colunas: 50/50 para alinhar a barra) -->
                <table border="1" style="{style_table}">
                    <tr style="{style_th}">
                        <th colspan="2" style="text-align:left;">CÁLCULO ANUAL INTEGRAL</th>
                    </tr>
                    <tr>
                        <td style="padding-left:10px; {style_td} width: 50%;"><strong>VENCIMENTO</strong> ({media_final_val}h)</td>
                        <td style="text-align:right; padding-right:10px; font-weight:bold; {style_td} width: 50%;">{val_venc_anual}</td>
                    </tr>
                """ 

                # --- LOOP PARA ADICIONAR AS LINHAS DINÂMICAS ---
                for rubrica in rubricas_calculadas:
                    nome = rubrica.get('nome', '')
                    valor_anual = formatar_valor(rubrica.get('valor_anual'))
                    percentual = rubrica.get('percentual', 0)
                    
                    desc_extra = ""
                    if "GRATIFICAÇÃO ADICIONAL" in nome:
                        qtd_qq = rubrica.get('qtd_qq', 0)
                        # Removemos o traço "-", pois o espaçamento visual já separa os itens
                        desc_extra = f"({qtd_qq}) QQ"
                    
                    html_integral += f"""
                    <tr>
                        <!-- Adicionei padding-right:10px para a porcentagem não colar na borda -->
                        <td style="padding-left:10px; padding-right:10px; {style_td}">
                            
                            <!-- Texto alinhado à ESQUERDA (Padrão) -->
                            <strong>{nome}</strong> {desc_extra}
                            
                            <!-- Porcentagem alinhada à DIREITA (Float) -->
                            <span style="float:right; margin-right: 20px;">({percentual}%)</span>
                            
                        </td>
                        <td style="text-align:right; padding-right:10px; font-weight:bold; {style_td}">
                            {valor_anual}
                        </td>
                    </tr>
                    """

                html_integral += "</table><br>"

                # 5. TABELAS DE TOTAIS (2 Colunas: 50/50)
                val_total_geral = formatar_valor(fin.get('total_geral'))
                val_mensal_final = formatar_valor(fin.get('valor_mensal_final'))

                html_totais = f"""
                <table border="1" style="{style_table}">
                    <tr style="{style_th}">
                        <td style="text-align:center; {style_td} width: 50%;">TOTAL GERAL ANUAL</td>
                        <td style="text-align:right; padding-right:10px; {style_td} width: 50%;">{val_total_geral}</td>
                    </tr>
                </table>
                <br>
                <table border="1" style="{style_table}">
                    <tr style="font-weight:bold;">
                        <td style="text-align:center; {style_td} width: 50%;">VALOR MENSAL FINAL</td>
                        <td style="text-align:right; padding-right:10px; {style_td} width: 50%;">{val_mensal_final}</td>
                    </tr>
                </table>
                """

                style_obs = 'font-family: Calibri, sans-serif; font-size: 7pt;'

                def usar_regra_iii(linhas):
                    if not isinstance(linhas, list):
                        return False

                    for item in linhas:
                        if not isinstance(item, dict):
                            continue

                        tipo_ajuste = str(item.get('tipo_ajuste', '')).strip().lower()
                        if tipo_ajuste == 'iii':
                            return True

                        try:
                            carga_original = float(item.get('carga_horaria_original', 0))
                        except (TypeError, ValueError):
                            continue

                        if carga_original in {90, 108, 135, 180, 130}:
                            return True

                    return False

                usou_regra_iii = usar_regra_iii(linhas_memoria)

                # 6. OBSERVAÇÕES
                html_obs = f"""
                <div style="{style_obs}">
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;Observação:</strong> Planilha demonstrativa dos cálculos para fins de fixação dos proventos.</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;(i)</strong> Conforme disposto no art. 121 da lei 13.909, de 25 de setembro de 2021, com redação dada pela lei n° 21.682, de 15 de dezembro de 2022, os valores das cargas horárias de 105h, 157,5h e 210h correspondem aos valores atuais das de 100h, 150h e 200h, respectivamente.</p>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;(ii)</strong> O cálculo da média da carga horária tem como base o disposto no art. 121 da lei 13.909, de 25 de setembro de 2021, com redação dada pela lei n° 21.682, de 15 de dezembro de 2022, ou seja, os valores das cargas horárias exercidas até dezembro de 2022, correspondem a 0,952380 em valores atuais.</p>
                    {f'<p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;(iii)</strong> Conforme a lei 10.872, de 01 de julho de 1989, os valores das cargas horárias de 90h, 135h e 180h correspondem aos valores atuais das de 100h, 150h e 200h, respectivamente.</p>' if usou_regra_iii else ''}
                    {f'<p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;(iv)</strong> O cálculo da média da carga horária tem como base a lei 10.872, de 01 de julho de 1989, ou seja, os valores das cargas horárias exercidas antes de 01 de novembro de 1990, correspondem a 1,111111 em valores atuais.</p>' if usou_regra_iii else ''}
                </div>
                """

                # --- SEGUNDA PÁGINA: TABELAS DE REFERÊNCIA ---
                def fmt_moeda_quadros(val):
                    try:
                        if not val: return "-"
                        valor_float = float(val)
                        valor_hora_aula = valor_float / 200
                        return f"R$ {valor_hora_aula:.4f}".replace('.', ',')
                    except: return "-"

                q_perm = {
                    'I': tabela_venc.get('1', {}),
                    'II': tabela_venc.get('2', {}),
                    'III': tabela_venc.get('3', {}),
                    'IV': tabela_venc.get('4', {})
                }

                referencia_salarial = dados_planilha_ch.get('referencia_salarial_usada', 'Referência Atual')

                if referencia_salarial == "3/2026":
                    referencia_salarial = "1/2026"

                html_quadro_permanente = f"""
                <div style="margin-top:30px; {style_calibri}">
                    <p class="Texto_Centralizado"><b>VALOR DA HORA AULA MAGISTÉRIO PARA 200H</b></p>
                    <p class="Texto_Centralizado">Vigência: {referencia_salarial}</p>
                    <br>
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;Quadro Permanente: Professor</strong></p>
                    <table border="1" style="{style_table} text-align:center;">
                        <tr style="{style_th}">
                            <th>Nível</th><th>Classe I</th><th>Classe II</th><th>Classe III</th><th>Classe IV</th>
                        </tr>
                """
                letras_perm = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O']
                for letra in letras_perm:
                    if any(q_perm[c].get(letra) for c in ['I', 'II', 'III', 'IV']):
                        html_quadro_permanente += f"""
                        <tr>
                            <td>{letra}</td>
                            <td>{fmt_moeda_quadros(q_perm['I'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_perm['II'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_perm['III'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_perm['IV'].get(letra))}</td>
                        </tr>
                        """
                html_quadro_permanente += "</table></div>"

                q_trans = {
                    'PA-A': tabela_venc.get('5', {}),
                    'PA-B': tabela_venc.get('6', {}),
                    'PA-C': tabela_venc.get('7', {}),
                    'PA-D': tabela_venc.get('8', {})
                }

                html_quadro_transitorio = f"""
                <div style="margin-top:20px; {style_calibri}">
                    <p class="Espaco_topo"><strong>&nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;Quadro Transitório: Professor Assistente</strong></p>
                    <table border="1" style="{style_table} text-align:center;">
                        <tr style="{style_th}">
                            <th>Referência</th><th>PA - A</th><th>PA - B</th><th>PA - C</th><th>PA - D</th>
                        </tr>
                """
                
                letras_trans = ['A', 'B', 'C', 'D', 'E', 'F', 'G'] 
                
                for letra in letras_trans:
                    if any(q_trans[c].get(letra) for c in ['PA-A', 'PA-B', 'PA-C', 'PA-D']):
                        html_quadro_transitorio += f"""
                        <tr>
                            <td>{letra}</td>
                            <td>{fmt_moeda_quadros(q_trans['PA-A'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_trans['PA-B'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_trans['PA-C'].get(letra))}</td>
                            <td>{fmt_moeda_quadros(q_trans['PA-D'].get(letra))}</td>
                        </tr>
                        """
                html_quadro_transitorio += "</table></div>"

                # MONTAGEM FINAL
                corpo_texto = html_header + html_memoria + html_vencimento + html_integral + html_totais + html_obs + "<br>" + html_quadro_permanente + html_quadro_transitorio
                corpo_texto = corpo_texto.replace('\n', '').strip()

                payload = {
                    "IdUnidade": id_unidade_sei,
                    "Documento": {
                        "IdProcedimento": numero_processo,
                        "Tipo": "G",
                        "IdSerie": 14433, 
                        "Descricao": "",
                        "NivelAcesso": "0",
                        "ConteudoSecoes": [
                            {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                            {"Nome": "Data do documento", "Conteudo": ""},
                            {"Nome": "Rodapé", "Conteudo": ""}
                        ]
                    }
                }

                response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

                if response.status_code != 200:
                    return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

                data_resp = response.json()
                evento_planilha = _extrair_documento_formatado_sei(data_resp)
                link_planilha = _extrair_link_acesso_sei(data_resp)
                if evento_planilha:
                    registrar_log_documento_aposentadoria(
                        processo=numero_processo,
                        evento=evento_planilha,
                        documento_gerado="Planilha de Carga Horária",
                        conteudo_documento=corpo_texto,
                        link_acesso=link_planilha,
                        unidade=SEI_UNIDADE_SUAP,
                        status=STATUS_LOG_APOSENTADORIA,
                    )

                # =====================================================================
                # NOVO: VERIFICAÇÃO PARA PULAR O TERMO DE CIÊNCIA (ART. 3 E ART. 6)
                # =====================================================================
                # A planilha já foi criada no SEI: um artigo vazio não pode quebrar aqui e levar a uma segunda planilha
                artigo_limpo = (artigo_termo_ciencia or "").strip()
                
                if not (artigo_limpo.startswith("Art. 3") or artigo_limpo.startswith("Art. 6")):
                    
                    if artigo_limpo.startswith("Art. 4") or artigo_limpo.startswith("Art. 20"):
                        # Force the long standard text
                        artigo = "Art. 4º, § 8º, inciso I, da EC nº 103/2019"
                    else:
                        # Use the value exactly as it came from the HTML
                        artigo = artigo_limpo

                    corpo_texto_termo = f"""
                    <div style="margin-top:20px; {style_calibri}">
                    <p class="Texto_Alinhado_Esquerda"><b>PROCESSO N°:</b> {numero_processo}</p>
                    <p class="Texto_Alinhado_Esquerda"><b>SERVIDOR(A):</b> {nome_servidor}</p>
                    <p class="Texto_Alinhado_Esquerda"><b>CARGO:</b> {cargo_servidor}</p>
                    <p class="Texto_Alinhado_Esquerda"><b>CPF:</b> {cpf_raw}</p>
                    <p class="Texto_Alinhado_Esquerda"><b>VÍNCULO:</b> {numero_vinculo}</p>
                    </div>
                    <br>
                    <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Declaro que tomei conhecimento dos cálculos da média da carga horária, realizado na forma {artigo}, que incidirá sobre os valores das rubricas dos proventos de minha aposentadoria</p>
                    <br>
                    <div style="margin-top:20px; {style_calibri}">
                    <p class="Texto_Alinhado_Esquerda"><b>MÉDIA DA CARGA HORÁRIA:</b> {media_final_val}</p>
                    <p class="Texto_Alinhado_Esquerda"><b>VALOR DOS PROVENTOS MENSAIS:</b> {val_mensal_final}</p>
                    </div>
                    <br>
                    <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>Dessa forma, solicito:</p>
                    <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>( &nbsp; &nbsp ) o prosseguimento do processo de aposentadoria;</p>
                    <p class='Texto_Justificado_Recuo_Primeira_Linha_Esp15'>( &nbsp; &nbsp ) o sobrestamento do processo de aposentadoria;</p>
                    <br>
                    """

                    data_termo = f"""
                    <p class='Texto_Alinhado_Direita'>Goiânia, _______ de ________________ de {datetime.now().year}</p>
                    <br>
                    <br>
                    <br>
                    <br>
                    <p class='Texto_Centralizado'>_______________________________________________<br><b>{nome_servidor}</b></p>
                    <br>
                    <br>
                    """

                    payload_termo = {
                        "IdUnidade": id_unidade_sei,
                        "Documento": {
                            "IdProcedimento": numero_processo,
                            "Tipo": "G",
                            "IdSerie": 785, 
                            "Descricao": "",
                            "NivelAcesso": "0",
                            "ConteudoSecoes": [
                                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto_termo},
                                {"Nome": "Data", "Conteudo": data_termo},
                                {"Nome": "Rodapé", "Conteudo": ""}
                            ]
                        }
                    }
                    
                    # Executa a chamada para gerar o Termo de Ciência
                    response_termo = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload_termo)
                    
                    if response_termo.status_code != 200:
                        return {"status": "error", "message": f"Planilha gerada, mas erro ao gerar Termo de Ciência: {response_termo.text}"}

                    data_resp_termo = response_termo.json() if response_termo.content else {}
                    evento_termo = _extrair_documento_formatado_sei(data_resp_termo)
                    link_termo = _extrair_link_acesso_sei(data_resp_termo)
                    if evento_termo:
                        registrar_log_documento_aposentadoria(
                            processo=numero_processo,
                            evento=evento_termo,
                            documento_gerado="Termo de Ciência",
                            conteudo_documento=corpo_texto_termo,
                            link_acesso=link_termo,
                            unidade=SEI_UNIDADE_SUAP,
                            status=STATUS_LOG_APOSENTADORIA,
                        )

                # Retorno de sucesso no final do bloco 'planilha_carga_horaria'
                # Se pulou o IF acima, ele simplesmente retorna sucesso sem gerar o termo!
                return {"status": "success", "message": "Documento(s) gerado(s) com sucesso no SEI!"}

            except Exception as e:
                logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")
                return {"status": "error", "message": f"Erro na geração da planilha: {str(e)}"}

        elif tipo_documento == 'retificacao_casa_civil':
            try:
                id_unidade_sei = "06631" # SUAP

                html_intro = f"{texto_intro_processado}" if texto_intro_processado else ""

                data_assinatura = """
                <p class="Tabela_Texto_Alinhado_Direita">Goiânia, data da assinatura eletrônica.</p>
                """

                corpo_do_texto = """
                <p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p>
                <p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p>
                <br>
                <p class='Texto_Centralizado'><b>Hudson Amarau de Oliveira</b></p>
                <p class='Texto_Centralizado'>Superintendente de Gestão e Desenvolvimento de Pessoas</p>
                <br>
                <p class='Texto_Centralizado'><b>Aparecida de Fátima Gavioli Soares Pereira</b></p>
                <p class='Texto_Centralizado'>Secretária de Estado de Educação</p>
                <br>
                <br>
                <br>
                """

                payload = {
                    "IdUnidade": id_unidade_sei,
                    "Documento": {
                        "IdProcedimento": numero_processo,
                        "Tipo": "G",
                        "IdSerie": 290, 
                        "Descricao": "",
                        "NivelAcesso": "0",
                        "ConteudoSecoes": [
                            {"Nome": "Data do Documento", "Conteudo": data_assinatura},
                            {"Nome": "Endereçamento-Vocativo-Destinatario", "Conteudo": html_intro},
                            {"Nome": "Endereçamento-assunto", "Conteudo": ""},
                            {"Nome": "Vocativo", "Conteudo": ""},
                            {"Nome": "Corpo do Texto", "Conteudo": corpo_do_texto}
                        ]
                    }
                }

            except Exception as e:
                logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")
                return {"status": "error", "message": f"Erro na geração da planilha: {str(e)}"}

        # ==============================================================================
        # LÓGICA ESPECÍFICA: DESPACHO p/ CORSET ou SUAP
        # ==============================================================================
        elif tipo_documento == 'despacho_suplic':

            id_unidade_sei = "12479"
            assunto = "Aposentadoria"

            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""
            serie_documento = "291"
            corpo_texto = f"""
                {html_intro}
            """

            rodape = f"""
                <br>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p>
                <br>
                <br>
                <br>
                <p class='Texto_Centralizado'><i><strong>{nome_analista}</strong></i></p><p class='Texto_Centralizado'><i>Analista de Processos</i></p>
                <br>
                <br>
                <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            assunto_urgente = f"""
                <p class='Texto_Justificado'>Assunto: Aposentadoria.</p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E</b></span></p>
            """

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": assunto_urgente},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": ''},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": rodape}
                    ]
                }
            }

        if tipo_documento == "despacho_gevan":

            id_unidade_sei = "12479"
            assunto = "Aposentadoria"

            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>" if texto_intro_processado else ""
            serie_documento = "291"
            corpo_texto = f"""
                {html_intro}
            """

            rodape = f"""
                <br>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p>
                <br>
                <br>
                <br>
                <p class='Texto_Centralizado'><i><strong>{nome_analista}</strong></i></p><p class='Texto_Centralizado'><i>Analista de Processos</i></p>
                <br>
                <br>
                <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p><p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p><p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            assunto_urgente = f"""
                <p class='Texto_Justificado'>Assunto: Aposentadoria.</p>
                <br>
                <p class='Texto_Centralizado'><span style="color: red;"><b>U R G E N T E</b></span></p>
            """

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": assunto_urgente},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": ''},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": rodape}
                    ]
                }
            }

        # ==============================================================================
        # LÓGICA ESPECÍFICA: Notificação LP
        # ==============================================================================
        elif tipo_documento == 'notificacao_lp':

            id_unidade_sei = "06631"

            texto_intro_processado = limpar_caracteres_html(texto_intro_processado)

            html_intro = f"{texto_intro_processado}" if texto_intro_processado else ""
            serie_documento = "270"
            corpo_texto = f"""
                {html_intro}
            """

            data = f"""
                <p class='Texto_Centralizado'><hr></p>
                <p class='Texto_Centralizado_Maiusculas'><b>MANIFESTAÇÃO DO(A) SERVIDOR(A)</b></p>
                <br>
                <p class='Tabela_Texto_Alinhado_Esquerda'>Eu, {nome_servidor}, CPF nº {cpf_raw}, ciente do teor da presente notificação, manifesto minha opção, de forma livre e expressa, pela alternativa abaixo assinalada:</p>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha'>(&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;) Alternativa &ldquo;a&rdquo; &mdash; prosseguimento imediato da aposentadoria, com envio dos autos a Goiasprev e consequente formalização da publicação do ato de aposentadoria.</p>
                <br>
                <p class='Texto_Justificado_Recuo_Primeira_Linha'>(&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;) Alternativa &ldquo;b&rdquo; &mdash; continuidade do usufruto da licença-prêmio até o seu término. Informa que ao optar pela continuidade do usufruto da licença-prêmio o processo de aposentadoria aguardará o encerramento do respectivo período, quando então o feito retornará seu regular processamento.</p>
                <br>
                <br>
                <br>
                <p class='Tabela_Texto_Alinhado_Esquerda'>Data: _____/_____/________</p>
                <br>
                <p class='Texto_Centralizado'>_______________________________________________</p>
                <p class='Texto_Centralizado'>{nome_servidor}</p>
                <br>
            """

            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G", "IdSerie": serie_documento, "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data", "Conteudo": data},
                        {"Nome": "Rodapé", "Conteudo": ""}
                    ]
                }
            }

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

            # Lógica de atualização do evento LP (Apenas para certidão que NÃO é de aposentadoria)
            if tipo_documento == "certidao_corset" and tipo_certidao != "aposentadoria":
                
                # A lógica: Se o usuário tem ocorrências, "CONSTA" vai aparecer. 
                # Porém "NADA CONSTA" também contém a palavra "CONSTA".
                # Para evitar falsos positivos, removemos todas as instâncias exatas de "NADA CONSTA". 
                # Se ainda sobrar a palavra "CONSTA", significa que ele tem pelo menos 1 ocorrência registrada.
                texto_verificacao = html_status.upper().replace("NADA CONSTA", "")
                
                if "CONSTA" in texto_verificacao:
                    status_processo = "3" # Com ocorrência
                else:
                    status_processo = "6" # Limpo (NADA CONSTA) → Análise Final
                    
                response_log = requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_licenca_premio/registar_evento_criado",
                    json={
                        "numero_processo": numero_processo, 
                        "documento_gerado": documento_gerado, 
                        "status_processo": status_processo,
                        "numero_vinculo": numero_vinculo
                    } 
                )
            elif documento_gerado:
                nome_doc_log = NOMES_DOCUMENTOS_LOG_APOSENTADORIA.get(
                    tipo_documento,
                    str(tipo_documento or "Documento SEI").replace("_", " ").title(),
                )
                secoes_payload = (payload.get("Documento") or {}).get("ConteudoSecoes") or []
                conteudo_log = "".join(
                    str(sec.get("Conteudo") or "")
                    for sec in secoes_payload
                    if isinstance(sec, dict)
                )
                link_doc_log = _extrair_link_acesso_sei(data_resp)
                registrar_log_documento_aposentadoria(
                    processo=numero_processo,
                    evento=documento_gerado,
                    documento_gerado=nome_doc_log,
                    conteudo_documento=conteudo_log,
                    link_acesso=link_doc_log,
                    bloco_assinatura=str(id_bloco or ""),
                    unidade=SEI_UNIDADE_SUAP,
                    status=STATUS_LOG_APOSENTADORIA,
                )

            return {"status": "success", "message": f"Documento {documento_gerado} criado com sucesso{msg_bloco}!"}
        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}


    except Exception as e:
        logging.error(f"Erro em inserir_documento_service: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": str(e)}