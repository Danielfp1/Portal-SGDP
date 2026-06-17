import os
import sys
import logging
from datetime import datetime, date
import time

# Imports do Flask e Banco de Dados
from app.config.db import db
from app.models.base.ProcessosSEI import ProcessosSEI
from app.utils.db_utils import set_ultima_atualizacao
from app.config.requests import requests_session

# Imports locais
from app.utils.selenium_utils import *
from app.utils.sei_utils import *

def enriquecer_processo_individual(p, id_unidade_sei):
    """
    Função auxiliar para processar UM processo de forma isolada.
    """
    numero_processo = p.get('processo')

    # Inicializa campos padrão
    p['data_autuacao_sei'] = None
    p['ultimo_andamento_data'] = None
    p['ultimo_andamento_unidade'] = None
    p['unidade_atual_sei'] = None  # <--- NOVO CAMPO: Onde o processo está segundo a API

    interessado_atual = p.get('interessados')
    precisa_buscar_interessados = interessado_atual is None or str(interessado_atual).strip() == ""

    if numero_processo and id_unidade_sei:
        try:
            protocolo_limpo = numero_processo.replace(".", "").replace("-", "").replace("/", "").strip()

            payload_sei = {
                "IdUnidade": id_unidade_sei,
                "ProtocoloProcedimento": protocolo_limpo,
                "SinRetornarAssuntos": "",
                "SinRetornarInteressados": "S",
                "SinRetornarObservacoes": "S",
                "SinRetornarAndamentoGeracao": "S", 
                "SinRetornarAndamentoConclusao": "",
                "SinRetornarUltimoAndamento": "S",
                "SinRetornarUnidadesProcedimentoAberto": "S",
                "SinRetornarProcedimentosRelacionados": "",
                "SinRetornarProcedimentosAnexados": ""
            }

            # Use the shared requests_session (already has JWT from Flask login context)
            resp_sei = requests_session.post(
                "https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento", 
                json=payload_sei,
                timeout=10
            )

            if resp_sei.ok:
                data_api = resp_sei.json()
                
                if data_api.get("status") == "success":
                    dados = data_api.get("data", {})
                    dados_proc = dados.get("Procedimento", dados) if isinstance(dados, dict) else {}
                    
                    # 1. DATA DE AUTUAÇÃO E UNIDADE ATUAL (AndamentoGeracao)
                    andamento_geracao = dados.get("AndamentoGeracao")
                    if andamento_geracao and isinstance(andamento_geracao, dict):
                        data_hora_full = andamento_geracao.get("DataHora")
                        if data_hora_full:
                            p['data_autuacao_sei'] = data_hora_full.split(' ')[0]
                        
                        # # --- CAPTURA A UNIDADE ONDE O PROCESSO ESTÁ ---
                        # unidade_obj = andamento_geracao.get("Unidade")
                        # if unidade_obj and isinstance(unidade_obj, dict):
                        #     p['unidade_atual_sei'] = unidade_obj.get("Sigla") # Ex: SEDUC/SGDP-15916

                    # UNIDADE ATUAL DO PROCESSO
                    unidades_aberto = dados.get("UnidadesProcedimentoAberto", [])
                    
                    if isinstance(unidades_aberto, dict):
                        unidades_aberto = [unidades_aberto]
                        
                    if unidades_aberto:
                        # 1. LOOP THROUGH ALL UNITS IN THE LIST
                        for u in unidades_aberto:
                            if not isinstance(u, dict): continue
                            
                            uni = u.get("Unidade", {})
                            id_unidade_json = uni.get("IdUnidade")
                            
                            # COMPARAÇÃO SEGURA: ignorando zeros à esquerda
                            try:
                                is_match = int(id_unidade_json) == int(id_unidade_sei)
                            except (ValueError, TypeError):
                                is_match = str(id_unidade_json).strip() == str(id_unidade_sei).strip()
                                
                            if is_match:
                                p['unidade_atual_sei'] = uni.get("Sigla")
                                break

                    # 2. ÚLTIMO ANDAMENTO
                    ultimo_andamento = dados.get("UltimoAndamento")
                    if ultimo_andamento and isinstance(ultimo_andamento, dict):
                        data_envio_full = ultimo_andamento.get("DataHora")
                        if data_envio_full:
                            p['ultimo_andamento_data'] = data_envio_full.split(' ')[0]
                        
                        unidade_ua = ultimo_andamento.get("Unidade")
                        if unidade_ua and isinstance(unidade_ua, dict):
                            p['ultimo_andamento_unidade'] = unidade_ua.get("Sigla")

                    # 3. INTERESSADOS
                    if precisa_buscar_interessados and "Interessados" in dados:
                        lista_interessados = dados["Interessados"]
                        if isinstance(lista_interessados, list) and len(lista_interessados) > 0:
                            nomes = [i.get("Nome") for i in lista_interessados if i.get("Nome")]
                            interessados_formatado = "\n".join([f"\t{nome}" for nome in nomes])
                            p['interessados'] = interessados_formatado

                    # 4. OBSERVACAO
                    observacoes = dados.get("Observacoes", [])
                    if observacoes:
                        obs_list = []
                        for obs in observacoes:
                            if isinstance(obs, dict) and obs.get("Descricao"):
                                obs_list.append(str(obs.get("Descricao")).strip())
                            elif isinstance(obs, str):
                                obs_list.append(obs.strip())
                        
                        if obs_list:
                            p["observacao"] = " | ".join(obs_list)

                else:
                    p['ultimo_andamento_unidade'] = 'Processo Restrito'
            else:
                p['ultimo_andamento_unidade'] = 'Processo Restrito'
        except Exception as e:
            print(f"Erro API: {e}")
            p['ultimo_andamento_unidade'] = 'Processo Restrito'
    
    return p

