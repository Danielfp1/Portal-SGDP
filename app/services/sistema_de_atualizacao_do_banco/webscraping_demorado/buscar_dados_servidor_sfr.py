# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from datetime import datetime

# Imports de terceiros
from sqlalchemy import text
from flask import has_app_context


# Imports locais
try:
    from app.config.db import db
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.sfr_utils import acessar_sfr, buscar_dados_sfr as buscar_dados
    from app.utils.multiprocessing_utils import split_ordered_data, kill_process_tree
    from app.utils.db_utils import set_ultima_atualizacao
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.db import db
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.sfr_utils import acessar_sfr, buscar_dados_sfr as buscar_dados
    from app.utils.multiprocessing_utils import split_ordered_data, kill_process_tree
    from app.utils.db_utils import set_ultima_atualizacao

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 8

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_registros_db():
    """
    Traz os registros do banco.
    """

    global num_processos

    def _buscar_registros_db():

        # Traz os dados do banco
        rows = db.session.execute(text("""
            SELECT
                servidor.id,
                servidor.cpf
            FROM SGDP_SERVIDORES servidor
            LEFT JOIN SGDP_SISTEMA_FREQUENCIA_DADOS_SERVIDOR dados_servidor ON dados_servidor.servidor_id = servidor.id
            INNER JOIN SGDP_VINCULOS vinculo ON vinculo.servidor_id = servidor.id
            WHERE
                ((vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE()) OR dados_servidor.situacao_funcional = 'Ativo')
                AND vinculo.situacao_vinculo <> 'SEM VÍNCULO SEGPLAN'
            GROUP BY 
                servidor.id, 
                servidor.cpf
            HAVING
                MIN(dados_servidor.atualizado_em) IS NULL 
                OR MIN(dados_servidor.atualizado_em) < DATEADD(HOUR, -12, GETDATE()) -- 
            ORDER BY 
                MIN(dados_servidor.atualizado_em) ASC
        """)).fetchall()

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for row in rows:
            list.append({"servidor_id": row.id, "cpf": row.cpf})

        # Retorna a lista de dados dividida
        return split_ordered_data(list, num_processos)

    # Verifica se a aplicação está rodando com contexto ou se está sendo executada diretamente
    if not has_app_context():

        app = create_context()
        with app.app_context():
            return _buscar_registros_db()

    else:
        return _buscar_registros_db()


