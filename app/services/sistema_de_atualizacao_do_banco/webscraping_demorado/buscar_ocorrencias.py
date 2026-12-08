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
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.utils.selenium_utils import iniciar_chrome, click_on_invisible_element
    from app.utils.expresso_utils import realizar_login
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.db_utils import set_ultima_atualizacao
    from selenium.webdriver.common.by import By
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.db import db
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.utils.selenium_utils import iniciar_chrome, click_on_invisible_element
    from app.utils.expresso_utils import realizar_login
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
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
                    vinculo.id, 
                    vinculo.vinculo, 
                    servidor.cpf, 
                    MAX(ocorrencia.atualizado_em) AS atualizado_em
                FROM 
                    SGDP_VINCULOS vinculo
                JOIN 
                    SGDP_SERVIDORES servidor ON servidor.id = vinculo.servidor_id
                LEFT JOIN 
                    SGDP_OCORRENCIAS ocorrencia ON ocorrencia.vinculo_id = vinculo.id
                WHERE
                    vinculo.vinculo IS NOT NULL 
                    AND (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
                GROUP BY
                    vinculo.id, 
                    vinculo.vinculo, 
                    servidor.cpf
                HAVING 
                    MAX(ocorrencia.atualizado_em) IS NULL 
                    OR MAX(ocorrencia.atualizado_em) < DATEADD(HOUR, -12, GETDATE()) -- Atualiza registros que não foram atualizados nas últimas 24 horas
                ORDER BY 
                    atualizado_em ASC
                """)).fetchall()
        
        # # Traz os dados do banco para uma função específica
        # rows = db.session.execute(text("""
        #         SELECT 
        #             vinculo.id, 
        #             vinculo.vinculo, 
        #             servidor.cpf, 
        #             MAX(ocorrencia.atualizado_em) AS atualizado_em
        #         FROM SGDP_VINCULOS vinculo
        #         JOIN SGDP_SERVIDORES servidor ON servidor.id = vinculo.servidor_id
        #         LEFT JOIN SGDP_OCORRENCIAS ocorrencia ON ocorrencia.vinculo_id = vinculo.id
        #         LEFT JOIN SGDP_MODULACOES modulacao ON modulacao.vinculo_id = vinculo.id
        #         INNER JOIN SGDP_FUNCOES funcao ON funcao.id = modulacao.funcao_id
        #         WHERE
        #             vinculo.vinculo IS NOT NULL 
        #             AND (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE())
        #             AND modulacao.data_retirada IS NULL
        #             AND funcao.descricao LIKE '%Vigia%'
        #         GROUP BY
        #             vinculo.id, 
        #             vinculo.vinculo, 
        #             servidor.cpf
        #         ORDER BY 
        #             atualizado_em ASC
        #         """)).fetchall()

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for row in rows:
            list.append({"vinculo_id": row.id, "vinculo": row.vinculo, "cpf": row.cpf, "atualizado_em": row.atualizado_em})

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

            realizar_login(driver)

            acessar_rhnet(driver, portal="Expresso")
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


def buscar_afastamentos(rows: list, result_queue) -> None:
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
                ocorrencias_rhnet = buscar_ocorrencias_por_valor(driver, row.get("cpf"), row.get("vinculo"), exception=False)
                result_queue.put({"vinculo_id": row.get("vinculo_id"), "ocorrencias_rhnet": ocorrencias_rhnet})
                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"vinculo_id": row.get("vinculo_id"), "ocorrencias_rhnet": []})
                    break

                # Reinicia o driver para uma nova tentativa
                try:
                    acessar_rhnet(driver, portal="Expresso")
                except:
                    driver = finalizar_driver()

    # Finaliza o driver ao terminar o processamento
    driver = finalizar_driver()
    
    
def atualizar_db(result):
    """
    Atualiza os registros no banco de dados.
    """

    vinculo_id = result.get("vinculo_id")
    ocorrencias_rhnet = result.get("ocorrencias_rhnet")

    # Verifica se encontrou algum registro
    if not ocorrencias_rhnet:
        return

    # Busca os registros relacionados ao vínculo no banco
    ocorrencias_db = Ocorrencia.query.filter(Ocorrencia.vinculo_id == vinculo_id).all()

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
        
        # Inicia os processos para buscar os afastamentos
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_afastamentos, args=(chunk, result_queue))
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