def executar_atualizacao_sei_por_unidade_service(unidade_selecionada):
    """
    Versão OTIMIZADA e CORRIGIDA para o Portal.
    """
    id_unidade_sei = ""
    if unidade_selecionada and "-" in unidade_selecionada:
        id_unidade_sei = unidade_selecionada.split("-")[-1].strip()

    data_hoje = datetime.now().strftime("%d/%m/%Y")

    # REMOVIDO O 'for unidade in id_unidade_sei:' QUE ESTAVA QUEBRANDO O CÓDIGO
    try:
        logging.info(f"--- Buscando processos do dia {data_hoje} para unidade {id_unidade_sei} ---")
        
        # 1. Call listar_processos
        url_listar = f"https://sgdp.educacao.go.gov.br/api/sei_api/listar_processos"
        payload_listar = {
            "IdUnidade": id_unidade_sei,
            "ProtocoloFormatado": "",
            "DataInicial": "",
            "DataFinal": data_hoje
        }
        
        resp_listar = requests_session.post(url_listar, json=payload_listar)
        
        if not resp_listar.ok:
            logging.error(f"Erro ao listar processos: {resp_listar.status_code} - {resp_listar.text}")
            return {"status": "error", "message": "Falha ao listar processos no SEI"}
        
        protocolos = resp_listar.json().get("data", [])
        total_protocolos = len(protocolos)
        logging.info(f"Encontrados {total_protocolos} processos.")

        if not protocolos:
            return {"status": "success", "message": "Nenhum processo encontrado no SEI hoje."}

        processos_enriquecidos = []

        # 2. Call consultar_procedimento for each protocol
        url_consultar = f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento"
        
        for index, protocolo in enumerate(protocolos, 1):
            payload_consultar = {
                "IdUnidade": id_unidade_sei,
                "ProtocoloProcedimento": protocolo,
                "SinRetornarAssuntos": "",
                "SinRetornarInteressados": "S",
                "SinRetornarObservacoes": "S",
                "SinRetornarAndamentoGeracao": "S",
                "SinRetornarAndamentoConclusao": "",
                "SinRetornarUltimoAndamento": "S",
                "SinRetornarUnidadesProcedimentoAberto": "S",
                "SinRetornarProcedimentosRelacionados": "",
                "SinRetornarProcedimentosAnexados": ""
            }
            
            resp_consultar = requests_session.post(url_consultar, json=payload_consultar)
            if resp_consultar.ok:
                dados_api = resp_consultar.json().get("data", {})
                # Passa a unidade_selecionada inteira (ex: "SEDUC/SUAP-06631")
                processo_mapeado = mapear_dados_processo(protocolo, dados_api, unidade_selecionada)
                processos_enriquecidos.append(processo_mapeado)
            else:
                logging.error(f"Erro ao consultar protocolo {protocolo}")
            
            # Printzim pro cmd
            print(f"({index}/{total_protocolos}) Processo: {protocolo} - Status: {resp_consultar.status_code}")
            
        # 3. ENVIA PARA A API LOCAL PARA SALVAR
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/buscar_atualizar_processos"
        
        payload = {
            "unidade": unidade_selecionada,
            "processos": processos_enriquecidos
        }

        response = requests_session.post(url_api, json=payload)
        
        if response.ok:
            resp_data = response.json()
            if resp_data.get('status') == 'success':
                novos = resp_data.get('novos', 0)
                atualizados = resp_data.get('atualizados', 0)
                return {
                    "status": "success", 
                    "message": f"{novos} novos, {atualizados} atualizados na unidade {unidade_selecionada}."
                }
            else:
                return {"status": "error", "message": f"Erro na API: {resp_data.get('message')}"}
        else:
            return {"status": "error", "message": f"Falha na comunicação com API: {response.status_code}"}

    except Exception as e:
        logging.error(f"Falha ao processar a unidade {unidade_selecionada}: {e}")
        return {"status": "error", "message": str(e)}

