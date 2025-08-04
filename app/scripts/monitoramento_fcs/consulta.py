# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os detalhes das ocorrências de frequência que não aparecem durante na tabela de ocorrências sem a consulta individual após a filtragem pelo script filtrar_ocorrencias_lancadas.py."""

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
from datetime import datetime, timedelta

# Imports de terceiros
from sqlalchemy import text
from flask import has_app_context

# Imports locais
try:
    from app.config.db import db
    from app.models.sistema_de_frequencia.Devolucao import Devolucao
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.selenium_utils import *
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.db import db
    from app.models.sistema_de_frequencia.Devolucao import Devolucao
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.selenium_utils import *

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 5

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_registros_db():
    """
    Traz os registros do banco.
    """

    global num_processos

    def _buscar_registros_db():

        # Busca a data de fechamento da folha
        hoje = datetime.now()
        ultima = datetime.now() - timedelta(days=30)
        data_fechamento_folha = db.session.execute(text(f"""SELECT fechamento_real FROM SGDP_REFERENCIAS WHERE mes = {hoje.month} AND ano = {hoje.year}""")).first().fechamento_real
        data_fechamento_ultima_folha = db.session.execute(text(f"""SELECT fechamento_real FROM SGDP_REFERENCIAS WHERE mes = {ultima.month} AND ano = {ultima.year}""")).first().fechamento_real

        # Traz os dados do banco
        rows = db.session.execute(text("""
                SELECT DISTINCT
                    s.cpf,
                    v.vinculo,
                    o.identificador,
                    o.id as ocorrencia_id
                FROM SGDP_OCORRENCIAS o
                JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
                JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                WHERE v.data_fim IS NULL
                AND o.grupo_de_ocorrencia = 'Pagamentos e Deduções Especiais'
                AND o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                AND o.data_de_invalidacao IS NULL
                AND (o.detalhes IS NULL OR o.detalhes = '')
                ORDER BY s.cpf, v.vinculo
                """)).all()
        
        # Agrupa identificadores por vínculo
        grouped_data = {}
        for row in rows:
            if row.vinculo not in grouped_data:
                grouped_data[row.vinculo] = {
                    "cpf": row.cpf,
                    "vinculo": row.vinculo,
                    "identificadores": [],
                }
            grouped_data[row.vinculo]["identificadores"].append(row.identificador)

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for vinculo in grouped_data:
            list.append({"vinculo": grouped_data[vinculo]['vinculo'], "cpf": grouped_data[vinculo]['cpf'], "identificadores": grouped_data[vinculo]['identificadores']})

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