def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """

    login_sucesso = False
    while not login_sucesso:

        try: 

            driver = iniciar_chrome()
            realizar_login_portal_antigo(driver)
            acessar_sfr(driver, portal="Portal Goiás")
            login_sucesso = True

        except Exception as e:
            
            logging.error(f"Erro ao acessar o sistema: {e}")
            continue

    return driver


def finalizar_driver():
    """
    Fecha as janelas abertas e limpar o driver.
    """

    try:
        driver.quit()
    except:
        pass
    finally:
        driver = None

    return driver


def buscar_dados_servidor(rows: list, result_queue) -> None:
    """
    Função para buscar ocorrências no sistema do RHNet
    """

    # Inicia a variável do driver
    driver = None

    # Percorre a lista de servidores
    for row in rows:

        tentativas = 0
        while True:
                
            try:

                # Inicia o driver do Chrome e realiza o login no sistema
                if not driver:
                    driver = iniciar_driver()

                # Busca os afastamentos do servidor e envia para o banco de dados
                dados_servidor = buscar_dados(driver, row.get("cpf"))
                result_queue.put({"servidor_id": row.get("servidor_id"), "dados_servidor": dados_servidor})
                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"servidor_id": row.get("servidor_id"), "dados_servidor": {"observacao": "Erro ao consultar servidor."}})
                    break

                # Reinicia o driver para uma nova tentativa
                try:
                    acessar_sfr(driver, portal="Portal Goiás")
                except:
                    driver = finalizar_driver()

    # Finaliza o driver ao terminar o processamento
    driver = finalizar_driver()
    
    
def atualizar_db(result):
    """
    Atualiza os registros no banco de dados.
    """

    # Pega os dados do resultado
    servidor_id = result.get("servidor_id")
    dados_servidor = result.get("dados_servidor")
    situacao_funcional = dados_servidor.get("situacao_funcional")
    regime = dados_servidor.get("regime")
    tipo = dados_servidor.get("tipo")
    ch_diaria = dados_servidor.get("ch_diaria")
    ch_semanal = dados_servidor.get("ch_semanal")
    dispensa_de_ponto = dados_servidor.get("dispensa_de_ponto")
    nivel_de_acesso = dados_servidor.get("nivel_de_acesso")
    perfil_para_ocorrencia = dados_servidor.get("perfil_para_ocorrencia")
    maquinas = dados_servidor.get("maquinas")
    tabelas = dados_servidor.get("tabelas")
    cargos = dados_servidor.get("cargos")
    lotacoes = dados_servidor.get("lotacoes")
    observacao = dados_servidor.get("observacao")

    # Atualiza os dados do servidor no banco de dados
    dados_servidor = DadosServidor.query.join(Servidor, Servidor.id == DadosServidor.servidor_id).filter(Servidor.id == servidor_id).first()

    # Atualiza ou insere no banco de dados
    if dados_servidor:
        dados_servidor.situacao_funcional = situacao_funcional
        dados_servidor.regime = regime
        dados_servidor.tipo = tipo
        dados_servidor.ch_diaria = ch_diaria
        dados_servidor.ch_semanal = ch_semanal
        dados_servidor.dispensa_de_ponto = dispensa_de_ponto
        dados_servidor.nivel_de_acesso = nivel_de_acesso
        dados_servidor.perfil_para_ocorrencia = perfil_para_ocorrencia
        dados_servidor.maquinas_de_ponto = maquinas
        dados_servidor.tabelas = tabelas
        dados_servidor.observacao=observacao,
        dados_servidor.cargos=cargos,
        dados_servidor.lotacoes=lotacoes
    else:
        dados_servidor = DadosServidor(
            servidor_id=servidor_id,
            situacao_funcional=situacao_funcional,
            regime=regime,
            tipo=tipo,
            ch_diaria=ch_diaria,
            ch_semanal=ch_semanal,
            dispensa_de_ponto=dispensa_de_ponto,
            nivel_de_acesso=nivel_de_acesso,
            perfil_para_ocorrencia=perfil_para_ocorrencia,
            maquinas_de_ponto=maquinas,
            tabelas=tabelas,
            observacao=observacao,
            cargos=cargos,
            lotacoes=lotacoes)
        db.session.add(dados_servidor)

    # Commita as alterações
    db.session.commit()


def result_writer(result_queue):

    # Cria o contexto do app para acessar o banco de dados
    from app.config.config import create_context
    app = create_context()
    with app.app_context():

        # Continua buscando dados indefinidamente
        while True:

            try:

                # Pega o último resultado da fila
                result = result_queue.get(timeout=60)

                # Atualiza os dados do banco
                atualizar_db(result)
                
            except Empty:
                return


def buscar_dados_sfr():

    # Traz os registros do banco
    logging.info("Carregando dados de vínculos ativos.")
    chunks = buscar_registros_db()
    
    logging.info("Iniciando processo de atualização.")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info("Iniciando busca de ocorrências.")
    not_finished = True
    while not_finished:
        
        # Inicia os processos para buscar os dados
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_dados_servidor, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Aguarda a finalização dos processos
        for p in processes:
            p.join(timeout=6 * 3600)  # 6 hours in seconds
            
        # Limpa os recursos dos processos que não finalizaram
        not_finished = False
        for p in processes:
            if p.is_alive():
                not_finished = True
                kill_process_tree(p.pid)
        
    logging.info("Extração de dados dos servidores finalizada.")
    writer_process.join()
    set_ultima_atualizacao("SGDP_SISTEMA_FREQUENCIA_DADOS_SERVIDOR")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    buscar_dados_sfr()


