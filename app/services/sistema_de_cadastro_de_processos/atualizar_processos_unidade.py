import os
import sys
import logging
from datetime import datetime
import time
from concurrent.futures import ThreadPoolExecutor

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
                "SinRetornarObservacoes": "",
                "SinRetornarAndamentoGeracao": "S", 
                "SinRetornarAndamentoConclusao": "",
                "SinRetornarUltimoAndamento": "S",
                "SinRetornarUnidadesProcedimentoAberto": "",
                "SinRetornarProcedimentosRelacionados": "",
                "SinRetornarProcedimentosAnexados": ""
            }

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
                    andamento_geracao = dados_proc.get("AndamentoGeracao")
                    if andamento_geracao and isinstance(andamento_geracao, dict):
                        data_hora_full = andamento_geracao.get("DataHora")
                        if data_hora_full:
                            p['data_autuacao_sei'] = data_hora_full.split(' ')[0]
                        
                        # --- CAPTURA A UNIDADE ONDE O PROCESSO ESTÁ ---
                        unidade_obj = andamento_geracao.get("Unidade")
                        if unidade_obj and isinstance(unidade_obj, dict):
                            p['unidade_atual_sei'] = unidade_obj.get("Sigla") # Ex: SEDUC/SGDP-15916

                    # 2. ÚLTIMO ANDAMENTO
                    ultimo_andamento = dados_proc.get("UltimoAndamento")
                    if ultimo_andamento and isinstance(ultimo_andamento, dict):
                        data_envio_full = ultimo_andamento.get("DataHora")
                        if data_envio_full:
                            p['ultimo_andamento_data'] = data_envio_full.split(' ')[0]
                        
                        unidade_ua = ultimo_andamento.get("Unidade")
                        if unidade_ua and isinstance(unidade_ua, dict):
                            p['ultimo_andamento_unidade'] = unidade_ua.get("Sigla")

                    # 3. INTERESSADOS
                    if precisa_buscar_interessados and "Interessados" in dados_proc:
                        lista_interessados = dados_proc["Interessados"]
                        if isinstance(lista_interessados, list) and len(lista_interessados) > 0:
                            nomes = [i.get("Nome") for i in lista_interessados if i.get("Nome")]
                            interessados_formatado = "\n".join([f"\t{nome}" for nome in nomes])
                            p['interessados'] = interessados_formatado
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
    driver = None
    try:
        logging.info(f"Iniciando atualização para unidade: {unidade_selecionada}")

        # 1. Inicia Selenium e Login
        driver = iniciar_chrome(implicit_wait=10)
        
        usuario = os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP')
        senha = os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP')
        
        if not usuario or not senha:
            raise ValueError("Credenciais do SEI não encontradas.")

        realizar_login_with_credentials(driver, usuario, senha)

        # 2. Executa o Scraping (Selenium)
        try:
            processos_encontrados = buscar_processos_abertos_unidade(driver, unidade_selecionada)
            logging.info(f"Processos encontrados no SEI: {len(processos_encontrados)}")
        except Exception as e:
            logging.error(f"Erro durante o scraping: {e}")
            return {"status": "error", "message": f"Falha ao ler processos do SEI: {str(e)}"}
        finally:
            # FECHA O NAVEGADOR IMEDIATAMENTE APÓS LER
            if driver:
                driver.quit()

        # 3. Atualização do Banco de Dados (API EXTERNA)
        if not processos_encontrados:
            return {"status": "success", "message": "Nenhum processo aberto encontrado no SEI."}

        id_unidade_sei = ""
        if unidade_selecionada and "-" in unidade_selecionada:
            id_unidade_sei = unidade_selecionada.split("-")[-1].strip()

        # --- OTIMIZAÇÃO: EXECUÇÃO PARALELA ---
        # Em vez de um loop 'for' lento, usamos threads para chamar a API simultaneamente
        # Max workers = 10 garante que até 10 processos sejam consultados ao mesmo tempo
        with ThreadPoolExecutor(max_workers=10) as executor:
            # Mapeia a função auxiliar para cada processo encontrado
            # O lambda é usado para passar o id_unidade_sei fixo
            list(executor.map(lambda p: enriquecer_processo_individual(p, id_unidade_sei), processos_encontrados))
        
        # 4. ENVIA PARA A API LOCAL PARA SALVAR
        url_api = f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/buscar_atualizar_processos"
        
        payload = {
            "unidade": unidade_selecionada,
            "processos": processos_encontrados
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
        if driver:
            try: driver.quit()
            except: pass
        logging.error(f"Erro crítico: {e}")
        return {"status": "error", "message": f"Erro interno: {str(e)}"}