# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""
    Script para buscar os detalhes das ocorrências de frequência que não aparecem na tabela de ocorrências.
    Os dados de horas e minutos são usados para popular a tabela do novo sistema de atestados.
"""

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
from datetime import datetime, timedelta, date
from calendar import monthrange
from collections import defaultdict

# Imports de terceiros
from sqlalchemy import or_, func, case, and_, Date, text, extract, literal_column, bindparam, exists, func, text
from sqlalchemy.orm import aliased, joinedload, selectinload, contains_eager
from flask import has_app_context
import unicodedata
from selenium.common.exceptions import TimeoutException

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))

# Imports locais
from app.config.db import db
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
from app.models.sistema_de_atestados.SolicitacaoVinculo import SolicitacaoVinculo
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.multiprocessing_utils import split_ordered_data
from app.utils.selenium_utils import *


from app.models.base.Referencia import Referencia
from app.models.base.Rubrica import Rubrica
from app.models.base.RubricaVinculo import RubricaVinculo


# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

NUM_MULTIPROCESS = 10

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def busca_vinculos_db():
    """
    Busca na tabela SGDP_OCORRENCIAS os vínculos distintos que tem ocorrências do tipo 'Justificativa da Ausência de Registro de Freqüência: Horas e Minutos' no ano de 2026.
    """
    
    # Busca vínculos únicos que tem ocorrências 'Justificativa da Ausência de Registro de Freqüência: Horas e Minutos' registaradas em 2026
    modulacao_valida = exists().where(
        and_(
            Modulacao.vinculo_id == Vinculo.id,
            or_(
                Modulacao.data_retirada.is_(None),
                Modulacao.data_retirada > datetime.now()
            )
        )
    )
    
    vinculos_ocorrencias = db.session.execute(
        db.select(Vinculo)
        .join(Vinculo.ocorrencias)
        .options(
            selectinload(Vinculo.modulacoes).joinedload(Modulacao.unidade),
            joinedload(Vinculo.servidor)
        )
        .where(
            Ocorrencia.tipo_de_ocorrencia.ilike("%Justificativa da Ausência de Registro de Freqüência: Horas e Minutos%"),
            Ocorrencia.data_de_inicio >= '2026-01-01',
            or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date()),
            modulacao_valida
        )
        .distinct()
    ).scalars().all()
        
    # Transforma em uma estrutura de dados que pode ser enviada entre processos
    list = [
        {
            "cpf": v.servidor.cpf,
            "vinculo": v.vinculo
        }
        for v in vinculos_ocorrencias if v.servidor
    ]
    
    return split_ordered_data(list, NUM_MULTIPROCESS)

def iniciar_driver():
    """
    Inicia o selenium e faz login indefinidamente.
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

