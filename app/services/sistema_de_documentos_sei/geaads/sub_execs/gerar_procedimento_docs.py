from app.config.requests import requests_session
import base64
from datetime import datetime
from flask import session
import os
import logging
import re
import unicodedata

bloco_interno = ""
bloco_assinatura = ""

def gerar_procedimento(idUnidade, vinculo_id):
    tipo_processo = "614" # Histórico Funcional
    nivel_acesso_processo = "0" # 0 - Público, 1 - Restrito, 2 - Sigiloso
    try:
        # Criar o processo rapidão
        payload_proc = {
                    "IdUnidade": idUnidade,
                    "Procedimento": {
                        "IdTipoProcedimento": tipo_processo,
                        "NumeroProtocolo": "",
                        "Especificacao": "",
                        "Assuntos": [],
                        "IdTipoPrioridade": "",
                        "Interessados": "",
                        "Observacao": "",
                        "NivelAcesso": nivel_acesso_processo,
                        "IdHipoteseLegal": ""
                    },
                    "Documentos": [],
                    "UnidadesEnvio": [idUnidade],
                    "SinManterAbertoUnidade": "S",
                    "SinEnviarEmailNotificacao": "N",
                    "DataRetornoProgramado": "",
                    "DiasRetornoProgramado": "",
                    "SinDiasUteisRetornoProgramado": "N",
                    "IdMarcador": "",
                    "TextoMarcador": "",
                    "DataControlePrazo": "",
                    "DiasControlePrazo": "",
                    "SinDiasUteisControlePrazo": "N"
                }

        resp = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/gerar_procedimento", json=payload_proc)

        if resp.status_code == 200:
            dados_consulta = resp.json()
            if dados_consulta.get("status") == "success":
                # Extrai o número da portaria do JSON de resposta
                numero_processo = dados_consulta.get("data", {}).get("ProcedimentoFormatado")

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/registrar_novo_processo",
            json={
                "vinculo_id": vinculo_id,
                "processo_api": numero_processo
            }
        )

        return  numero_processo
    
    except Exception as e:
        return {"status": "error", "message": str(e)}
    