def consultar_ocorrencias(driver: webdriver, row: dict, exception: bool = True) -> list[dict]:
    """
    Consulta as ocorrências de frequência no RHNet.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    # Envia o CPF
    send_keys(driver, (By.NAME, "CPF"), row['cpf'])

    # Clica no botão de consultar
    click(driver, (By.NAME, 'Consultar'))

        # Tenta selecionar o vínculo
    try:

        # Verifica se o select existe e está visível
        select_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codVinculo")))
        
        # Verifica se o select está habilitado. Pode estar desabilitado se o servidor possuir um único vínculo mostrado no RHNet
        if select_element.is_enabled():
            
            # Tenta selecionar o vínculo
            script = f"""
                try {{
                    var select = arguments[0];
                    var option = select.querySelector('option[value="{row['vinculo']}"]');
                    
                    if (option) {{
                        select.value = "{row['vinculo']}";
                        // Dispara todos os eventos relevantes
                        var events = ['change', 'input', 'click'];
                        events.forEach(function(eventType) {{
                            var event = new Event(eventType, {{ bubbles: true }});
                            select.dispatchEvent(event);
                        }});
                        return true;
                    }}
                    return false;
                }} catch (e) {{
                    return false;
                }}
            """
            success = driver.execute_script(script, select_element)
            
            # Verifica o resultado retornado pelo JS
            if not success:

                # Verifica se a flag exception está ativa
                if exception:
                    raise Exception(f"Vínculo {row['vinculo']} não encontrado entre as opções do servidor {row['cpf']}.")
                
                return []
            
        # Verifica o resultado real
        selected_value = driver.execute_script("return arguments[0].value;", select_element)
        if selected_value != str(row['vinculo']):

            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()

                if exception:
                    raise Exception(f"Não foi possível selecionar o vínculo {row['vinculo']} desejado para o servidor {row['cpf']}.")
                
                return []

            # Verifica se a flag exception está ativa
            if exception:
                raise Exception(f"Não foi possível selecionar o vínculo {row['vinculo']} desejado para o servidor {row['cpf']}.")
            
            return []

    except Exception as e:

        # Verifica se a flag exception está ativa
        if exception:
            raise Exception(f"Erro ao selecionar vínculo {row['vinculo']} do servidor {row['cpf']}. Traceback: {str(e)}")
    
        return []
    
    # Consulta o vínculo selecionado
    click(driver, (By.NAME, "Consultar"))
    
    # Consulta as ocorrências
    detalhes_ocorrencia = {}
    for identificadores in row['identificadores']:
                # Abre a ocorrência
        click(driver, (By.XPATH, f'//td[contains(text(), "{identificadores}")]/preceding-sibling::td/input'))
        driver.find_elements(By.NAME, 'Consultar')[1].click()
        switch_to_window(driver, -1)

        # Busca os dados da ocorrência
        # table_data = get_table_data(driver, (By.ID, 'tabelaDadosAtraso'))

        cod_fc = driver.find_element(By.ID, 'codigoFuncaoComissionada').get_attribute('value')
        nome_fc = driver.find_element(By.ID, 'descricaoFuncaoComissionada').get_attribute('value')

        horas = 0
        minutos = 0
        # for tr in table_data:

        #     # Pula as linhas vazias de header
        #     if not tr:
        #         continue

        #     # Pega a quantidade de horas e minutos
        #     horas += int(tr[2])
        #     minutos += int(tr[3])

        # Retorna os detalhes da ocorrência
        detalhes_ocorrencia[identificadores] = {'horas': horas, 'minutos': minutos}
    
        # Volta para o RHNet
        click(driver, (By.NAME, 'OK'))
        switch_to_window(driver, 0)
        switch_to_frame(driver, (By.NAME, "principal"))

        # Retorna o resultado
        return detalhes_ocorrencia


    # Retorna os detalhes da ocorrência
    return detalhes_ocorrencia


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
                detalhes_ocorrencias = consultar_ocorrencias(driver, row, exception=False)
                result_queue.put({"detalhes_ocorrencias": detalhes_ocorrencias})
                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    result_queue.put({"row": row})
                    break

                # Reinicia o driver para uma nova tentativa
                try:
                    acessar_rhnet(driver)
                except:
                    driver = finalizar_driver()

def atualizar_db(result):
    """
    Atualiza os registros no banco de dados.
    """

    # Verifica se houve erro na consulta ao passar apenas row
    if result.get('row'):
        for identificador in result['row']['identificadores']:
            devolucao = Devolucao.query.filter(Devolucao.identificador == identificador).first()
            devolucao.observacao = "Erro durante a consulta da ocorrência."
            db.session.commit()
        return

    # Atualiza os dados do banco de dados com os detalhes das ocorrências
    for identificador in result['detalhes_ocorrencias']:
        devolucao = Devolucao.query.filter(Devolucao.identificador == identificador).first()
        devolucao.detalhes_ocorrencia = result['detalhes_ocorrencias'][identificador]
        devolucao.status = "Pendente de cálculo"
        devolucao.observacao = None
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
                result = result_queue.get()
                
                # Finaliza a função após sinal de finalização
                if result == "DONE":
                    return

                # Atualiza os dados do banco
                atualizar_db(result)
                
            except Empty:

                # Continua tentando buscar resultados após exceção quando a aplicação busca uma lista vazia
                time.sleep(1)
                continue

def verificar_ocorrencias_de_afastamento():

    # Traz os registros do banco
    logging.info("Carregando ocorrências de afastamento lançadas.")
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
        
    # Envia sinal de finalização
    logging.info("Atualização de vínculos finalizada.")
    result_queue.put("DONE")
    writer_process.join()


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        verificar_ocorrencias_de_afastamento()