# ==============================================================================
# FUNÇÃO 1: MAPEAMENTO DO JSON DO SEI PARA O FORMATO DO BANCO
# ==============================================================================
def mapear_dados_processo(protocolo, dados_api, unidade_alvo):
    
    # Extract Especificacao directly as you requested
    especificacao_raw = dados_api.get("Especificacao")

    p = {
        "processo": protocolo,
        "atribuicao": None,
        "anotacao": None,                        
        "tipo": None,
        "especificacao": especificacao_raw,                              
        "prioridade": None,                              
        "interessados": None,
        "observacao": None,                         
        "data": date.today().strftime("%Y-%m-%d"),
        "unidade_atual_sei": None,
        "data_autuacao_sei": None,
        "ultimo_andamento_data": None,
        "ultimo_andamento_unidade": None,
    }

    # 1. Prioridade
    tipo_prioridade = dados_api.get("TipoPrioridade")
    if tipo_prioridade and isinstance(tipo_prioridade, dict):
        p["prioridade"] = tipo_prioridade.get("Nome")

    # 2. Observações (This will perfectly fetch "Cuidam os autos...")
    observacoes = dados_api.get("Observacoes", [])
    if observacoes:
        obs_list = []
        for obs in observacoes:
            if isinstance(obs, dict) and obs.get("Descricao"):
                obs_list.append(str(obs.get("Descricao")).strip())
            elif isinstance(obs, str):
                obs_list.append(obs.strip())
        
        if obs_list:
            p["observacao"] = " | ".join(obs_list)

    # 3. Anotação (Commented out as requested)
    # assuntos = dados_api.get("Assuntos", [])
    # if assuntos:
    #     assuntos_list = [a.get("Descricao") for a in assuntos if isinstance(a, dict) and a.get("Descricao")]
    #     if assuntos_list:
    #         p["anotacao"] = " | ".join(assuntos_list)

    # 4. Unidade Atual e Data Autuação
    andamento_geracao = dados_api.get("AndamentoGeracao")
    # if andamento_geracao and andamento_geracao.get("Unidade"):
    #     p["unidade_atual_sei"] = andamento_geracao["Unidade"].get("Sigla")

    if andamento_geracao and andamento_geracao.get("DataHora"):
        p["data_autuacao_sei"] = andamento_geracao["DataHora"].split(" ")[0]

    # 5. Último Andamento
    ultimo_andamento = dados_api.get("UltimoAndamento")
    if ultimo_andamento:
        if ultimo_andamento.get("DataHora"):
            p["ultimo_andamento_data"] = ultimo_andamento["DataHora"].split(" ")[0]
        if ultimo_andamento.get("Unidade"):
            p['ultimo_andamento_unidade'] = ultimo_andamento["Unidade"].get("Sigla")


    # 7. LÓGICA DE INTERESSADOS (Priority: Nome -> CPF -> Sigla)
    interessados = dados_api.get("Interessados", [])
    if interessados:
        lista_interessados = []
        for i in interessados:
            if not isinstance(i, dict): continue
            
            valor_final = None
            
            # 1st try: Nome (This matches your old logic and your example)
            nome = i.get("Nome")
            if nome and str(nome).strip():
                valor_final = str(nome).strip()
            
            # 2nd try: CPF (Fallback if Name is missing)
            if not valor_final:
                cpf = i.get("Cpf")
                if cpf and str(cpf).strip():
                    valor_final = str(cpf).strip()
            
            # 3rd try: Sigla (Fallback if Name and CPF are missing)
            if not valor_final:
                sigla = i.get("Sigla")
                if sigla and str(sigla).strip():
                    valor_final = str(sigla).strip()
            
            if valor_final:
                lista_interessados.append(valor_final)
                
        if lista_interessados:
            # This joins them exactly as before: \tNAME1\n\tNAME2
            p["interessados"] = "\n".join([f"\t{val}" for val in lista_interessados])

    # 8. Tipo de Processo
    tipo_proc = dados_api.get("TipoProcedimento")
    if tipo_proc:
        p["tipo"] = tipo_proc.get("Nome")

    # 9. Atribuição e Unidade Atual
    unidades_aberto = dados_api.get("UnidadesProcedimentoAberto", [])
    
    if isinstance(unidades_aberto, dict):
        unidades_aberto = [unidades_aberto]
        
    if unidades_aberto:
        alvo_id = ""
        if unidade_alvo:
            alvo_id = str(unidade_alvo).split("-")[-1].strip() if "-" in str(unidade_alvo) else str(unidade_alvo).strip()
            
        encontrou_unidade_alvo = False
        outras_unidades = [] # <--- NOVO: Lista para guardar as unidades de origem
        
        for u in unidades_aberto:
            if not isinstance(u, dict): continue
            
            uni = u.get("Unidade", {})
            id_unidade_json = str(uni.get("IdUnidade", "")).strip()
            
            is_match = False
            if id_unidade_json and alvo_id:
                try:
                    is_match = int(id_unidade_json) == int(alvo_id)
                except ValueError:
                    is_match = id_unidade_json == alvo_id
            
            if is_match:
                encontrou_unidade_alvo = True
                p["unidade_atual_sei"] = uni.get("Sigla")
                
                usuario_attr = u.get("UsuarioAtribuicao")
                if usuario_attr and isinstance(usuario_attr, dict):
                    sigla = usuario_attr.get("Sigla")
                    if sigla and str(sigla).strip():
                        p["atribuicao"] = str(sigla).strip()
                    elif usuario_attr.get("Nome") and str(usuario_attr.get("Nome")).strip():
                        p["atribuicao"] = str(usuario_attr.get("Nome")).strip()
                    elif usuario_attr.get("IdUsuario") and str(usuario_attr.get("IdUsuario")).strip():
                        p["atribuicao"] = str(usuario_attr.get("IdUsuario")).strip()
            else:
                # NOVO: Se não é a nossa unidade, então é a unidade de envio (Ex: SUPVF-12482)
                sigla_outra = uni.get("Sigla")
                if sigla_outra:
                    outras_unidades.append(sigla_outra)
                
        if not encontrou_unidade_alvo:
            primeira_uni = unidades_aberto[0].get("Unidade", {})
            p["unidade_atual_sei"] = primeira_uni.get("Sigla", unidade_alvo)

        # NOVO: Sobrescreve a unidade de envio com a "outra" unidade onde o processo está aberto
        # if outras_unidades:
        #     p["ultimo_andamento_unidade"] = outras_unidades[0]

    return p

