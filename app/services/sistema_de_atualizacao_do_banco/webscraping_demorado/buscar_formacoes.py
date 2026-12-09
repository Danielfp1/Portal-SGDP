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

from selenium.webdriver.common.by import By

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
from app.config.db import db
from app.models.base.Formacao import Formacao
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.selenium_utils import click, click_on_invisible_element, send_keys, get_table_data, switch_to_frame, iniciar_chrome
from app.config.config import create_context
from app.utils.expresso_utils import realizar_login
from app.utils.rhnet_utils import acessar_rhnet
from app.utils.multiprocessing_utils import split_ordered_data, kill_process_tree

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
                    servidores.id,  
                    servidores.cpf, 
                    MAX(formacao.atualizado_em) AS atualizado_em
                FROM 
                    SGDP_SERVIDORES servidores
                JOIN
                    SGDP_VINCULOS vinculo on vinculo.servidor_id = servidores.id
                LEFT JOIN
                    SGDP_FORMACAO_SERVIDORES formacao ON formacao.servidor_id = servidores.id
                WHERE
                    vinculo.vinculo IS NOT NULL 
                    AND (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
                    AND vinculo.cargo_id IN (3677)
                GROUP BY 
                    servidores.id,
                    servidores.cpf
                HAVING 
                    MAX(formacao.atualizado_em) IS NULL 
                    OR MAX(formacao.atualizado_em) < DATEADD(HOUR, -12, GETDATE()) -- Atualiza registros que não foram atualizados nas últimas 24 horas
                ORDER BY 
                    atualizado_em ASC
                """)).fetchall()
        

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for row in rows:
            list.append({"servidor_id": row.id, "cpf": row.cpf, "atualizado_em": row.atualizado_em})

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
            driver.maximize_window()

            realizar_login(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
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

def buscar_cursos_rhnet(driver, cpf):
    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Clica em Unidades Administrativa 
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Servidor / Pensionista Previdenciário"]'))
    
    # Digita o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)
    
    # Clica no botão de pesquisa
    click(driver, (By.NAME, "pesquisar"))
    
    # Seleciona o servidor
    click(driver, (By.NAME, "selRegistro"))
    
    # Clica no botão de Consultar
    click(driver, (By.NAME, "Consultar"))
    
    # Clica no botão Manter Formação Escolar
    click(driver, (By.XPATH, "/html/body/center[2]/form/table[8]/tbody/tr[1]/td[2]/a"))
    
    # trocar para a janela que acabou de abrir
    driver.switch_to.window(driver.window_handles[-1])

    # Busca as formações da tabela
    tabela = get_table_data(driver, (By.CLASS_NAME, "dataTables_scrollBody"))

    # Fecha a janela e volta para a anterior
    driver.close()
    driver.switch_to.window(driver.window_handles[0])
    
    return tabela

def buscar_formacoes(rows: list, result_queue) -> None:
    """
    Função para buscar as formações no sistema do RHNet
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

                time.sleep(2)

                # Busca os afastamentos do servidor e envia para o banco de dados
                formacoes_rhnet = buscar_cursos_rhnet(driver, row.get("cpf"))
                result_queue.put({"servidor_id": row['servidor_id'], "formacoes_rhnet": formacoes_rhnet})

                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"cpf": row.get("cpf"), "formacoes_rhnet": []})
                    break

                # Reinicia o driver para uma nova tentativa
                try:
                    acessar_rhnet(driver, portal="Portal Goiás")
                except:
                    driver = finalizar_driver()

    # Finaliza o driver ao terminar o processamento
    driver = finalizar_driver()
    
    
def atualizar_db(result):
    """
    Atualiza os registros no banco de dados.
    """

    servidor_id = result.get("servidor_id")
    formacoes_rhnet = result.get("formacoes_rhnet")

    # Verifica se encontrou algum registro
    if not formacoes_rhnet:
        return

    app = create_context()
    with app.app_context():
        
        # Busca os registros relacionados ao vínculo no banco
        formacoes_db = Formacao.query.filter(Formacao.servidor_id == servidor_id).all()

        # Transforma os registros do banco em um dicionário para acesso direto
        formacaoes_db_dict = {formacao.curso: formacao for formacao in formacoes_db}

        # Atualiza os registros encontrados
        for formacao_rhnet in formacoes_rhnet:
            
            if formacao_rhnet == []:
                continue

            # Atualiza o registro no banco se já existir
            if formacao_rhnet[1] in formacaoes_db_dict: # Verifica se o curso já existe no banco
                formacaoes_db_dict[formacao_rhnet[1]].instituicao = formacao_rhnet[2]
                formacaoes_db_dict[formacao_rhnet[1]].data_inicio = datetime.strptime(formacao_rhnet[3], "%d/%m/%Y") if formacao_rhnet[3] != "-" else None
                formacaoes_db_dict[formacao_rhnet[1]].data_conclusao = datetime.strptime(formacao_rhnet[4], "%d/%m/%Y")
                formacaoes_db_dict[formacao_rhnet[1]].atualizado_em = datetime.now()
            
            # Cria um novo registro se não existir
            else:
                db.session.add(Formacao(servidor_id=servidor_id,
                    curso=formacao_rhnet[1],
                    instituicao=formacao_rhnet[2],
                    data_inicio=datetime.strptime(formacao_rhnet[3], "%d/%m/%Y") if formacao_rhnet[3] != "-" else None,
                    data_conclusao=datetime.strptime(formacao_rhnet[4], "%d/%m/%Y"),
                ))

            # Remove do dicionário para posterior verificação
            formacaoes_db_dict.pop(formacao_rhnet[1], None)

        # Remove os registros que por algum motivo sumiram do RHNet
        for curso in formacaoes_db_dict:
            db.session.delete(formacaoes_db_dict[curso])

        # Adiciona as ocorrências ao banco de dados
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


def buscar_ocorrencias():

    # Traz os registros do banco
    logging.info("Carregando dados de vínculos ativos para a busca de ocorrências.")
    chunks = buscar_registros_db()
    
    logging.info("Iniciando processo de atualização.")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info("Iniciando busca de ocorrências.")
    not_finished = True
    while not_finished:
        
        # Inicia os processos para buscar as formações
        processes = []
        for chunk in chunks:
            
            p = Process(target=buscar_formacoes, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # Aguarda os processos finalizarem ou o tempo limite
        for p in processes:
            p.join(timeout=6 * 3600)  # 6 hours in seconds 
    
        # Limpa os recursos dos processos que não finalizaram
        not_finished = False
        for p in processes:
            if p.is_alive():
                not_finished = True
                kill_process_tree(p.pid)
        
    logging.info("Atualização de formações finalizada.")
    writer_process.join()
    set_ultima_atualizacao("SGDP_FORMACAO_SERVIDORES")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    buscar_ocorrencias()