def gerar_primeiros_docs(diretorio_posse=None, diretorio_termo=None, idUnidade=None, processo_gerado=None,
    nome_servidor=None, vinculo=None, cargo=None, cre=None, formacao_avancada=None, letra_servidor=None, cpf_servidor=None,
    lotacao=None, municipio=None, data_efetivo_exercicio=None, data_nomeacao=None, frase_efetivo_exercicio=None, frase_nomeacao=None,
    status=None, vinculo_id=None,
    assinatura_supervisora=None, cargo_supervisora=None, nome_gerente=None, cargo_gerente=None, numero_doc=None,
    num_bloco_assinatura_supvf=None, caminho_parecer=None, caminho_consolidado=None
    ):
    try:

        servidor_id = session["servidor"]["id"]

        if status == "pendente":
            # Monta a string em base 64 a partir do arquivo 
            with open(diretorio_posse, "rb") as f:
                file_content = f.read()
            base64_string = base64.b64encode(file_content).decode("utf-8")

            payload={
                "IdUnidade": "16003",
                "Documento": {
                    "Tipo": "R",
                    "IdProcedimento": processo_gerado,
                    "IdSerie": "347",
                    "NomeArvore": "",
                    "Data": datetime.now().strftime("%d/%m/%Y"),
                    "Descricao": "Documento inserido via API",
                    "NivelAcesso": 0,
                    "IdHipoteseLegal": "",
                    "Remetente": {"Nome": "PSGDP"},
                    "NomeArquivo": f"posse.pdf",
                    "Conteudo": base64_string
                }
            }

            response_posse = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

            if response_posse.status_code == 200:
                dados_consulta = response_posse.json()
                if dados_consulta.get("status") == "success":
                    # Extrai o número da portaria do JSON de resposta
                    evento_posse = dados_consulta.get("data", {}).get("DocumentoFormatado")
                    link_evento_posse = dados_consulta.get("data", {}).get("LinkAcesso")
            else:
                return {"status": "error", "message": f"Erro API SEI ({response_posse.status_code}): {response_posse.text}"}

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": processo_gerado, 
                    "evento": evento_posse,
                    "idUnidade": "16003",
                    "documento_gerado": "Termo de Posse",
                    "conteudo_documento": diretorio_posse,
                    "status": "Estágio Probatório",
                    "link_acesso": link_evento_posse,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": bloco_assinatura
                }
            )

            # Apaga o arquivo posse.pdf após enviar
            os.remove(diretorio_posse)

            ##############################################
            # Gerar Efetivo Exercício
            ##############################################
            with open(diretorio_termo, "rb") as f:
                file_content = f.read()
            base64_string = base64.b64encode(file_content).decode("utf-8")

            payload={
                "IdUnidade": "16003",
                "Documento": {
                    "Tipo": "R",
                    "IdProcedimento": processo_gerado,
                    "IdSerie": "1044",
                    "NomeArvore": "de Professor",
                    "Data": datetime.now().strftime("%d/%m/%Y"),
                    "Descricao": "Documento inserido via API",
                    "NivelAcesso": 0,
                    "IdHipoteseLegal": "",
                    "Remetente": {"Nome": "PSGDP"},
                    "NomeArquivo": f"termo_efetivo.pdf",
                    "Conteudo": base64_string
                }
            }

            response_termo = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

            if response_termo.status_code == 200:
                dados_consulta = response_termo.json()
                if dados_consulta.get("status") == "success":
                    # Extrai o número da portaria do JSON de resposta
                    evento_termo = dados_consulta.get("data", {}).get("DocumentoFormatado")
                    link_evento_termo = dados_consulta.get("data", {}).get("LinkAcesso")
            else:
                return {"status": "error", "message": f"Erro API SEI ({response_termo.status_code}): {response_termo.text}"}

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": processo_gerado, 
                    "evento": evento_termo,
                    "idUnidade": "16003",
                    "documento_gerado": "Termo de Efetivo Exercício",
                    "conteudo_documento": diretorio_termo,
                    "status": "Estágio Probatório",
                    "link_acesso": link_evento_termo,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": bloco_assinatura
                }
            )

            # Apaga o arquivo termo_efetivo.pdf após enviar
            os.remove(diretorio_termo)

            # Arquivos da pasta Z

            # =========================================================================================
            # 3. INCLUIR PARECER CONCLUSIVO E CONSOLIDAÇÃO FINAL (USANDO CAMINHOS DO BANCO DE DADOS)
            # =========================================================================================
            documentos_sucesso = 0

            # Estrutura com as definições necessárias de cada documento
            documentos_para_enviar = [
                {
                    "tipo": "Consolidado",
                    "caminho": caminho_consolidado,
                    "id_serie": "739",
                    "nome_arvore": "Final"
                },
                {
                    "tipo": "Parecer",
                    "caminho": caminho_parecer,
                    "id_serie": "13785",
                    "nome_arvore": ""
                }
            ]

            for doc_info in documentos_para_enviar:
                tipo = doc_info["tipo"]
                caminho_arquivo = doc_info["caminho"]

                if not caminho_arquivo or not os.path.exists(caminho_arquivo):
                    logging.warning(f"Arquivo de {tipo} não encontrado no caminho: {caminho_arquivo}")
                    continue

                try:
                    # Leitura direta do arquivo via caminho persistido no BD
                    with open(caminho_arquivo, "rb") as f:
                        file_content = f.read()
                    base64_string = base64.b64encode(file_content).decode("utf-8")

                    # Extrai e sanitiza o nome original do arquivo para o protocolo SEI
                    nome_arquivo_original = os.path.basename(caminho_arquivo)
                    nome_limpo = nome_arquivo_original.replace('–', '-').replace('—', '-')
                    nome_sem_acentos = ''.join(c for c in unicodedata.normalize('NFD', nome_limpo) if unicodedata.category(c) != 'Mn')
                    nome_arquivo_seguro = re.sub(r'[^a-zA-Z0-9 \.\-_]', '', nome_sem_acentos)

                    payload = {
                        "IdUnidade": "16003",
                        "Documento": {
                            "Tipo": "R",
                            "IdProcedimento": processo_gerado,
                            "IdSerie": doc_info["id_serie"],
                            "NomeArvore": doc_info["nome_arvore"],
                            "Data": datetime.now().strftime("%d/%m/%Y"),
                            "Descricao": "Documento inserido via API",
                            "NivelAcesso": 0,
                            "IdHipoteseLegal": "",
                            "Remetente": {"Nome": "PSGDP"},
                            "NomeArquivo": nome_arquivo_seguro,
                            "Conteudo": base64_string
                        }
                    }

                    response_doc = requests_session.post(
                        "https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
                        json=payload
                    )

                    if response_doc.status_code == 200:
                        dados_doc = response_doc.json()
                        if dados_doc.get("status") == "success":
                            documentos_sucesso += 1
                            evento_doc = dados_doc.get("data", {}).get("DocumentoFormatado")
                            link_doc = dados_doc.get("data", {}).get("LinkAcesso")

                            # Registrar no log do processo
                            requests_session.post(
                                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                                json={
                                    "servidor_id": servidor_id,
                                    "process_number": processo_gerado,
                                    "evento": evento_doc,
                                    "idUnidade": "16003",
                                    "documento_gerado": f"Termo de {tipo}",
                                    "conteudo_documento": caminho_arquivo,
                                    "status": "Estágio Probatório",
                                    "link_acesso": link_doc,
                                    "bloco_interno": bloco_interno,
                                    "bloco_assinatura": bloco_assinatura
                                }
                            )
                        else:
                            logging.error(f"Erro da API SEI ao enviar {tipo} ({nome_servidor}): {dados_doc.get('message')}")
                    else:
                        logging.error(f"HTTP Error {response_doc.status_code} ao enviar {tipo}: {response_doc.text}")

                except Exception as e:
                    logging.error(f"Exceção ao processar arquivo de {tipo} para {nome_servidor}: {str(e)}")

            # Atualiza o status caso ambos os documentos tenham sido enviados com sucesso
            if documentos_sucesso == 2:
                requests_session.post(
                    f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_status_processos",
                    json={
                        "vinculo_id": vinculo_id,
                        "novo_status": "processo_geaads"
                    }
                )
                logging.info(f"Status atualizado para 'processo_geaads': {nome_servidor}")
            else:
                logging.warning(f"Status NÃO atualizado para {nome_servidor}. Apenas {documentos_sucesso}/2 documentos processados.")

            # # antigo
            # # 3. INCLUIR PARECER CONCLUSIVO E CONSOLIDAÇÃO FINAL
            # # 
            # # Substituir por tipos_documento - vinculo - nome (match por vínculo)
            # if vinculo and cre:
            #     # Inicializamos um contador para rastrear sucessos
            #     documentos_sucesso = 0
                
            #     # Deixamos apenas os 2 tipos principais para o loop rodar apenas 2 vezes
            #     tipos_documentos = ["Consolidado", "Parecer"]
                
            #     try:
            #         # diretorio_pareceres = r"Z:\SUPGDP\GEADE\Estágio Probatório - 2023 a 2027\Pareceres Conclusivos - agosto 2026"
            #         # pasta_cre = _encontrar_pasta_cre(diretorio_pareceres, cre)
                    
            #         # if pasta_cre:
            #         #     arquivos = os.listdir(pasta_cre)
                        
            #         pasta_vinculo = rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Documentos SEI\geaads\pareceres\{vinculo_id}"
                    
            #         if os.path.exists(pasta_vinculo):
            #             arquivos = os.listdir(pasta_vinculo)

            #             for tipo in tipos_documentos:
            #                 arquivo_encontrado = None
            #                 str_vinculo = str(vinculo).replace('.0', '').strip()

            #                 for arquivo in arquivos:
            #                     arq_upper = arquivo.upper()
                                
            #                     # Lógica flexível: Se o tipo procurado for "Consolidado", aceita as duas variações no nome do arquivo
            #                     if tipo == "Consolidado":
            #                         if ("CONSOLIDADO" in arq_upper or "CONSOLIDAÇÃO" in arq_upper or "CONSOLIDACAO" in arq_upper) and str_vinculo in arquivo:
            #                             arquivo_encontrado = arquivo
            #                             break
            #                     # Para o Parecer, segue a regra normal
            #                     else:
            #                         if tipo.upper() in arq_upper and str_vinculo in arquivo:
            #                             arquivo_encontrado = arquivo
            #                             break
                            
            #                 if arquivo_encontrado:
            #                     # caminho_arquivo = os.path.join(pasta_cre, arquivo_encontrado)
            #                     caminho_arquivo = os.path.join(pasta_vinculo, arquivo_encontrado)
            #                     with open(caminho_arquivo, "rb") as f:
            #                         file_content = f.read()
            #                     base64_string = base64.b64encode(file_content).decode("utf-8")

            #                     # =========================================================================================
            #                     # SANITIZAÇÃO DO NOME DO ARQUIVO PARA O SEI
            #                     # Troca travessões por hifens normais, remove acentos e caracteres especiais indesejados
            #                     # =========================================================================================
            #                     nome_limpo = arquivo_encontrado.replace('–', '-').replace('—', '-')
            #                     nome_sem_acentos = ''.join(c for c in unicodedata.normalize('NFD', nome_limpo) if unicodedata.category(c) != 'Mn')
            #                     nome_arquivo_seguro = re.sub(r'[^a-zA-Z0-9 \.\-_]', '', nome_sem_acentos)
                                
            #                     id_serie = "739" if tipo == "Consolidado" else "13785"
            #                     nome_arvore = "Final" if tipo == "Consolidado" else ""
                                
            #                     payload = {
            #                         "IdUnidade": "16003",
            #                         "Documento": {
            #                             "Tipo": "R",
            #                             "IdProcedimento": processo_gerado,
            #                             "IdSerie": id_serie,
            #                             "NomeArvore": nome_arvore,
            #                             "Data": datetime.now().strftime("%d/%m/%Y"),
            #                             "Descricao": "Documento inserido via API",
            #                             "NivelAcesso": 0,
            #                             "IdHipoteseLegal": "",
            #                             "Remetente": {"Nome": "PSGDP"},
            #                             "NomeArquivo": nome_arquivo_seguro,  # <--- Passando o nome sanitizado aqui
            #                             "Conteudo": base64_string
            #                         }
            #                     }
                                
            #                     response_doc = requests_session.post(
            #                         f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
            #                         json=payload
            #                     )
                                
            #                     if response_doc.status_code == 200:
            #                         dados_doc = response_doc.json()
            #                         if dados_doc.get("status") == "success":
            #                             documentos_sucesso += 1
                                        
            #                             evento_doc = dados_doc.get("data", {}).get("DocumentoFormatado")
            #                             link_doc = dados_doc.get("data", {}).get("LinkAcesso")
                                        
            #                             requests_session.post(
            #                                 f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
            #                                 json={
            #                                     "servidor_id": servidor_id,
            #                                     "process_number": processo_gerado,
            #                                     "evento": evento_doc,
            #                                     "idUnidade": "16003",
            #                                     "documento_gerado": f"Termo de {tipo}",
            #                                     "conteudo_documento": caminho_arquivo,
            #                                     "status": "Estágio Probatório",
            #                                     "link_acesso": link_doc,
            #                                     "bloco_interno": bloco_interno,
            #                                     "bloco_assinatura": bloco_assinatura
            #                                 }
            #                             )
            #                     else:
            #                         logging.error(f"Erro ao enviar {tipo}: {response_doc.text}")
            #                 else:
            #                     logging.warning(f"{tipo} não encontrado para o servidor {nome_servidor}")
                    
            #         # Como padronizamos para apenas 2 tipos (Consolidado e Parecer), a checagem exata fica confiável:
            #         if documentos_sucesso == 2:
            #             requests_session.post(
            #                 f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_status_processos",
            #                 json={
            #                     "vinculo_id": vinculo_id,
            #                     "novo_status": "processo_geaads"
            #                 }
            #             )
            #             logging.info(f"Status atualizado para processo_geaads: {nome_servidor}")
            #         else:
            #             logging.warning(f"Status NÃO atualizado. Apenas {documentos_sucesso}/2 documentos processados para {nome_servidor}")

            #     except Exception as e:
            #         logging.error(f"Erro ao processar pareceres: {e}")

        elif status == "numero_portaria":
            ##############################################
            # Informação Funcional 86751921
            ##############################################

            if cargo == "Professor - III":
                cargo = "Professor Classe III"
                cargo_referencia = "Professor Classe III, Nível A"
            elif cargo == "Professor - IV":
                cargo = "Professor Classe IV"
                cargo_referencia = f"Professor Classe IV, Nível {letra_servidor}"

            # =========================================================
            # 3. TABELA DE DADOS DO SERVIDOR
            # =========================================================
            html_dados_servidor = f"""
            <table class="infra-editor_table infra-doc-tabela" style="width: 100%; border-collapse: collapse; font-family: Arial, Helvetica, sans-serif; font-size: 12px; color: #000000; border: 1px solid #bfbfbf;">
                <tbody>
                    <tr>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Processo:</td>
                        <td colspan="11" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{processo_gerado}</td>
                    </tr>
                    <tr>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Nome:</td>
                        <td colspan="7" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{nome_servidor}</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">CPF:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{cpf_servidor}</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Vínculo:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{vinculo}</td>
                    </tr>
                    <tr>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Cargo:</td>
                        <td colspan="7" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{cargo_referencia}</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Quadro:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Permanente</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Data:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{data_efetivo_exercicio}</td>
                    </tr>
                    <tr>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">CRE:</td>
                        <td colspan="7" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{cre}</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Município:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{municipio}</td>
                        <td colspan="1" style="background-color: #f2f2f2; font-weight: bold; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">Lotação:</td>
                        <td colspan="1" style="padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Justificado">{lotacao}</td>
                    </tr>
                </tbody>
            </table>
            <br>
            """

            # =========================================================
            # 4. HISTÓRICO FUNCIONAL
            # =========================================================
            style_base = "padding: 6px 8px; border: 1px solid #bfbfbf;"
            style_centro = f"{style_base} text-align: center;"
            style_justificado = f"{style_base} text-align: justify;"

            # Linha 1: Nomeação
            linhas_historico = f"""
            <tr>
                <td style="{style_centro}" class="Tabela_Texto_Centralizado">{cargo}</td>
                <td style="{style_justificado}" class="Tabela_Texto_Justificado">
                    Nomeado para exercer, em caráter efetivo, o cargo de {cargo}, da Secretaria de Estado da Educação, {frase_nomeacao}
                </td>
                <td style="{style_centro}" class="Tabela_Texto_Centralizado">{data_nomeacao}</td>
            </tr>
            """

            # Linha 2: Efetivo Exercício
            linhas_historico += f"""
            <tr>
                <td style="{style_centro}" class="Tabela_Texto_Centralizado">{cargo}</td>
                <td style="{style_justificado}" class="Tabela_Texto_Justificado">
                    Entrou em efetivo exercício no cargo de {cargo}, Nível {letra_servidor}, conforme Termo de Efetivo Exercício nº {numero_doc}, {frase_efetivo_exercicio}
                </td>
                <td style="{style_centro}" class="Tabela_Texto_Centralizado">{data_efetivo_exercicio}</td>
            </tr>
            """

            # Linha 3: Formação Avançada (Condicional)
            if isinstance(formacao_avancada, dict) and formacao_avancada.get("possui"):
                percentual = formacao_avancada.get("percentual")
                data_ini_f = formacao_avancada.get("data_inicio") or "---"
                linhas_historico += f"""
                <tr>
                    <td style="{style_centro}" class="Tabela_Texto_Centralizado">{cargo}</td>
                    <td style="{style_justificado}" class="Tabela_Texto_Justificado">
                        Concede Gratificação de Formação Avançada, à razão de {percentual}%, conforme Processo nº {processo_gerado}.
                    </td>
                    <td style="{style_centro}" class="Tabela_Texto_Centralizado">{data_ini_f}</td>
                </tr>
                """

            # Montagem final da Tabela de Histórico padronizada
            html_historico = f"""
            <p class="Texto_Centralizado_Maiusculas">HISTÓRICO FUNCIONAL</p>
            <table class="infra-editor_table infra-doc-tabela" style="width: 100%; border-collapse: collapse; font-family: Arial, Helvetica, sans-serif; font-size: 12px; color: #000000; border: 1px solid #bfbfbf;">
                <thead>
                    <tr style="background-color: #f2f2f2;">
                        <th style="width: 15%; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Centralizado">CARGOS</th>
                        <th style="width: 75%; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Centralizado">ATOS</th>
                        <th style="width: 10%; padding: 6px 8px; border: 1px solid #bfbfbf;" class="Tabela_Texto_Centralizado">A PARTIR</th>
                    </tr>
                </thead>
                <tbody>
                    {linhas_historico}
                </tbody>
            </table>
            """

            # =========================================================
            # 8. ASSINATURAS
            # =========================================================
            html_assinaturas = f"""
                <p class="Texto_Centralizado"">
                    {assinatura_supervisora}<br>
                    {cargo_supervisora}
                </p>
                <br>
                <p class="Texto_Centralizado"">
                    {nome_gerente}<br>
                    {cargo_gerente}
                </p>
                <br>
            """

            # =========================================================
            # COMBINA TUDO
            # =========================================================
            corpo_texto = html_dados_servidor + html_historico
            corpo_texto = corpo_texto.replace('\n', '').strip()

            # =========================================================
            # Enviar Processo pra SUPVF
            # =========================================================

            payload_enviar = {
                "IdUnidade": "16003",
                "ProtocoloProcedimento": processo_gerado,
                "UnidadesDestino": ["12482"], # Deve ser uma lista
                "SinManterAbertoUnidade": "S",
                "SinRemoverAnotacao": "N",
                "SinEnviarEmailNotificacao": "N",
                "DataRetornoProgramado": "",
                "DiasRetornoProgramado": "",
                "SinDiasUteisRetornoProgramado": "N",
                "SinReabrir": "N"
            }

            response_info_func = requests_session.post(
                f"https://sgdp.educacao.go.gov.br/api/sei_api/enviar_processo",
                json=payload_enviar
            )

            # Payload
            payload = {
                "IdUnidade": "12482",
                "Documento": {
                    "IdProcedimento": processo_gerado,
                    "Tipo": "G",
                    "IdSerie": 868,
                    "Descricao": "Informação Funcional",
                    "NivelAcesso": "0",
                    "ConteudoSecoes": [
                        {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        {"Nome": "Data do documento", "Conteudo": ""},
                        {"Nome": "Rodapé", "Conteudo": html_assinaturas}
                    ]
                }
            }

            response_info_func = requests_session.post(
                f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
                json=payload
            )

            if response_info_func.status_code == 200:
                dados_consulta = response_info_func.json()
                if dados_consulta.get("status") == "success":
                    evento_termo = dados_consulta.get("data", {}).get("DocumentoFormatado")
                    link_evento_termo = dados_consulta.get("data", {}).get("LinkAcesso")

            elif response_info_func.status_code == 502:
                # Se deu bad gateway tenta o procedimento novamente
                response_info_func = requests_session.post(
                    f"https://sgdp.educacao.go.gov.br/api/sei_api/enviar_processo",
                    json=payload_enviar
                )   
                response_info_func = requests_session.post(
                    f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
                    json=payload
                )

            else:
                return {"status": "error", "message": f"Erro API SEI ({response_info_func.status_code}): {response_info_func.text}"}

            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
                json={
                    "servidor_id": servidor_id,
                    "process_number": processo_gerado,
                    "evento": evento_termo,
                    "idUnidade": "12482",
                    "documento_gerado": "Informação Funcional",
                    "conteudo_documento": diretorio_termo,
                    "status": "Estágio Probatório",
                    "link_acesso": link_evento_termo,
                    "bloco_interno": bloco_interno,
                    "bloco_assinatura": num_bloco_assinatura_supvf
                }
            )

            # Enviar p/ bloco de assinatura Despacho
            payload_bloco_assinatura = {
                "IdUnidade": "12482",
                "IdBloco": num_bloco_assinatura_supvf,
                "ProtocoloDocumento": evento_termo
            }

            response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura)


            # Log no banco
            requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_status_processos",
                json={
                    "vinculo_id": vinculo_id,
                    "novo_status": "doc_supvf"
                }
            )

        return {
            "status": "success",
            "processo": processo_gerado,
            "message": "Processo e documentos processados com sucesso."
        }
    
    except Exception as e:
        return {"status": "error", "message": str(e)}
    