def consultar_ocorrencias(driver: webdriver, vinculo: dict, exception: bool = True) -> list[dict]:
    """
    Consulta as ocorrências no RHNet.
    """
    
    # Muda para o frame do menu principal
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    
    # Seleciona a opção de consulta de ocorrências no menu principal
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
    
    # Busca o CPF
    send_keys(driver, (By.NAME, "CPF"), vinculo['cpf'])
    
    # Clica no botão consultar
    click(driver, (By.NAME, 'Consultar'))
    
    # Tenta selecionar o vínculo
    try:
        
        # Verifica se o select existe e está visível
        select_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, 'codVinculo'))
        ) 
        
        # Verifica se o select está habilitado. Pode estar desabilitado se o servidor possuir um único vínculo mostrado no RHNet
        if select_element.is_enabled():
            
            # Tenta selecionar o vínculo
            script = f"""
                try {{
                    var select = arguments[0];
                    var option = select.querySelector('option[value="{vinculo['vinculo']}"]');
                    
                    if (option) {{
                        select.value = "{vinculo['vinculo']}";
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
                    raise Exception(f"Vínculo {vinculo['vinculo']} não encontrado entre as opções do servidor {vinculo['cpf']}.")
                
                return []
        
        # Verifica o resultado real
        selected_value = driver.execute_script("return arguments[0].value;", select_element)
        if selected_value != str(vinculo['vinculo']):

            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()

                if exception:
                    raise Exception(f"Não foi possível selecionar o vínculo {vinculo['vinculo']} desejado para o servidor {vinculo['cpf']}.")
                
                return []

            # Verifica se a flag exception está ativa
            if exception:
                raise Exception(f"Não foi possível selecionar o vínculo {vinculo['vinculo']} desejado para o servidor {vinculo['cpf']}.")
            
            return []

    except Exception as e:

        # Verifica se a flag exception está ativa
        if exception:
            raise Exception(f"Erro ao selecionar vínculo {vinculo['vinculo']} do servidor {vinculo['cpf']}. Traceback: {str(e)}")
    
        return []
    
    # Consulta o vínculo selecionado
    click(driver, (By.NAME, "Consultar"))
    
    # Inicia o dicionário de detalhes
    detalhes_ocorrencias = defaultdict(dict)
    
    # Busca todas as justificativas de ausência horas-minutos de 2026 do vínculo
    xpath_justificativas = (
        '//tr['
            'td[contains(text(), "Justificativa da Ausência de Registro de Freqüência: Horas e Minutos")] '
            'and td[7][contains(text(), "2026")]'
        ']/td[1]/input'
    )
    
    total_justificativas = len(driver.find_elements(By.XPATH, xpath_justificativas))
    
    # Consulta as ocorrências cujo campo "Tipo de Ocorrência" é "Justificativa da Ausência de Registro de Freqüência: Horas e Minutos"
    for i in range(1, total_justificativas + 1):
        
        try:

            # Seleciona ocorrência
            click(driver, (By.XPATH, f'({xpath_justificativas})[{i}]'))

            # Clica no botão "Consultar" e troca para a nova janela
            driver.find_elements(By.NAME, 'Consultar')[1].click()
            switch_to_window(driver, -1)

            try:
                wait_for_staleness_or_timeout(driver, None, find(driver, (By.XPATH, '//input[@name="codigoTipoCurso"]')), 2)
                codigo_motivo = find(driver, (By.XPATH, '//input[@name="codigoTipoCurso"]')).get_attribute("value")

                if codigo_motivo in (['16', '17', '18', '19', '21']):

                    # Extrai os dados da tabela de horas e minutos
                    table_data = get_table_data(driver, (By.XPATH, '//*[@id="tabelaDadosAtraso"]/tbody'))

                    for row in table_data:
                        data_inicio = row[1]
                        horas = row[2]
                        minutos = row[3]

                        # Agrupa dinamicamente por [vinculo][data_de_inicio]
                        detalhes_ocorrencias[vinculo['vinculo']][data_inicio] = {
                            'horas': horas,
                            'minutos': minutos,
                            'codigo_motivo': codigo_motivo
                        }

            except Exception as e:
                print(f"Não foi possível coletar os dados de horas e minutos para o vinculo {vinculo['vinculo']}: {str(e)}")

        except Exception as e:
            print(f"Erro ao processar dados do vinculo {vinculo['vinculo']}: {str(e)}")

        # Volta para a tela de consulta
        try:

            # Clica em 'ok' para fechar os detalhes
            click(driver, (By.NAME, 'OK'))

            # Volta para a tela anterior e seleciona o menu principal
            switch_to_window(driver, 0)
            switch_to_frame(driver, (By.NAME, "principal"))

        except Exception as e:
            print(f"Erro ao voltar para janela principal: {str(e)}")

            # Força volta para janela principal
            try:
                driver.switch_to.window(driver.window_handles[0])
                switch_to_frame(driver, (By.NAME, "principal"))
            except:
                pass

    
    return detalhes_ocorrencias

def buscar_afastamento(vinculos: list, result_queue) -> None:
    """
    Função par buscar ocorrências no sistema do RHNet.
    """
    
    # Inicia a variável do driver
    driver = None
    
    # Percorre a lista de vinculos
    for vinculo in vinculos:
        
        tentativas = 0
        while True:
            
            try:
                
                # Inicia o driver do Chrome e realiza o login no sistema
                if not driver:
                    driver = iniciar_driver()
                    
                # Busca os afastamentos do servidor e envia para o banco de dados
                detalhes_ocorrencias = consultar_ocorrencias(driver, vinculo, exception=False)
                
                result_queue.put({"detalhes_ocorrencias": detalhes_ocorrencias})

                break
            
            except Exception as e:
                
                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    print(f"Falha após 5 tentativas: {e}")
                    result_queue.put({"row": vinculo})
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
    
    try:
        
        if result.get('detalhes_ocorrencias'):
            
            for vinculo, datas in result['detalhes_ocorrencias'].items():
                
                # Busca o objeto do Vínculo no banco para criar novos relacionamentos se necessário
                obj_vinculo = db.session.execute(db.select(Vinculo).where(Vinculo.vinculo == vinculo)).scalar_one_or_none()
                                
                for (data_de_inicio_str, tempo) in datas.items():
                                    
                    horas = int(tempo.get('horas', 0))
                    minutos = int(tempo.get('minutos', 0))
                    codigo_motivo = tempo.get('codigo_motivo')
                    
                    # Converte string 'DD/MM/YYYY' para objeto date
                    data_de_inicio = datetime.strptime(data_de_inicio_str, '%d/%m/%Y').date()

                    # Buscar registros na tabale SolicitacaoAtestado e SolicitacaoVinculo
                    solicitacao = db.session.execute(
                        db.select(SolicitacaoAtestado)
                        .join(SolicitacaoAtestado.solicitacao_vinculos)
                        .join(SolicitacaoVinculo.vinculo)
                        .where(
                            SolicitacaoAtestado.data_inicio == data_de_inicio,
                            Vinculo.vinculo == vinculo
                        )
                    ).scalar()

                    if not solicitacao:
                        if data_de_inicio.year == 2026:
                        
                            # SE REGISTRO NÃO EXISTE: Cria um novo registro no banco
                            solicitacao = SolicitacaoAtestado()

                            # Associa o novo registro ao vínculo encontrado
                            if obj_vinculo:
                                solicitacao_vinculo = SolicitacaoVinculo(vinculo=obj_vinculo)
                                solicitacao.solicitacao_vinculos.append(solicitacao_vinculo)

                            db.session.add(solicitacao)

                            # Cria o registro com os dados de detalhe
                            solicitacao.categoria = "ocorrencia"
                            solicitacao.codigo_ocorrencia = 242
                            solicitacao.data_inicio = data_de_inicio
                            solicitacao.status = "RHNet"
                            solicitacao.entrega_fora_do_prazo = 0
                            solicitacao.tempo_de_atestado = horas
                            solicitacao.minutos = minutos
                            solicitacao.tipo_periodo = "horas"
                            solicitacao.resposta_lancamento = {"codigo_motivo": codigo_motivo}

                            db.session.commit()
                    
                    elif solicitacao.categoria == "ocorrencia" and solicitacao.codigo_ocorrencia == 242:

                        solicitacao.categoria = "ocorrencia"
                        solicitacao.codigo_ocorrencia = 242
                        solicitacao.data_inicio = data_de_inicio
                        solicitacao.status = "RHNet"
                        solicitacao.entrega_fora_do_prazo = 0
                        solicitacao.tempo_de_atestado = horas
                        solicitacao.minutos = minutos
                        solicitacao.tipo_periodo = "horas"
                        solicitacao.resposta_lancamento = {"codigo_motivo": codigo_motivo}

                        db.session.commit()
        
    except Exception as e:
        print(f"Erro geral na função atualizar_db: {str(e)}")
        print(f"Tipo do resultado: {type(result)}")
        print(f"Conteúdo do resultado: {result}")
        
        db.session.rollback()
        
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

                # Continua tentando buscar resultado após exceção quando a aplicação busca uma lista vazia
                time.sleep(1)
                continue
        
def verificar_ocorrencia_de_afastamento():
    
    # Traz os registros do banco
    chunks = busca_vinculos_db()
    
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    processes = []
    for chunk in chunks:
        p = Process(target=buscar_afastamento, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()
        
    result_queue.put("DONE")
    writer_process.join()

if __name__ == "__main__":
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        verificar_ocorrencia_de_afastamento()