# selenium
    # driver = None
    # try:
    #     logging.info(f"Iniciando atualização para unidade: {unidade_selecionada}")

    #     # 1. Inicia Selenium e Login
    #     driver = iniciar_chrome(implicit_wait=10)
        
    #     usuario = os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP')
    #     senha = os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP')
        
    #     if not usuario or not senha:
    #         raise ValueError("Credenciais do SEI não encontradas.")

    #     realizar_login_with_credentials(driver, usuario, senha)

    #     # 2. Executa o Scraping (Selenium)
    #     try:
    #         processos_encontrados = buscar_processos_abertos_unidade(driver, unidade_selecionada)
    #         logging.info(f"Processos encontrados no SEI: {len(processos_encontrados)}")
    #     except Exception as e:
    #         logging.error(f"Erro durante o scraping: {e}")
    #         return {"status": "error", "message": f"Falha ao ler processos do SEI: {str(e)}"}
    #     finally:
    #         # FECHA O NAVEGADOR IMEDIATAMENTE APÓS LER
    #         if driver:
    #             driver.quit()

    #     # 3. Atualização do Banco de Dados (API EXTERNA)
    #     if not processos_encontrados:
    #         return {"status": "success", "message": "Nenhum processo aberto encontrado no SEI."}

    #     id_unidade_sei = ""
    #     if unidade_selecionada and "-" in unidade_selecionada:
    #         id_unidade_sei = unidade_selecionada.split("-")[-1].strip()

    #     for p in processos_encontrados:
    #         enriquecer_processo_individual(p, id_unidade_sei)
        
    #     # 4. ENVIA PARA A API LOCAL PARA SALVAR
    #     url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/buscar_atualizar_processos"
        
    #     payload = {
    #         "unidade": unidade_selecionada,
    #         "processos": processos_encontrados
    #     }

    #     response = requests_session.post(url_api, json=payload)
        
    #     if response.ok:
    #         resp_data = response.json()
    #         if resp_data.get('status') == 'success':
    #             novos = resp_data.get('novos', 0)
    #             atualizados = resp_data.get('atualizados', 0)
    #             return {
    #                 "status": "success", 
    #                 "message": f"{novos} novos, {atualizados} atualizados na unidade {unidade_selecionada}."
    #             }
    #         else:
    #             return {"status": "error", "message": f"Erro na API: {resp_data.get('message')}"}
    #     else:
    #         return {"status": "error", "message": f"Falha na comunicação com API: {response.status_code}"}

    # except Exception as e:
    #     if driver:
    #         try: driver.quit()
    #         except: pass
    #     logging.error(f"Erro crítico: {e}")
    #     return {"status": "error", "message": f"Erro interno: {str(e)}"}