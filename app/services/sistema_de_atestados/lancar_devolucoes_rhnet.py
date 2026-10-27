from lib2to3.pgen2 import driver
import time
import os
import math
import logging
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.utils.selenium_utils import *
from app.utils.log_utils import registrar_log

# Imports de terceiros
from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from app.config.db import db
from datetime import datetime, timedelta


from app.models.base.CargoGrupo import CargoGrupo
from app.models.base.Cargo import Cargo
from app.models.base.Vinculo import Vinculo

def incluir_devolucoes_rhnet (devolucoes):

    with iniciar_chrome() as driver:

        try:
            quantidade_devolucoes_sucesso = 0

            realizar_login_portal_antigo_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

            acessar_rhnet(driver, "Portal")

            for devolucao in devolucoes:
                
                try:

                    driver.switch_to.default_content()
                    switch_to_frame(driver, (By.NAME, "principal"))

                    # Clica na opção "Frequeência" que aparece no submenu
                    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Pagamento Especial"]'))

                    # Clica no botão para abrir opções de códigos de Ocorrência de Pagamentos e Deduções Especiais
                    click_on_invisible_element(driver, (By.NAME, 'browser1'))
                    
                    # Troca para nova janela
                    switch_to_window(driver, -1)

                    wait_for_staleness_or_timeout(driver, None, find(driver, (By.XPATH, '//input[@name="selRegistro" and @value="146"]')), 2)

                    # Clica no registro identificando por nome e valor
                    click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="146"]'))

                    # Clica em "OK"
                    click_on_invisible_element(driver, (By.XPATH, '//input[@value="OK"]'))

                    # Exceção caso botão ok falhe
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        raise Exception(alert.text)

                    # Retorna para a tela anterior
                    switch_to_window(driver, 0)
                    switch_to_frame(driver, (By.NAME, "principal"))

                    # Preenche CPF
                    driver.find_element(By.NAME, "CPF").send_keys(devolucao['cpf'])

                    # Clica em "Incluir"
                    click_on_invisible_element(driver, (By.XPATH, '//input[@name="Consultar" and @value="Incluir"]'))

                    # Exceção caso botão Incluir falhe
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        raise Exception(alert.text)

                    # Busca o vinculo desejado
                    select_element = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "codVinculo")))

                    script = f"""try {{
                            var select = arguments[0];
                            var option = select.querySelector('option[value="{devolucao['vinculo_num']}"]');
                            
                            if (option) {{
                                select.value = "{devolucao['vinculo_num']}";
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

                    # Passa o elemento como argumento para garantir o escopo correto
                    success = driver.execute_script(script, select_element)
                    if not success:
                        raise Exception(f"Vínculo {devolucao['vinculo_num']} não encontrado nas opções")

                    driver.find_element(By.NAME, "codigoDiplomaLegal").send_keys('2')
                    driver.find_element(By.NAME, "numDiplomaLegal").send_keys('10448')
                    driver.find_element(By.NAME, "diaDL").send_keys('19')
                    driver.find_element(By.NAME, "mesDL").send_keys('04')
                    driver.find_element(By.NAME, "anoDL").send_keys('2024')

                    click_on_invisible_element(driver, (By.XPATH, "//tr[descendant::td[@class='tdRotulo' and normalize-space()='Rubrica:']]//input[@name='browser1']"))

                    # Troca para nova janela
                    switch_to_window(driver, -1)

                    nome_rubrica = next(iter(devolucao['jornadas_completas'][next(iter(devolucao['jornadas_completas']))]['rubricas']))

                    # Seleciona o tipo de rubrica da devolução
                    if nome_rubrica == "GRAT. DED. PLENA INTEGRAL - GDPI - LEI 21.316/2022":
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="1101041"]'))

                    elif nome_rubrica == "GRAT. ESTIMULO EFETIVA REGENCIA DE CLASSE - GEERC":
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="1101068"]'))

                    elif nome_rubrica == "GRAT. COORDENACAO PEDAGOGICA - GRATCP":
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="1101067"]'))

                    elif nome_rubrica == "AUX. ALIMENTACAO - SEDUC - AUT.":
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="1100879"]'))

                    elif nome_rubrica == "AUX. LOCOMOCAO - SEDUC/PM - LEI 23.167":
                        click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="1101164"]'))

                    # Clica em "OK"
                    click_on_invisible_element(driver, (By.XPATH, '//input[@value="OK"]'))
                            
                    # Exceção caso botão ok falhe
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        raise Exception(alert.text)
                            
                    # Retorna para a tela anterior
                    switch_to_window(driver, 0)
                    switch_to_frame(driver, (By.NAME, "principal"))

                    valor_parcela = 0

                    for mes, jornada in devolucao['jornadas_completas'].items():

                        mes, ano = mes.split('/')
                        
                        driver.find_element(By.NAME, "txtMesCompetencia").send_keys(mes)
                        driver.find_element(By.NAME, "txtAnoCompetencia").send_keys(ano)

                        valor_devolucao = jornada['rubricas'][next(iter(jornada['rubricas']))]['devolucao']

                        driver.find_element(By.NAME, "txtValorCompetencia").send_keys(valor_devolucao)
                        
                        valor_parcela = round(valor_parcela + valor_devolucao, 2)

                        click_on_invisible_element(driver, (By.XPATH, '//input[@value="Incluir"]'))

                    driver.find_element(By.NAME, "txtValorInformadoRubrica").send_keys(f"{valor_parcela:.2f}")
                    
                    atestados_consolidados = {}
                    for atestado in devolucao['atestados']:
                        atest_id = atestado['atestado_id']

                        if atest_id not in atestados_consolidados:
                            atestados_consolidados[atest_id] = {
                                'data_inicio': atestado['data_inicio'],
                                'tempo_horas_total': 0,
                                'tempo_minutos_total': 0
                            }

                        atestados_consolidados[atest_id]['tempo_horas_total'] += atestado.get('tempo_horas', 0)
                        atestados_consolidados[atest_id]['tempo_minutos_total'] += atestado.get('tempo_minutos', 0)
                        atestados_consolidados[atest_id]['completo'] = atestado.get('completo', False)

                    mensagem_atestados = 'Atestados contabilizados para cálculo da devolução:'
                    for atest_id, dados in atestados_consolidados.items():

                        total_minutos_geral = (dados['tempo_horas_total'] * 60) + dados['tempo_minutos_total']
                        horas_finais = total_minutos_geral // 60
                        minutos_finais = total_minutos_geral % 60

                        mensagem_atestados += f"\nAtestado de {horas_finais}:{minutos_finais:02d} do dia {dados['data_inicio']}."
                        
                        if not dados['completo']:
                            mensagem_atestados += " Atestado contabilizado parcialmente."

                    # Preenche o campo histórico com atestados utilizados
                    send_keys(driver, (By.NAME, "historico"), mensagem_atestados)

                    # # Clica em ok para finalizar a inclusão
                    click_on_invisible_element(driver, (By.XPATH, '//input[@name="OK" and @value="OK"]'))
                    
                    # Aguarda o alerta aparecer e captura a mensagem
                    WebDriverWait(driver, 10).until(EC.alert_is_present())
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        mensagem_alerta = alert.text
                        alert.accept()
                    
                    e_sucesso = "sucesso" in mensagem_alerta.lower()
                    
                    # Aceita mensagem de "Ocorrência não considerada para folha de pagamento..." e "Não é permitido lançar ocorrência..."
                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        if "não considerada para folha de pagamento" in alert.text.lower() or "Não é permitido" in alert.text.lower():
                            alert.accept()
                        else:
                            raise Exception(alert.text)

                    # Monta resposta do lançamento de acordo com o resultado
                    if e_sucesso:
                        quantidade_devolucoes_sucesso += 1
                        
                        resposta_lancamento = {
                            'devolucoes': {}
                        }
    
                        for mes_ano, detalhes in devolucao['jornadas_completas'].items():
                            resposta_lancamento['devolucoes'][detalhes['devolucao_id']] = detalhes
                            resposta_lancamento['devolucoes'][detalhes['devolucao_id']]['status_lancamento'] = 'sucesso'
                            resposta_lancamento['devolucoes'][detalhes['devolucao_id']]['mes_ano_referencia'] = mes_ano

                    else:
                        raise Exception(mensagem_alerta)

                    usuario = session["usuario"]["id"]

                    atualizar_registro(resposta_lancamento, usuario)
                    
                except Exception as e:
                    resposta_lancamento = {
                        'devolucoes': {}
                    }

                    for mes_ano, detalhes in devolucao['jornadas_completas'].items():
                        resposta_lancamento['devolucoes'][detalhes['devolucao_id']] = detalhes
                        resposta_lancamento['devolucoes'][detalhes['devolucao_id']]['status_lancamento'] = f'Erro de execução: {str(e)}'
                        resposta_lancamento['devolucoes'][detalhes['devolucao_id']]['mes_ano_referencia'] = mes_ano

                    usuario = session["usuario"]["id"]

                    atualizar_registro(resposta_lancamento, usuario)

                    if len(driver.window_handles) > 1:
                        driver.switch_to.window(driver.window_handles[1])
                        driver.close()

                        driver.switch_to.window(driver.window_handles[0])

                    if alert_is_present(driver):
                        alert = driver.switch_to.alert
                        alert.accept()

                    break
        
            return quantidade_devolucoes_sucesso
        
        except Exception as e:
            logging.error(f"Erro ao lançar atestados no RHNet: {e}")
            raise e

    

def atualizar_registro(resposta_lancamento, usuario):

    try:
        
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_atestados/resposta_devolucao',
            headers={"Content-Type": "application/json"},
            json={
                "resposta_lancamento": resposta_lancamento,
                "usuario": usuario
            })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
    
    except Exception as e:
        logging.error(f"Erro ao atualizar registro na API: {e}")