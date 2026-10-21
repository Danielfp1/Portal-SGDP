# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular data_autuacao, data_envio e unidade_envio na tabela ProcessosSEI consultando a API do SEI."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import time
import sys
import os
from multiprocessing import Process, Queue
from queue import Empty
import logging
from datetime import datetime, timedelta, date
import requests
from dotenv import load_dotenv
from sqlalchemy import func

from flask import has_app_context

# Imports locais (Ajuste conforme sua estrutura de pastas)
try:
    from app.config.db import db
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.utils.multiprocessing_utils import split_ordered_data
except ImportError:
    sys.path.append(os.getcwd()) 
    from app.config.config import create_context
    from app.config.db import db
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.utils.multiprocessing_utils import split_ordered_data

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 5

# A sei_api só funciona em produção (o SEI recusa outros servidores); o token vem do login com o usuário do .env
load_dotenv()
TOKEN = requests.post("https://sgdp.educacao.go.gov.br/api/login_api/autenticacao", json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}).json()["jwt"]

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def buscar_registros_db():
    """
    Traz os registros do banco pendentes de atualização.
    CRITÉRIOS IGUAIS AO SERVIÇO:
    1. Apenas processos de Ontem e Hoje.
    2. Apenas o registro mais recente de cada processo (MAX ID).
    3. Apenas processos SEM ATRIBUIÇÃO.
    4. Apenas das unidades alvo.
    5. Que ainda não tenham data_autuacao ou data_envio preenchidos.
    """
    global num_processos

    def _buscar_registros_db():
        print(">>> Buscando registros no banco de dados...")
        
        # hoje = date.today()
        # ontem = hoje - timedelta(days=1)
        
        unidades_alvo = [
            "SEDUC/SUAP-06631", 
            "SEDUC/SUPLIC-12479", 
            "SEDUC/SUPVF-12482", 
            "SEDUC/SUPACE-12483",
            "SEDUC/GEVAN-11158",
            "SEDUC/GEMORF-10994",
            "SEDUC/SGDP-15916"
        ]
        
        # 1. Subquery para pegar o ID mais recente de cada processo (Deduplicação)
        # Igual ao seu serviço
        sq_max_ids = db.session.query(func.max(ProcessosSEI.id))\
            .group_by(ProcessosSEI.processo)\
            .subquery()

        # 2. Query Principal Combinada
        rows = ProcessosSEI.query.filter(
            # Garante que é o registro mais recente (Lógica do Serviço)
            ProcessosSEI.id.in_(sq_max_ids),
            
            # Unidades Alvo
            ProcessosSEI.unidade.in_(unidades_alvo),
            
            # Lógica do Serviço: Apenas processos SEM ATRIBUIÇÃO
            (ProcessosSEI.atribuicao == None) | (ProcessosSEI.atribuicao == ''),
            
            # Lógica do Script: Apenas os que precisam ser populados (estão incompletos)
            (ProcessosSEI.data_autuacao == None) | (ProcessosSEI.data_envio == None)
        ).all()

        qtd_processos = len(rows)
        print(f"Registros Encontrados: {qtd_processos} processos pendentes (Filtrados por Atribuição Vazia e Max ID).")

        lista_dados = []
        for p in rows:
            lista_dados.append({
                "id": p.id,
                "processo": p.processo, 
                "unidade": p.unidade    
            })

        return split_ordered_data(lista_dados, num_processos)

    if not has_app_context():
        app = create_context()
        with app.app_context():
            return _buscar_registros_db()
    else:
        return _buscar_registros_db()

def consultar_api_sei(row: dict) -> dict:
    """
    Consulta a API do SEI e extrai: DataAutuacao, DataEnvio (UltimoAndamento) e UnidadeEnvio.
    """
    try:
        unidade_str = row.get('unidade', '')
        processo_str = row.get('processo', '')

        id_unidade = ""
        if unidade_str and "-" in unidade_str:
            id_unidade = unidade_str.split("-")[-1].strip()

        # 2. Monta Payload (COM OS CAMPOS NECESSÁRIOS ATIVADOS)
        payload = {
            "IdUnidade": id_unidade,
            "ProtocoloProcedimento": processo_str,
            "SinRetornarAssuntos": "",
            "SinRetornarInteressados": "", # Desativado (Interessados)
            "SinRetornarObservacoes": "",
            "SinRetornarAndamentoGeracao": "S", # Ativado para Data Autuação
            "SinRetornarAndamentoConclusao": "",
            "SinRetornarUltimoAndamento": "S",  # Ativado para Data/Unidade Envio
            "SinRetornarUnidadesProcedimentoAberto": "",
            "SinRetornarProcedimentosRelacionados": "",
            "SinRetornarProcedimentosAnexados": ""
        }

        token = TOKEN
        
        requests_session = requests.Session()
        requests_session.headers.update({
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token
        })

        resp = requests_session.post(
            "https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento", 
            json=payload, 
            timeout=10
        )
        
        resultado = {}

        if resp.ok:
            data_api = resp.json()
            
            if data_api.get("status") == "success":
                dados = data_api.get("data", {})
                # Normaliza para garantir que temos o dicionário do procedimento
                dados_proc = dados.get("Procedimento", dados) if isinstance(dados, dict) else {}
                
                # A) DATA AUTUAÇÃO (Via AndamentoGeracao)
                andamento_geracao = dados_proc.get("AndamentoGeracao")
                if andamento_geracao and isinstance(andamento_geracao, dict):
                    data_hora_full = andamento_geracao.get("DataHora")
                    if data_hora_full:
                        # Pega apenas a data (dd/mm/yyyy)
                        resultado["data_autuacao_str"] = data_hora_full.split(' ')[0]

                # B) DATA E UNIDADE DE ENVIO (Via UltimoAndamento)
                ultimo_andamento = dados_proc.get("UltimoAndamento")
                if ultimo_andamento and isinstance(ultimo_andamento, dict):
                    # DataHora completa (ex: "17/12/2025 08:02:18")
                    resultado["data_envio_str"] = ultimo_andamento.get("DataHora")
                    
                    # Sigla da Unidade
                    unidade_ua = ultimo_andamento.get("Unidade")
                    if unidade_ua and isinstance(unidade_ua, dict):
                        resultado["unidade_envio"] = unidade_ua.get("Sigla")

            if not resultado:
                return {"erro": "Dados não encontrados no retorno da API"}
            
            return resultado
        else:
            return {"erro": f"Erro HTTP {resp.status_code}"}

    except Exception as e:
        return {"erro": str(e)}


