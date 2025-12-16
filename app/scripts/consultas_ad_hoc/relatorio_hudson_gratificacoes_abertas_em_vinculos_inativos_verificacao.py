# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para verificar se as ocorrências de gratificações em vínculos inativos estão atualizadas no banco de dados."""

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
    from app.models.base.Servidor import Servidor
    from app.models.base.Vinculo import Vinculo
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.db_utils import set_ultima_atualizacao
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.db import db
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.models.base.Servidor import Servidor
    from app.models.base.Vinculo import Vinculo
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.db_utils import set_ultima_atualizacao

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 10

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
                    v.id, 
                    v.vinculo, 
                    s.cpf, 
                    MAX(o.atualizado_em) AS atualizado_em
                FROM SGDP_SERVIDORES s
                JOIN SGDP_VINCULOS v ON s.id = v.servidor_id
                JOIN SGDP_CARGOS c ON c.id = v.cargo_id
                JOIN SGDP_CARGOS_GRUPOS cg ON cg.id = c.cargos_grupos_id
                JOIN SGDP_OCORRENCIAS o ON o.vinculo_id = v.id
                WHERE
                    v.data_fim < GETDATE()
                    AND c.descricao NOT LIKE '%ACERTO%'
                    AND o.data_de_invalidacao IS NULL
                    AND o.data_de_termino IS NULL
                    AND (o.tipo_de_ocorrencia LIKE '%Gratificação%'
                        OR o.tipo_de_ocorrencia LIKE 'Função Comissionada%')
                GROUP BY v.id, v.vinculo, s.cpf
                ORDER BY atualizado_em ASC
                """)).fetchall()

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
                    acessar_rhnet(driver, portal="Portal Goiás")
                except:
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
    processes = []
    for chunk in chunks:
        p = Process(target=buscar_afastamentos, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()
        
    logging.info("Atualização de ocorrências finalizada.")
    writer_process.join()
    set_ultima_atualizacao("SGDP_OCORRENCIAS")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    buscar_ocorrencias()