def _remover_acentos(texto):
    """Remove acentos e caracteres especiais de uma string."""
    if not texto:
        return ""
    return "".join(c for c in unicodedata.normalize('NFD', texto)
                   if unicodedata.category(c) != 'Mn').upper()

# def _encontrar_pasta_cre(diretorio_base, nome_cre):
#     try:
#         if not os.path.exists(diretorio_base):
#             logging.error(f"Diretório base não encontrado: {diretorio_base}")
#             return None

#         # 1. Mapeamento de Exceções (Abreviações do Banco -> Nome na Pasta)
#         # Adicione aqui novos casos conforme surgirem
#         excecoes = {
#             "SÃO M. ARAGUAIA": "SAO MIGUEL DO ARAGUAIA",
#             "SÃO L. M. BELOS": "SAO LUIS DE MONTES BELOS",
#             "M. BELOS": "MONTES BELOS",
#             "AP. DE GOIÂNIA": "APARECIDA DE GOIANIA",
#             "PIRACANJUBA": "PIRACANJUBA"
#         }

#         nome_original_upper = nome_cre.strip().upper()
        
#         # Limpeza inicial do prefixo
#         nome_limpo = nome_original_upper.replace("CRE-", "").replace("CRE ", "").strip()

#         # Verifica se o nome limpo está nas exceções
#         if nome_limpo in excecoes:
#             nome_busca = _remover_acentos(excecoes[nome_limpo])
#         else:
#             nome_busca = _remover_acentos(nome_limpo)

