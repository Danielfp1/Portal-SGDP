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

# Imports locais
try:
    from app.config.db import db
    from app.models.base.Formacao import Formacao
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.db_utils import set_ultima_atualizacao
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.utils.selenium_utils import click, click_on_invisible_element, send_keys, get_table_data, switch_to_frame
    from app.config.config import create_context
    from app.config.db import db
    from app.models.base.Formacao import Formacao
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data, kill_process_tree
    from app.utils.db_utils import set_ultima_atualizacao

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 1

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
            list.append({"cpf": row.cpf, "atualizado_em": row.atualizado_em})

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
            realizar_login_portal_antigo(driver, goias_prev=True)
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
    # Clica em Unidades Administrativa 
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Servidor / Pensionista Previdenciário"]'))
    
    # Digita o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)
    
    # Clica no botão de pesquisa
    click(driver, (By.NAME, "pesquisar"))
    
    # Seleciona o servidor
    click(driver, (By.NAME, "selRegistro"))
    
    # Clica no botão de Alterar
    click(driver, (By.NAME, "Alterar"))
    
    # Clica no botão Manter Formação Escolar
    click(driver, (By.XPATH, "/html/body/center[2]/form/table[8]/tbody/tr[1]/td[2]/a"))
    
    # trocar para a janela que acabou de abrir
    driver.switch_to.window(driver.window_handles[-1])

    # Busca as formações da tabela
    get_table_data(driver, (By.CLASS_NAME, "gridRh"))

    # Fecha a janela e volta para a anterior
    driver.close()
    driver.switch_to.window(driver.window_handles[0])
    
    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    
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

                # Busca os afastamentos do servidor e envia para o banco de dados
                formacoes_rhnet = buscar_cursos_rhnet(driver, row.get("cpf"))
                result_queue.put({"cpf": row.get("cpf"), "formacoes_rhnet": formacoes_rhnet})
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

    cpf = result.get("cpf")
    formacoes_rhnet = result.get("formacoes_rhnet")

    # Verifica se encontrou algum registro
    if not formacoes_rhnet:
        return

    # Busca os registros relacionados ao vínculo no banco
    formacoes_db = Formacao.query.filter(Ocorrencia.vinculo_id == vinculo_id).all()

    # Transforma os registros do banco em um dicionário para acesso direto
    ocorrencias_db_dict = {ocorrencia.identificador: ocorrencia for ocorrencia in ocorrencias_db}

    # Atualiza os registros encontrados
    for ocorrencia_rhnet in ocorrencias_rhnet:

        # Atualiza o registro no banco se já existir
        if ocorrencia_rhnet["Identificador"] in ocorrencias_db_dict:
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].vinculo_id = vinculo_id
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].rubrica = ocorrencia_rhnet["Rubrica"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].tipo_de_ocorrencia = ocorrencia_rhnet["Tipo_de_Ocorrencia"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].grupo_de_ocorrencia = ocorrencia_rhnet["Grupo_de_Ocorrencia"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_da_transacao = datetime.strptime(ocorrencia_rhnet["Data_da_Transacao"], "%d/%m/%Y")
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_inicio = datetime.strptime(ocorrencia_rhnet["Data_de_Inicio"], "%d/%m/%Y")
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_termino = datetime.strptime(ocorrencia_rhnet["Data_de_Termino"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Termino"] != "-" else None
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].data_de_invalidacao = datetime.strptime(ocorrencia_rhnet["Data_de_Invalidacao"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Invalidacao"] != "-" else None
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].dados_da_invalidacao = ocorrencia_rhnet["Dados_da_Invalidacao"]
            ocorrencias_db_dict[ocorrencia_rhnet["Identificador"]].atualizado_em = datetime.now()
        
        # Cria um novo registro se não existir
        else:
            db.session.add(Ocorrencia(vinculo_id=vinculo_id,
                identificador=int(ocorrencia_rhnet["Identificador"]),
                rubrica=ocorrencia_rhnet["Rubrica"],
                tipo_de_ocorrencia=ocorrencia_rhnet["Tipo_de_Ocorrencia"],
                grupo_de_ocorrencia=ocorrencia_rhnet["Grupo_de_Ocorrencia"],
                data_da_transacao=datetime.strptime(ocorrencia_rhnet["Data_da_Transacao"], "%d/%m/%Y"),
                data_de_inicio=datetime.strptime(ocorrencia_rhnet["Data_de_Inicio"], "%d/%m/%Y"),
                data_de_termino=datetime.strptime(ocorrencia_rhnet["Data_de_Termino"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Termino"] != "-" else None,
                data_de_invalidacao=datetime.strptime(ocorrencia_rhnet["Data_de_Invalidacao"], "%d/%m/%Y") if ocorrencia_rhnet["Data_de_Invalidacao"] != "-" else None,
                dados_da_invalidacao=ocorrencia_rhnet["Dados_da_Invalidacao"]))

        # Remove do dicionário para posterior verificação
        ocorrencias_db_dict.pop(ocorrencia_rhnet["Identificador"], None)

    # Remove os registros que por algum motivo sumiram do RHNet
    for identificador in ocorrencias_db_dict:
        db.session.delete(ocorrencias_db_dict[identificador])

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
            buscar_formacoes(chunk, result_queue)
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
        
    logging.info("Atualização de ocorrências finalizada.")
    writer_process.join()
    set_ultima_atualizacao("SGDP_OCORRENCIAS")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    buscar_ocorrencias()


