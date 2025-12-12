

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

from datetime import date, datetime
from app.config.requests import requests_session
import traceback
import re

def inserir_documento_service(id_unidade, numero_processo, nome_servidor, nome_cre, detalhes_declaracao, texto_intro=None, texto_status=None, nome_analista=None, tipo_documento='diligencia', tipo_certidao=None, tipo_aposentadoria=None, id_bloco=None):
    """
    Gera o documento (Diligência ou Corset) no SEI.
    """
    try:
        # ==============================================================================
        # 1. PREPARAÇÃO DE TEXTOS COMUNS
        # ==============================================================================
        
        # Função auxiliar para limpar HTML básico vindo do front
        def clean_html(text):
            if not text: return ""
            t = text.replace('\n', '<br>')
            t = t.replace('<b>', '<strong>').replace('</b>', '</strong>')
            return t

        # --- Substituir Link de Evento ---
        def processar_links_evento(text):
            if not text: return ""
            
            # Padrão: {n°evento(NUMERO)}
            # Exemplo: {n°evento(000036240930)}
            pattern = r"\{n°evento\((\d+)\)\}"
            
            def replace_link(match):
                numero_evento = match.group(1)
                # Link formatado conforme solicitado
                link = f'<a href="http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento=41791109&id_documento=42857388" target="_blank" style="color: blue; text-decoration: underline;">{numero_evento}</a>'
                return link
            
            return re.sub(pattern, replace_link, text)

        # Processa Intro
        texto_intro_processado = clean_html(texto_intro)
        texto_intro_processado = processar_links_evento(texto_intro_processado)

        html_intro = ""
        if texto_intro_processado:
            html_intro = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{texto_intro_processado}</p>"

        # ==============================================================================
        # 2.1 LÓGICA ESPECÍFICA: Certidão p/ CORSET ou SUAP
        # ==============================================================================
        if tipo_documento == 'certidao_corset':
            if tipo_certidao == 'aposentadoria':
                id_unidade_sei = "16095" #CORSET
                id_bloco = "288443" #CORSET
            else:
                id_unidade_sei = "12479" #SUPLIC
                
            serie_documento = "344" # Certidão


            # Prepara o texto do Status (Consta/Nada Consta)
            html_status = ""
            if texto_status:
                html_status = f"<p class='Texto_Justificado_Recuo_Primeira_Linha'>{clean_html(texto_status)}</p>"

            # Monta o Corpo do CORSET (Intro + Status)
            # Nota: O modelo 344 geralmente tem apenas "Corpo do Texto" ou seções específicas.
            # Vamos assumir que tudo vai no "Corpo do Texto" se não houver seções quebradas.
            corpo_texto = f"""
            {html_intro}
            <br>
            {html_status}
            <br>
            <p class='Texto_Centralizado'>Corregedoria Setorial da Secretaria de Estado da Educação, em Goiânia, data da assinatura eletrônica.</p>
            <br>
            <p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p>
            <p class='Texto_Centralizado'>Corregedora Setorial</p>
            <br>
            <p class='Texto_Centralizado'><b>{nome_analista}</b></p>
            <p class='Texto_Centralizado'>Assessor(a)</p>
            """

            # Payload Específico para Corset (Modelo Simplificado)
            # IMPORTANTE: Se o erro persistir, verifique no SEI quais são as seções exatas do modelo 344.
            # Muitas vezes modelos de Certidão tem apenas "Texto" ou "Corpo".
            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G",
                    "IdSerie": serie_documento,
                    "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {
                            "Nome": "Corpo do Texto", 
                            "Conteudo": corpo_texto
                        },
                        {
                            "Nome": "Rodapé",
                            "Conteudo": ""
                        }
                    ]
                }
            }

        # ==============================================================================
        # 2.2 LÓGICA ESPECÍFICA: DILIGÊNCIA p/ CORSET ou SUAP
        # ==============================================================================

        elif tipo_documento == 'diligencia_corset':
            if tipo_certidao == 'aposentadoria':
                id_unidade_sei = "06631" #SUAP
            else:
                id_unidade_sei = "12479" #SUPLIC

            serie_documento = "1125" # Diligência

            corpo_texto = f"""
            {html_intro}
            """

            # Assinatura e Rodapé (Diligência)
            data_assinatura = """
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>
            """

            nome_funcao = """
            <br><br><br>
            <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p>
            <br>
            <p class='Texto_Centralizado'><b>ANNA RITA LUDOVICO FERREIRA BROMONSCHENKEL</b></p>
            <p class='Texto_Centralizado'>Corregedora Setorial</p>
            <br>
            <p class='Texto_Centralizado'><b>{nome_analista}</b></p>
            <p class='Texto_Centralizado'>Assessor(a)</p>
            <br>
            """

            rodape = """
            <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p>
            <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p>
            <p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            # Payload Diligência
            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G",
                    "IdSerie": serie_documento,
                    "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Endereçamento-assunto", "Conteudo": "<p class='Texto_Alinhado_Esquerda'>Assunto: APOSENTADORIA</p>"},
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do Documento", "Conteudo": data_assinatura},
                        {"Nome": "Nome e cargo/função do servidor", "Conteudo": nome_funcao},
                        {"Nome": "Rodapé", "Conteudo": rodape}
                    ]
                }
            }

        # ==============================================================================
        # 2.3 LÓGICA ESPECÍFICA: DILIGÊNCIA p/ SUAP
        # ==============================================================================
        elif tipo_documento == 'diligencia':

            #id_unidade_sei = "15916"
            id_unidade_sei = id_unidade
            serie_documento = "1125" # Diligência

            # Formatação das Declarações (Links)
            html_declaracoes = ""
            LINK_CARGO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-cargos-atualizada-3.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Cargos</strong></a>'
            LINK_BENEFICIO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-de-acumulacao-de-beneficios-atualizada-4.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de (Não) Acumulação de Benefícios</strong></a>'
            LINK_REQ_APOSENTADORIA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Requerimento-de-Aposentadoria.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria</strong></a>'
            LINK_PREV_COMP = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/Declaracao-sobre-previdencia-complementar-Atualizada-2.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração sobre a Opção de que trata o § 16 do art. 40 da Constituição Federal de 1988</strong></a>'
            LINK_REQ_APOSENTADORIA_PCD = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/02/Requerimento-para-Aposentadoria-pessoa-com-deficiencia.pdf" style="color: blue; text-decoration: underline;"><strong>Declaração de Requerimento de Aposentadoria PcD</strong></a>'
            LINK_LAUDO_MEDICO = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o Grau da deficiência</strong></a>'
            LINK_LAUDO_CID_DATA = '<a target="_blank" href="https://goias.gov.br/educacao/wp-content/uploads/sites/40/2025/08/RELATORIO-MEDICO-PARA-SOLICITACAO-DE-LICENCA-MEDICA.pdf" style="color: blue; text-decoration: underline;"><strong>Laudo médico especificando o CID e data da incapacidade</strong></a>'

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

            # Corpo da Diligência
            corpo_texto = f"""
            {html_intro}
            <br>
            {html_declaracoes}
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Após, ultimadas as providências, retornem-nos para prosseguimento do feito.</p>
            """

            # Assinatura e Rodapé (Diligência)
            data_assinatura = """
            <br>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Ciente da Servidora:__________________________________________</p>
            <p class='Texto_Justificado_Recuo_Primeira_Linha'>Data:_____/_____/_____</p>
            """

            nome_funcao = """
            <br><br><br>
            <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens, em Goiânia, data da assinatura eletrônica.</p>
            <br>
            <p class='Texto_Centralizado'><b>Elisangela Silva Moreira</b></p>
            <p class='Texto_Centralizado'>Supervisora de Aposentadoria</p>
            <br>
            <p class='Texto_Centralizado'><b>Jaqueline Batista Lago</b></p>
            <p class='Texto_Centralizado'>Gerente de Direitos e Vantagens</p>
            <br>
            """

            rodape = """
            <p class='Texto_Centralizado'>Superintendência de Gestão e Desenvolvimento de Pessoas</p>
            <p class='Texto_Centralizado'>Supervisão de Aposentadoria da Gerência de Direitos e Vantagens</p>
            <p class='Texto_Centralizado'>Quinta Avenida, Quadra 71, n.º 212, Setor Leste Vila Nova CEP 74643-030 - Goiânia- GO</p>
            """

            tipo_aposentadoria_assunto = f"""
                <p class='Texto_Alinhado_Esquerda'>Assunto: {tipo_aposentadoria}</p>
            """

            # Payload Diligência
            payload = {
                "IdUnidade": str(id_unidade_sei),
                "Documento": {
                    "Interessados": [{"Nome": nome_servidor}],
                    "IdProcedimento": str(numero_processo),
                    "Tipo": "G",
                    "IdSerie": serie_documento,
                    "NivelAcesso": "0",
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
        # 2.4 LÓGICA ESPECÍFICA: DILIGÊNCIA p/ SUAP
        # ==============================================================================

        # elif tipo_documento == "oficio":

        #     if tipo_certidao == 'compulsoria':
        #         id_unidade_sei = "" #SUAP
        #     else:
        #         id_unidade_sei = "" #SUPLIC

        #     serie_documento = "1125" # Diligência

        # ==============================================================================
        # 4. ENVIO PARA API
        # ==============================================================================
        response = requests_session.post(
            f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", 
            json=payload
        )

        if response.status_code != 200:
             return {"status": "error", "message": f"Erro API SEI ({response.status_code}): {response.text}"}

        data_resp = response.json()
        
        # Verifica se o documento foi criado com sucesso
        if data_resp.get("status") == "success" or "DocumentoFormatado" in data_resp:
            
            # EXTRAÇÃO DO NÚMERO DO DOCUMENTO
            # O retorno geralmente é direto no JSON ou dentro de 'data'
            documento_gerado = data_resp.get("DocumentoFormatado")
            
            # Fallback: se não estiver na raiz, tenta buscar dentro de 'data' (depende da sua API Wrapper)
            if not documento_gerado and "data" in data_resp and isinstance(data_resp["data"], dict):
                documento_gerado = data_resp["data"].get("DocumentoFormatado")

            # ==============================================================================
            # 5. ENVIAR PROCESSO PARA O BLOCO (SE ID_BLOCO FORNECIDO)
            # ==============================================================================
            msg_bloco = ""

            if id_bloco and documento_gerado:
                try:
                    payload_bloco = {
                        "IdUnidade": str(id_unidade_sei), # Usa a mesma unidade onde o doc foi criado
                        "IdBloco": str(id_bloco),
                        "ProtocoloDocumento": str(documento_gerado)
                    }

                    response_bloco = requests_session.post(   
                        f"https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento_bloco",
                        json=payload_bloco
                    )
                    
                    if response_bloco.status_code == 200:
                        msg_bloco = " e incluído no bloco com sucesso."
                    else:
                        msg_bloco = f", mas erro ao incluir no bloco: {response_bloco.text}"
                except Exception as e_bloco:
                    msg_bloco = f", mas erro ao incluir no bloco: {str(e_bloco)}"

            return {"status": "success", "message": f"Documento {documento_gerado} criado com sucesso{msg_bloco}!"}
        else:
            return {"status": "error", "message": data_resp.get("message", "Erro desconhecido ao criar documento")}

    except Exception as e:
        print(f"Erro no service: {e}")
        return {"status": "error", "message": str(e)}