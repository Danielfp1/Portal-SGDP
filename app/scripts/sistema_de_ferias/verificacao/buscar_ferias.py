# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) 

from app.models.base.Ferias import Ferias
from app.config.db import db
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from sqlalchemy import text
from datetime import datetime

# Imports locais
from app.config.config import create_context
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.rhnet_utils import acessar_rhnet, buscar_dados_ferias
from app.utils.multiprocessing_utils import split_ordered_data

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 5

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

# Função auxiliar para converter o formato da data
def formatar_data(data_str):
    if not data_str:
        return None  # Retorna None se a data estiver vazia ou não existir
    
    # Converte de dd/mm/yyyy para o objeto datetime e depois para yyyy-mm-dd
    return datetime.strptime(data_str, "%d/%m/%Y").strftime("%Y-%m-%d")


def registrar_processado(vinculo_id, situacao):
    """
    Grava o vínculo que já passou pela busca, com ou sem férias encontradas.
    """

    # Só o processo do result_writer escreve neste arquivo, então não há concorrência
    with open("tmp/buscar_ferias_processados.txt", "a", encoding="utf-8") as arquivo:
        arquivo.write(f"{vinculo_id};{situacao}\n")


def buscar_registros_db():
    """
    Traz os registros do banco.
    """
    global num_processos

    resultado = db.session.execute(text("""
    SELECT
        SGDP_VINCULOS.ID,
        SGDP_VINCULOS.VINCULO,
        SGDP_SERVIDORES.CPF
    FROM SGDP_VINCULOS
    JOIN SGDP_SERVIDORES ON SGDP_SERVIDORES.ID = SGDP_VINCULOS.SERVIDOR_ID
    LEFT JOIN SGDP_FERIAS ON SGDP_FERIAS.VINCULO_ID = SGDP_VINCULOS.ID 
    WHERE SGDP_VINCULOS.VINCULO IS NOT NULL
    AND SGDP_FERIAS.ID IS NULL
    AND (SGDP_VINCULOS.DATA_FIM > GETDATE() OR SGDP_VINCULOS.DATA_FIM IS NULL)
    """))

    rows = resultado.fetchall()

    # Lê quem já passou pela busca antes, para não repetir o vínculo que rodou e não tinha férias
    processados = set()
    if os.path.isfile("tmp/buscar_ferias_processados.txt"):
        with open("tmp/buscar_ferias_processados.txt", encoding="utf-8") as arquivo:
            processados = {linha.split(";")[0] for linha in arquivo}

    list_data = [
        {"vinculo_id": row[0], "vinculo": row[1], "cpf": row[2]}
        for row in rows
        if str(row[0]) not in processados
    ]

    return split_ordered_data(list_data, num_processos)


def iniciar_driver():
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


def finalizar_driver(driver):
    # Fecha o Chrome da instância recebida, senão a janela fica aberta a cada recuperação
    try:
        driver.quit()
    except Exception as e:
        pass
    return None


def buscar_periodos(rows: list, result_queue) -> None:
    driver = None
    for row in rows:
        tentativas = 0
        while True:
            try:
                if not driver:
                    driver = iniciar_driver()

                periodos = buscar_dados_ferias(driver, row.get("cpf"), row.get("vinculo"))
                result_queue.put({"vinculo_id": row.get("vinculo_id"), "periodos": periodos, "falhou": False})
                break
            except Exception as e:
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"vinculo_id": row.get("vinculo_id"), "periodos": [], "falhou": True})
                    break

                try:
                    if len(driver.window_handles) > 1:
                        driver.switch_to.window(driver.window_handles[1])
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])
                    acessar_rhnet(driver, portal="Goiás")
                except Exception as e:
                    driver = finalizar_driver(driver)


def atualizar_db(result):
    """
    Atualiza os registros no banco de dados usando db.session (SQL Server).
    """
    vinculo_id = result.get("vinculo_id")
    periodos = result.get("periodos", [])

    # O vínculo esgotou as cinco tentativas no RHNet e não trouxe dados para gravar
    if result.get("falhou"):
        logging.error(f"Vínculo {vinculo_id} falhou nas cinco tentativas no RHNet.")
        registrar_processado(vinculo_id, "falha_rhnet")
        return

    try:

        for periodo in periodos:
            periodo.pop("observacao", None)  # Remove a chave "observacao" se existir
            for gozo in periodo.get("gozos", []):
                existe_gozo = db.session.query(Ferias).filter_by(inicio_gozo=formatar_data(gozo.get("data_de_inicio_gozo")), vinculo_id=vinculo_id).first()
                
                if existe_gozo:
                    # Atualiza o registro existente
                    existe_gozo.inicio_aquisitivo = formatar_data(periodo.get("data_de_inicio"))
                    existe_gozo.fim_aquisitivo = formatar_data(periodo.get("data_de_termino"))
                    existe_gozo.parcela = periodo.get("numero_de_parcelas")
                    existe_gozo.atualizado_em = datetime.now()
                    
                else:
                    # Cria um novo registro
                    ferias = Ferias(
                        vinculo_id=vinculo_id,
                        inicio_aquisitivo=formatar_data(periodo.get("data_de_inicio")),
                        fim_aquisitivo=formatar_data(periodo.get("data_de_termino")),
                        inicio_gozo=formatar_data(gozo.get("data_de_inicio_gozo")),
                        fim_gozo=formatar_data(gozo.get("data_de_termino_gozo")),
                        parcela=periodo.get("numero_de_parcelas")
                    )
                    
                    db.session.add(ferias)
        # Comita todas as alterações com sucesso
        db.session.commit()
        registrar_processado(vinculo_id, "ok")

    except Exception as e:
        # Em caso de erro, desfaz tudo o que foi feito na transação corrente
        db.session.rollback()
        logging.error(f"Erro ao gravar as férias do vínculo {vinculo_id}: {e}")
        registrar_processado(vinculo_id, "falha_banco")

def result_writer(result_queue):
    """
    Processo dedicado a escrever no banco de dados dentro do contexto do App.
    """
    # Criamos o contexto do app diretamente dentro do processo filho
    app = create_context()
    
    # Agora ativamos o contexto normalmente
    with app.app_context():
        try:
            while True:
                try:
                    result = result_queue.get()
                    
                    if result == "DONE":
                        return
        
                    # Atualiza os dados do banco usando SQLAlchemy
                    atualizar_db(result)
                    
                except Empty:
                    time.sleep(1)
                    continue
        finally:
            # Remove a sessão ao finalizar o processo
            db.session.remove()


if __name__ == "__main__":

    # Cria o contexto do app principal apenas para buscar os registros iniciais
    app = create_context()

    with app.app_context():
        # Traz os registros do banco
        # chunks = pd.read_excel(r"C:\Users\04252235154\Downloads\Servidores_Excluir.xlsx")
        chunks = buscar_registros_db()
    
        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue,))
        writer_process.start()
        
        # Inicia o restante dos processos que extraem os dados do RHNet
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_periodos, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        for p in processes:
            p.join()
            
        # Envia sinal de finalização
        result_queue.put("DONE")
        writer_process.join()