#         logging.info(f"Buscando CRE: '{nome_cre}' -> Alvo: '{nome_busca}'")

#         pastas = [d for d in os.listdir(diretorio_base) if os.path.isdir(os.path.join(diretorio_base, d))]
        
#         # 2. Tentativa 1: Match exato (após normalização)
#         for pasta in pastas:
#             pasta_norm = _remover_acentos(pasta).replace("CRE ", "").strip()
#             if nome_busca == pasta_norm:
#                 logging.info(f"Match exato encontrado: {pasta}")
#                 return os.path.join(diretorio_base, pasta)

#         # 3. Tentativa 2: Match de contenção (mais rigoroso)
#         # Verifica se o nome da busca está contido na pasta ou vice-versa
#         for pasta in pastas:
#             pasta_norm = _remover_acentos(pasta)
#             if nome_busca in pasta_norm or pasta_norm in nome_busca:
#                 # Evita match genérico de "SÃO" pegando a pasta errada
#                 if "SAO" in nome_busca and len(nome_busca.split()) < 2:
#                      continue # Pula se for apenas "SÃO" para evitar erro
                
#                 logging.info(f"Match por contenção encontrado: {pasta}")
#                 return os.path.join(diretorio_base, pasta)

#         logging.warning(f"Nenhuma pasta encontrada para CRE: '{nome_cre}'")
#         return None

