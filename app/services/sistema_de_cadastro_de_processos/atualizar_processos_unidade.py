import os
import sys
import logging
from datetime import datetime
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
    Versão OTIMIZADA com ThreadPoolExecutor para chamadas de API paralelas.
    """

    id_unidade_sei = ""
    if unidade_selecionada and "-" in unidade_selecionada:
        id_unidade_sei = unidade_selecionada.split("-")[-1].strip()

    data_hoje = datetime.now().strftime("%d/%m/%Y")

    for unidade in id_unidade_sei:
        try:
            logging.info(f"--- Buscando processos do dia {data_hoje} para unidade {unidade} ---")
            
            # 1. Call listar_processos
            url_listar = f"https://sgdp.educacao.go.gov.br/api/sei_api/listar_processos"
            payload_listar = {
                "IdUnidade": unidade,
                "ProtocoloFormatado": "",
                "DataInicial": "",
                "DataFinal": data_hoje
            }
            
            resp_listar = requests_session.post(url_listar, json=payload_listar)
            
            if not resp_listar.ok:
                logging.error(f"Erro ao listar processos: {resp_listar.status_code} - {resp_listar.text}")
                continue
            
            protocolos = resp_listar.json().get("data", [])
            total_protocolos = len(protocolos)
            logging.info(f"Encontrados {total_protocolos} processos.")

            if not protocolos:
                continue

            processos_enriquecidos = []

            # 2. Call consultar_procedimento for each protocol
            url_consultar = f"https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento"
            
            for index, protocolo in enumerate(protocolos, 1):
                payload_consultar = {
                    "IdUnidade": unidade,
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
                    processo_mapeado = mapear_dados_processo(protocolo, dados_api, unidade)
                    processos_enriquecidos.append(processo_mapeado)
                else:
                    logging.error(f"Erro ao consultar protocolo {protocolo}")
                
                # Printzim pro cmd
                print(f"({index}/{total_protocolos}) Processo: {protocolo} - Status: {resp_consultar.status_code}")

            
            # 3. Save to Database
            logging.info("Salvando dados no banco...")
            resultado_db = atualizar_processos_service(f"SEDUC/SUAP-{unidade}", processos_enriquecidos)
            
            msg = f"Resultado DB: {resultado_db.get('novos', 0)} novos, {resultado_db.get('atualizados', 0)} atualizados, {resultado_db.get('concluidos', 0)} concluídos."
            logging.info(msg)

        except Exception as e:
            logging.error(f"Falha ao processar a unidade {unidade}: {e}")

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