def processar_consultas(rows: list, result_queue) -> None:
    """
    Worker: Processa uma lista de processos consultando a API.
    """
    for row in rows:
        try:
            resultado = consultar_api_sei(row)
            output = {
                "id": row['id'],
                "processo": row['processo'],
                "resultado": resultado
            }
            result_queue.put(output)
        except Exception as e:
            print(f"Erro fatal no worker para processo {row.get('processo')}: {e}")
            result_queue.put({"id": row['id'], "erro_fatal": str(e)})


def atualizar_db(result):
    """
    Writer: Atualiza data_autuacao, data_envio e unidade_envio no banco.
    """
    try:
        processo_id = result.get('id')
        resultado_api = result.get('resultado', {})
        
        processo_db = ProcessosSEI.query.get(processo_id)
        
        if not processo_db:
            print(f" Processo ID {processo_id} não encontrado no banco.")
            return

        mudou = False

        # 1. Atualiza Data Autuação (Date)
        if "data_autuacao_str" in resultado_api:
            try:
                data_obj = datetime.strptime(resultado_api["data_autuacao_str"], "%d/%m/%Y").date()
                if processo_db.data_autuacao != data_obj:
                    processo_db.data_autuacao = data_obj
                    mudou = True
            except ValueError:
                pass

        # 2. Atualiza Data Envio (DateTime)
        if "data_envio_str" in resultado_api:
            try:
                # Formato esperado: "17/12/2025 08:02:18"
                data_envio_obj = datetime.strptime(resultado_api["data_envio_str"], "%d/%m/%Y %H:%M:%S")
                if processo_db.data_envio != data_envio_obj:
                    processo_db.data_envio = data_envio_obj
                    mudou = True
            except ValueError:
                print(f"Erro formato data envio: {resultado_api['data_envio_str']}")

        # 3. Atualiza Unidade Envio (String)
        if "unidade_envio" in resultado_api:
            nova_unidade = resultado_api["unidade_envio"]
            if processo_db.unidade_envio != nova_unidade:
                processo_db.unidade_envio = nova_unidade
                mudou = True

        if mudou:
            db.session.commit()
            print(f" Atualizado ID {processo_id}: {processo_db.processo}")
        
        elif "erro" in resultado_api:
            print(f"⚠ Falha API: {processo_db.processo} -> {resultado_api['erro']}")
            
        elif "erro_fatal" in result:
             print(f"⚠ Erro Fatal Worker: {processo_db.processo} -> {result['erro_fatal']}")

    except Exception as e:
        print(f"Erro geral na função atualizar_db: {str(e)}")
        db.session.rollback()


def result_writer(result_queue):
    """
    Processo dedicado a escrever no banco de dados.
    """
    try:
        from app.config.config import create_context
        app = create_context()
    except ImportError:
        from app import create_app
        app = create_app()

    with app.app_context():
        while True:
            try:
                result = result_queue.get()
                if result == "DONE":
                    return
                atualizar_db(result)
            except Empty:
                time.sleep(1)
                continue
            except Exception as e:
                print(f"Erro no Writer: {e}")
                continue


def popular_data_autuacao():
    """
    Função Principal (Orquestrador)
    """
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logging.info("Iniciando script popular_data_autuacao.py")

    chunks = buscar_registros_db()
    
    if not chunks or len(chunks) == 0:
        logging.info("Nenhum processo para atualizar.")
        return

    logging.info("Iniciando Writer...")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info(f"Iniciando {len(chunks)} processos Workers...")
    processes = []
    for chunk in chunks:
        if not chunk: continue
        p = Process(target=processar_consultas, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()
        
    logging.info("Workers finalizados. Encerrando Writer...")
    result_queue.put("DONE")
    writer_process.join()
    
    logging.info("Processamento concluído com sucesso.")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        popular_data_autuacao()