#     except Exception as e:
#         logging.error(f"Erro ao buscar pasta CRE: {e}")
#         return None

def _limpar_nome_cre(texto):
    """
    Remove acentos, padroniza para maiúsculo e tira prefixos genéricos 'CRE'
    """
    if not texto: return ""
    # Remove acentos
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    texto = texto.upper().strip()
    
    # Remove "CRE-" ou "CRE " apenas no início da string
    texto = re.sub(r'^CRE[- ]+', '', texto).strip()
    return texto

def _remover_sufixo_goias(texto):
    """
    Remove os sufixos ' DE GOIAS' para padronizar a comparação da cidade raiz
    """
    return re.sub(r'\s+DE\s+GOIAS$', '', texto).strip()

def _encontrar_pasta_cre(diretorio_base, nome_cre):
    try:
        if not os.path.exists(diretorio_base):
            logging.error(f"Diretório base não encontrado: {diretorio_base}")
            return None

        # 1. Normalização e Mapeamento de Exceções
        nome_limpo = _limpar_nome_cre(nome_cre)
        
        # Mapeamento do nome limpo (sem acentos) do banco para o nome limpo esperado da pasta
        excecoes = {
            "SAO M. ARAGUAIA": "SAO MIGUEL DO ARAGUAIA",
            "SAO L. M. BELOS": "SAO LUIZ DE MONTES BELOS",
            "M. BELOS": "MONTES BELOS",
            "AP. DE GOIANIA": "APARECIDA DE GOIANIA",
            "PIRACANJUBA": "PIRACANJUBA",
            "PALMEIRAS": "PALMEIRAS DE GOIAS",
            "PLANALTINA": "PLANALTINA DE GOIAS"
        }

        nome_busca = excecoes.get(nome_limpo, nome_limpo)
        
        # Cria uma versão curta da busca ignorando "DE GOIAS"
        nome_busca_raiz = _remover_sufixo_goias(nome_busca)

        logging.info(f"Buscando CRE: '{nome_cre}' -> Alvo: '{nome_busca}' (Raiz: '{nome_busca_raiz}')")

        pastas = [d for d in os.listdir(diretorio_base) if os.path.isdir(os.path.join(diretorio_base, d))]
        
        # =========================================================================
        # TENTATIVA 1: Match Exato (Mais seguro)
        # =========================================================================
        for pasta in pastas:
            pasta_norm = _limpar_nome_cre(pasta)
            if nome_busca == pasta_norm:
                logging.info(f"Match exato encontrado: {pasta}")
                return os.path.join(diretorio_base, pasta)

        # =========================================================================
        # TENTATIVA 2: Match pela Raiz (Ignorando "DE GOIÁS")
        # Resolve: "CRE-SANTA HELENA" vs "CRE Santa Helena de Goiás"
        # =========================================================================
        for pasta in pastas:
            pasta_norm = _limpar_nome_cre(pasta)
            pasta_raiz = _remover_sufixo_goias(pasta_norm)
            
            if nome_busca_raiz == pasta_raiz:
                logging.info(f"Match pela raiz (ignorando sufixos) encontrado: {pasta}")
                return os.path.join(diretorio_base, pasta)

        # =========================================================================
        # TENTATIVA 3: Match Seguro de Substring (Startswith)
        # Ao invés de `in`, usamos `startswith` para evitar que "GOIAS" dê match 
        # acidental dentro da pasta "AGUAS LINDAS DE GOIAS"
        # =========================================================================
        for pasta in pastas:
            pasta_norm = _limpar_nome_cre(pasta)
            pasta_raiz = _remover_sufixo_goias(pasta_norm)
            
            if pasta_raiz.startswith(nome_busca_raiz) or nome_busca_raiz.startswith(pasta_raiz):
                # Trava de segurança extra para evitar matches com palavras muito curtas
                if len(nome_busca_raiz) > 3 and nome_busca_raiz not in ["SAO", "CRE", "DE"]:
                    logging.info(f"Match parcial seguro encontrado: {pasta}")
                    return os.path.join(diretorio_base, pasta)

        logging.warning(f"Nenhuma pasta encontrada para CRE: '{nome_cre}'")
        return None

    except Exception as e:
        logging.error(f"Erro ao buscar pasta CRE: {e}")
        return None
    
def gerar_portaria_despacho(processo_gerado, nome_servidor=None, cpf_servidor=None, vinculo_id=None, numero_portaria=None, cre=None,
        assinatura_secretaria=None,
        cargo_secretaria=None,
        assinatura_gerente_geaads=None,
        cargo_gerente_geaads=None,
        nome_superintendente_sgdp=None,
        cargo_superintendente_sgdp=None,
        num_bloco_assinatura_geaads_sgdp=None,
        num_bloco_assinatura_geaads_gab=None,
        num_bloco_interno_geaads=None
    ):

    hoje = datetime.now()
    meses_pt = [
        "janeiro", "fevereiro", "março", "abril", "maio", "junho",
        "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
    ]
    data_formatada = f"{hoje.day} de {meses_pt[hoje.month - 1]} de {hoje.year}"

    # 1. Limpa o CPF deixando apenas dígitos
    cpf_limpo = re.sub(r'\D', '', cpf_servidor) if cpf_servidor else ""

    # 2. Aplica a máscara se o CPF tiver o tamanho correto (11 dígitos)
    if len(cpf_limpo) == 11:
        # Formato: ***.391.351-**
        # cpf_limpo[3:6] -> 391
        # cpf_limpo[6:9] -> 351
        cpf_mascarado = f"***.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-**"
    else:
        # Caso o CPF seja inválido ou menor que 11 dígitos
        cpf_mascarado = "---.---.------" if cpf_limpo else "----"

    ementa_texto = f"""
        <p class="Texto_Alinhado_Direita">Homologar o Parecer Conclusivo da Comissão de Avaliação Especial de Desempenho do(a) Professor(a).
        <br>
    """

    preambulo_texto = f"""<p class="Texto_Justificado_Recuo_Primeira_Linha">A SECRETÁRIA DE ESTADO DA EDUCAÇÃO, no uso de suas atribuições legais, e nos termos do art. 33 da Lei nº 13.909, de 25 de setembro de 2001 e no art. 18 do Decreto Estadual nº 9.396, de 05 de fevereiro de 2019, que regulamenta a avalição especial de desempenho do professor em estágio probatório, do quadro do Magistério Público Estadual e ainda o que consta no Processo SEI nº {processo_gerado}, especialmente o Parecer Conclusivo da Comissão de Avaliação Especial de Desempenho, 
    <br>
    <br>
    <p class="Texto_Justificado_Recuo_Primeira_Linha"><b>RESOLVE,</b>
    <br>
    <br>
    """

    corpo_texto = f"""
        <p class="Texto_Justificado_Recuo_Primeira_Linha">Art. 1º <b>HOMOLOGAR,</b> nos termos do art. 18, incisos I e II, do Decreto Estadual nº 9.396, de 05 de fevereiro de 2019, o Parecer Conclusivo da Comissão de Avaliação Especial de Desempenho do(a) Professor(a) referente ao(à) servidor(a) {nome_servidor}, inscrito(a) no <b>CPF n° {cpf_mascarado}</b>, em razão da manifestação da Comissão de Avaliação Especial de Desempenho do Professor pela confirmação no cargo de Professor III, do Quadro Permanente do Magistério Público Estadual, por ter sido considerado(a) <b> apto(a):</b> durante a avaliação e no término do estágio probatório.
        <br>
        <br>
        <p class="Texto_Justificado_Recuo_Primeira_Linha">Art. 2º <b>DETERMINAR</b> a publicação do ato de confirmação no cargo de Professor III, no endereço eletrônico da instituição, nos temos do art. 22, inciso VII, do Decreto Estadual nº 9.396, de 05 de fevereiro de 2019.
        <br>
        <br>
        <p class="Texto_Justificado_Recuo_Primeira_Linha">Art. 3º Esta Portaria entra em vigor na data da assinatura.
        <br><br>
    """

    # Fallback caso o modal falhe ou não seja usado
    # nome_titular = '<p class="Texto_Centralizado">HELENA DA COSTA BEZERRA<br>Secretária de Estado da Educação</p><br>'
    nome_titular = f'<p class="Texto_Centralizado">{assinatura_secretaria}<br>{cargo_secretaria}</p><br>'

    texto_geral = f"""{ementa_texto}+{preambulo_texto}+{corpo_texto}+{nome_titular}"""

    payload = {
        "IdUnidade": "16003",
        "Documento": {
            "Numero": numero_portaria,
            "Interessados": [{"Nome": nome_servidor}],
            "IdProcedimento": str(processo_gerado),
            "Tipo": "G", 
            "IdSerie": "3",
            "NivelAcesso": "0",
            "ConteudoSecoes": [
                {"Nome": "ementa", "Conteudo": ementa_texto},
                {"Nome": "Preâmbulo", "Conteudo": preambulo_texto}, 
                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                {"Nome": "Nome do titular", "Conteudo": nome_titular}
            ]
        }
    }
    
    response_info_func = requests_session.post(
        f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
        json=payload
    )

    if response_info_func.status_code == 200:
        dados_consulta = response_info_func.json()
        if dados_consulta.get("status") == "success":
            evento_portaria = dados_consulta.get("data", {}).get("DocumentoFormatado")
            link_evento_portaria = dados_consulta.get("data", {}).get("LinkAcesso")
    else:
        return {"status": "error", "message": f"Erro API SEI ({response_info_func.status_code}): {response_info_func.text}"}

    servidor_id = session["servidor"]["id"]

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
        json={
            "servidor_id": servidor_id,
            "process_number": processo_gerado,
            "evento": evento_portaria,
            "idUnidade": "16003",
            "documento_gerado": "Portaria",
            "conteudo_documento": texto_geral,
            "status": "Estágio Probatório",
            "link_acesso": link_evento_portaria,
            "bloco_interno": "",
            "bloco_assinatura": "375158"
        }
    )

    # Enviar p/ bloco de assinatura Despacho
    payload_bloco_assinatura = {
        "IdUnidade": "16003",
        "IdBloco": "375158",
        "ProtocoloDocumento": evento_portaria
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura)

    # Gerar Ofício

    assunto_despacho = """
        <br>
        <p class='Texto_Alinhado_Esquerda'><b>Assunto: Portaria</b>
    """

    # 1. Cria a tag HTML do link usando os dados reais que a API do SEI acabou de retornar
    link_portaria_html = f'<a href="{link_evento_portaria}" target="_blank" style="color: blue; text-decoration: underline;">{evento_portaria}</a>'

    # =================================================================
    # Tratamento do nome da CRE
    # =================================================================
    cre_formatada = ""
    if cre:
        # Remove "CRE-" do início e espaços em branco nas pontas
        cre_limpa = cre.replace("CRE-", "").strip()
        
        # Lista de palavras que devem permanecer minúsculas no meio do nome
        preposicoes = ["de", "da", "do", "das", "dos", "e"]
        
        palavras = []
        for i, palavra in enumerate(cre_limpa.split()):
            palavra_lower = palavra.lower()
            # Se for preposição e não for a primeira palavra, fica minúscula
            if i > 0 and palavra_lower in preposicoes:
                palavras.append(palavra_lower)
            else:
                # Caso contrário, primeira letra maiúscula (Ex: GOIÂNIA -> Goiânia)
                palavras.append(palavra.capitalize())
                
        cre_formatada = " ".join(palavras)
    else:
        cre_formatada = "Não informada"

    # 2. Injeta a tag diretamente no texto (SEI nº <b>{link_portaria_html}</b>)
    corpo_texto_despacho = f"""
        <p class='Texto_Justificado_Recuo_Primeira_Linha'>Encaminhamos a Portaria nº {numero_portaria}, de {data_formatada} (SEI nº <b>{link_portaria_html}</b>), na qual <b>HOMOLOGA</b> o Parecer Conclusivo da Comissão de Avaliação Especial de Desempenho do(a) Professor(a) referente ao(à) servidor(a) <b>{nome_servidor}</b>, inscrito(a) no <b>CPF n° {cpf_mascarado}</b>, por ter sido considerado(a) <b>apto(a):</b> durante a avaliação e no término do estágio probatório.
        <br>
        <br>
        <p class='Texto_Justificado_Recuo_Primeira_Linha'>Ante o exposto, encaminhem-se os autos, simultaneamente, à Supervisão de Cadastro Ativo e Inativo - SUCA para promover os devidos assentamentos no dossiê do servidor(a), e à Coordenação Regional de Educação de <b>{cre_formatada}</b>, para dar conhecimento ao interessado(a) acerca da publicação do ato de confirmação no cargo de Professor(a) III, no endereço eletrônico da instituição, nos temos do art. 22, inciso VII, do Decreto Estadual nº 9.396, de 05 de fevereiro de 2019.
        <br>
    """

    data_doc = """
    <br>
        <p class='Texto_Justificado_Recuo_Primeira_Linha'>Goiânia, data da assinatura eletrônica.</p>
    <br>
    """

    cargo_func = f"""
        <p class="Texto_Centralizado"">
            {assinatura_gerente_geaads}<br>
            {cargo_gerente_geaads}
        </p>
        <br>
        <p class="Texto_Centralizado"">
            {nome_superintendente_sgdp}<br>
            {cargo_superintendente_sgdp}
        </p>
        <br>
    """

    texto_geral_despacho = f"""{assunto_despacho}+{corpo_texto_despacho}+{data_doc}+{cargo_func}"""

    payload_despacho = {
        "IdUnidade": "16003",
        "Documento": {
            "Interessados": [{"Nome": "SECRETARIA DE ESTADO DA EDUCAÇÃO"}],
            "IdProcedimento": str(processo_gerado),
            "Tipo": "G", "IdSerie": "291", "NivelAcesso": "0",
            "ConteudoSecoes": [
                {"Nome": "Endereçamento-assunto", "Conteudo": assunto_despacho},
                {"Nome": "Corpo do Texto", "Conteudo": corpo_texto_despacho},
                {"Nome": "Data do Documento", "Conteudo": data_doc},
                {"Nome": "Nome e cargo/função do servidor", "Conteudo": cargo_func}
            ]
        }
    }

    response_info_despacho = requests_session.post(
        f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento",
        json=payload_despacho
    )

    if response_info_despacho.status_code == 200:
        dados_consulta = response_info_despacho.json()
        if dados_consulta.get("status") == "success":
            evento_despacho = dados_consulta.get("data", {}).get("DocumentoFormatado")
            link_evento_despacho = dados_consulta.get("data", {}).get("LinkAcesso")
    else:
        return {"status": "error", "message": f"Erro API SEI ({response_info_despacho.status_code}): {response_info_despacho.text}"}

    servidor_id = session["servidor"]["id"]

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/atualizar_log_processo",
        json={
            "servidor_id": servidor_id,
            "process_number": processo_gerado,
            "evento": evento_despacho,
            "idUnidade": "16003",
            "documento_gerado": "Despacho",
            "conteudo_documento": texto_geral_despacho,
            "status": "Estágio Probatório",
            "link_acesso": link_evento_despacho,
            "bloco_interno": "1901558",
            "bloco_assinatura": "392467"
        }
    )

    # Enviar p/ bloco de assinatura Despacho
    payload_bloco_assinatura = {
        "IdUnidade": "16003",
        "IdBloco": num_bloco_assinatura_geaads_sgdp,
        "ProtocoloDocumento": evento_despacho
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura)

    # Enviar p/ bloco de assinatura Despacho da Leya
    payload_bloco_assinatura_leya = {
        "IdUnidade": "16003",
        "IdBloco": num_bloco_assinatura_geaads_gab,
        "ProtocoloDocumento": evento_despacho
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento_bloco", json=payload_bloco_assinatura_leya)

    # Enviar p/ bloco Interno
    payload_bloco_interno = {
        "IdUnidade": "16003",
        "IdBloco": num_bloco_interno_geaads,
        "ProtocoloProcedimento": processo_gerado
    }

    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_processo_bloco", json=payload_bloco_interno)

    # Log no banco
    requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_status_processos",
        json={
            "vinculo_id": vinculo_id,
            "novo_status": "enviar_pasta_z"
        }
    )