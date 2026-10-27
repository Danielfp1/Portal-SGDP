from lib2to3.pgen2 import driver
import time
import os
import math
import logging
from app.config.requests import requests_session
from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear, switch_to_window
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

def incluir_rhnet (data, folha_referencia):
    
    with iniciar_chrome() as driver:

        try:
            quantidade_solicitacoes_sucesso = 0
            
            # Acessar o sistema Expresso
            realizar_login_portal_antigo_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

            # Acessar o sistema RHNet
            acessar_rhnet(driver, "Portal")
            
            for solicitacao in data:
                respostas_vinculos = []
                codigos_processados = []
                
                for vinculo in solicitacao['vinculos']:
                    
                    resposta_existente = solicitacao.get('resposta_lancamento')
                    if isinstance(resposta_existente, dict) and "detalhes" in resposta_existente:
                        
                        ja_processado_sucesso = False
                       
                        # Procura se o vínculo atual já consta nos detalhes como "sucesso"
                        for item in resposta_existente.get("detalhes", []):
                            if str(item.get("vinculo_id")) == str(vinculo['id']) and item.get("resultado") == "sucesso":
                                respostas_vinculos.append(item)
                                ja_processado_sucesso = True
                                break
                        
                        # Pula o Selenium/RHNet para este vínculo
                        if ja_processado_sucesso:
                            continue
                    
                    try:
            
                        # Muda para o frame do menu principal
                        driver.switch_to.default_content()
                        switch_to_frame(driver, (By.NAME, "principal"))

                        if vinculo['codigo_ocorrencia'] == 242:
                            
                            # Clica na opção "Frequência" que aparece no submenu
                            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Frequência"]'))
                            
                            # Clica no botão para abrir opções de códigos de ocorrência
                            click_on_invisible_element(driver, (By.NAME, 'consultarTO'))
                            
                            # Troca para nova janela
                            switch_to_window(driver, -1)
                            
                            # Pesquisa código
                            driver.find_element(By.NAME, "filtroGridRh").send_keys(vinculo['codigo_ocorrencia'])
                            
                            # Clica no registro identificando por nome e valor
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="242"]'))
                            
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
                            driver.find_element(By.NAME, "CPF").send_keys(solicitacao['cpf'])
                            
                            # Clica em "Incluir"
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="ok" and @value="Incluir"]'))
                            
                            # Exceção caso botão Incluir falhe
                            if alert_is_present(driver):
                                alert = driver.switch_to.alert
                                raise Exception(alert.text)
                            
                            # Busca o vinculo desejado
                            select_element = WebDriverWait(driver, 10).until(
                                EC.presence_of_element_located((By.NAME, "vinculo"))
                            )
                            
                            script = f"""try {{
                                    var select = arguments[0];
                                    var option = select.querySelector('option[value="{vinculo['numero']}"]');
                                    
                                    if (option) {{
                                        select.value = "{vinculo['numero']}";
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
                                raise Exception(f"Vínculo {vinculo['numero']} não encontrado nas opções")
                            
                            # Seleciona o botão de motivo do abono de frequência
                            click_on_invisible_element(driver, (By.NAME, 'consultarMotivoAbonoFalta'))
                            
                            # Troca para nova janela
                            switch_to_window(driver, -1)
                            
                            # Pesquisa código
                            driver.find_element(By.NAME, "filtroGridRh").send_keys('18')
                            
                            # Seleciona código 18
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="codg_18"]'))
                            
                            # Clica em "OK"
                            click_on_invisible_element(driver, (By.XPATH, '//input[@value="OK"]'))
                            
                            # Exceção caso botão ok falhe
                            if alert_is_present(driver):
                                alert = driver.switch_to.alert
                                raise Exception(alert.text)
                            
                            # Retorna para a tela anterior
                            switch_to_window(driver, 0)
                            switch_to_frame(driver, (By.NAME, "principal"))
                            
                            # Seleciona o botão de diploma legal
                            click_on_invisible_element(driver, (By.NAME, 'consultarDL'))
                            
                            # Troca para nova janela
                            switch_to_window(driver, -1)
                            
                            # Seleciona 1-Lei
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="codg_1"]'))
                            
                            # Clica em "OK"
                            click_on_invisible_element(driver, (By.XPATH, '//input[@value="ok"]'))
                            
                            # Exceção caso botão ok falhe
                            if alert_is_present(driver):
                                alert = driver.switch_to.alert
                                raise Exception(alert.text)
                            
                            # Retorna para a tela anterior
                            switch_to_window(driver, 0)
                            switch_to_frame(driver, (By.NAME, "principal"))
                            
                            # Preenche o número da lei
                            driver.find_element(By.NAME, "numDL").send_keys('20756')
                            
                            # Preenche a data da lei
                            driver.find_element(By.NAME, "dataDLDia").send_keys('28')
                            driver.find_element(By.NAME, "dataDLMes").send_keys('01')
                            driver.find_element(By.NAME, "dataDLAno").send_keys('2020')
                            
                            # Preenche a data
                            driver.find_element(By.NAME, "txtDataInicioAtrasoDia").send_keys(solicitacao['data_inicio'][0:2])
                            driver.find_element(By.NAME, "txtDataInicioAtrasoMes").send_keys(solicitacao['data_inicio'][3:5])
                            driver.find_element(By.NAME, "txtDataInicioAtrasoAno").send_keys(solicitacao['data_inicio'][6:10])
                            
                            # Preenche horas e minutos
                            driver.find_element(By.NAME, "numHorasAtraso").send_keys(solicitacao['tempo_de_atestado'])
                            driver.find_element(By.NAME, "numMinutosAtraso").send_keys(solicitacao['minutos'])
                            
                            # Inclui a data e horas
                            click_on_invisible_element(driver, (By.XPATH, '//input[@value="Incluir"]'))
                            
                            # Preenche o campo histórico com mensagem padrão
                            driver.find_element(By.NAME, "historico").send_keys('ATESTADO DEVIDAMENTE JUSTIFICADO.')
                            
                            # Clica em ok para finalizar a inclusão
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
                                if "ocorrência não considerada para folha de pagamento" in alert.text.lower() or "Não é permitido lançar ocorrência" in alert.text.lower():
                                    alert.accept()
                                else:
                                    raise Exception(alert.text)
                            
                            respostas_vinculos.append({
                                "vinculo_id": str(vinculo['id']),
                                "vinculo": str(vinculo['numero']),
                                "cargo": str(vinculo['cargo']),
                                "resultado": "sucesso" if e_sucesso else "erro",
                                "mensagem": mensagem_alerta,
                                "usuario": session["usuario"]["id"],
                                "lancado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            })
                            codigos_processados.append(str(vinculo['codigo_ocorrencia']))
                            
                        else:
                            
                            # Clica na opção "Afastamento" que aparece no submenu
                            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))
                            
                            # Clica no botão para abrir opções de códigos de ocorrência
                            click_on_invisible_element(driver, (By.NAME, 'consultarTO'))
                            
                            # Troca para nova janela
                            switch_to_window(driver, -1)
                            
                            # Pesquisa código
                            driver.find_element(By.NAME, "filtroGridRh").send_keys(vinculo['codigo_ocorrencia'])
                            
                            # Clica no registro identificando por nome e valor
                            click_on_invisible_element(driver, (By.XPATH, f'//input[@name="selRegistro" and @value="{vinculo['codigo_ocorrencia']}"]'))
                            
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
                            driver.find_element(By.NAME, "CPF").send_keys(solicitacao['cpf'])
                            
                            # Clica em "Incluir"
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="ok" and @value="Incluir"]'))
                            
                            # Exceção caso botão Incluir falhe
                            if alert_is_present(driver):
                                alert = driver.switch_to.alert
                                raise Exception(alert.text)
                            
                            # Busca o vinculo desejado
                            select_element = WebDriverWait(driver, 10).until(
                                EC.presence_of_element_located((By.NAME, "vinculo"))
                            )
                            
                            script = """
                                try {
                                    var select = arguments[0];
                                    var numeroProcurado = arguments[1].toString().trim();
                                    var optionEncontrada = null;
                            
                                    // Percorre todas as opções do <select>
                                    for (var i = 0; i < select.options.length; i++) {
                                        var option = select.options[i];
                                        var val = option.value.trim();
                                        var text = option.text.trim();
                            
                                        // Checagem garantida:
                                        // 1. O value começa com o número (ex: "641836§4") OR
                                        // 2. O texto da option começa com o número (ex: "641836 - 18/05/2026...")
                                        if (val.startsWith(numeroProcurado) || text.startsWith(numeroProcurado)) {
                                            optionEncontrada = option;
                                            break;
                                        }
                                    }
                            
                                    if (optionEncontrada) {
                                        // Aplica o value exato do elemento encontrado
                                        select.value = optionEncontrada.value;
                            
                                        // Dispara os eventos JS para notificar os ouvintes do sistema (ex: atualizações via AJAX)
                                        ['change', 'input', 'click'].forEach(function(eventType) {
                                            var event = new Event(eventType, { bubbles: true });
                                            select.dispatchEvent(event);
                                        });
                                        return true;
                                    }
                                    return false;
                                } catch (e) {
                                    return false;
                                }
                            """

                            # Passa o elemento como argumento para garantir o escopo correto
                            success = driver.execute_script(script, select_element, vinculo['numero'])
                            if not success:
                                raise Exception(f"Vínculo {vinculo['numero']} não encontrado nas opções")
                            
                            # Preenche a data de início
                            driver.find_element(By.NAME, "dataInicioDia").send_keys(solicitacao['data_inicio'][0:2])
                            driver.find_element(By.NAME, "dataInicioMes").send_keys(solicitacao['data_inicio'][3:5])
                            driver.find_element(By.NAME, "dataInicioAno").send_keys(solicitacao['data_inicio'][6:10])
                            
                            data_termino = calcular_data_termino(solicitacao['data_inicio'], int(solicitacao['tempo_de_atestado']), solicitacao['tipo_periodo'], solicitacao['carga_horaria'])
                            
                            # Preenche a data de término
                            driver.find_element(By.NAME, "dataTerminoDia").send_keys(data_termino[0:2])
                            driver.find_element(By.NAME, "dataTerminoMes").send_keys(data_termino[3:5])
                            driver.find_element(By.NAME, "dataTerminoAno").send_keys(data_termino[6:10])
                                                        
                            # Seleciona o botão de diploma legal
                            click_on_invisible_element(driver, (By.NAME, 'consultarDL'))
                            
                            # Troca para nova janela
                            switch_to_window(driver, -1)
                            
                            # Seleciona 1-Lei
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="selRegistro" and @value="codg_1"]'))
                            
                            # Clica em "OK"
                            click_on_invisible_element(driver, (By.XPATH, '//input[@value="ok"]'))
                            
                            # Exceção caso botão ok falhe
                            if alert_is_present(driver):
                                alert = driver.switch_to.alert
                                raise Exception(alert.text)
                            
                            # Retorna para a tela anterior
                            switch_to_window(driver, 0)
                            switch_to_frame(driver, (By.NAME, "principal"))
                            
                            # Preenche o número da lei
                            driver.find_element(By.NAME, "numDL").send_keys('20756')
                            
                            # Preenche a data da lei
                            driver.find_element(By.NAME, "dataDLDia").send_keys('28')
                            driver.find_element(By.NAME, "dataDLMes").send_keys('01')
                            driver.find_element(By.NAME, "dataDLAno").send_keys('2020')
                            
                            # Preenche o campo histórico com mensagem padrão
                            driver.find_element(By.NAME, "historico").send_keys('ATESTADO DEVIDAMENTE JUSTIFICADO.')
                            
                            # Clica em ok para finalizar a inclusão
                            click_on_invisible_element(driver, (By.XPATH, '//input[@name="ok" and @value="OK"]'))
                            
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
                                if "ocorrência não considerada para folha de pagamento" in alert.text.lower() or "Não é permitido lançar ocorrência" in alert.text.lower():
                                    alert.accept()
                                else:
                                    raise Exception(alert.text)
                            
                            respostas_vinculos.append({
                                "vinculo_id": str(vinculo['id']),
                                "vinculo": str(vinculo['numero']),
                                "cargo": str(vinculo['cargo']),
                                "resultado": "sucesso" if e_sucesso else "erro",
                                "mensagem": mensagem_alerta,
                                "usuario": session["usuario"]["id"],
                                "lancado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            })
                            codigos_processados.append(str(vinculo['codigo_ocorrencia']))
                            
                        
                    except Exception as e:
                        respostas_vinculos.append({
                            "vinculo_id": str(vinculo['id']),
                            "vinculo": str(vinculo['numero']),
                            "cargo": str(vinculo['cargo']),
                            "resultado": "erro",
                            "mensagem": f"Erro de execução: {str(e)}",
                            "usuario": session["usuario"]["id"],
                            "lancado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })

                        if len(driver.window_handles) > 1:
                            driver.switch_to.window(driver.window_handles[1])
                            driver.close()

                            driver.switch_to.window(driver.window_handles[0])

                        if alert_is_present(driver):
                            alert = driver.switch_to.alert
                            alert.accept()

                        break
                
                total_vinculos = len(solicitacao['vinculos'])
                qtd_sucessos = sum(1 for item in respostas_vinculos if item['resultado'] == 'sucesso')
                
                # Define o status de execução geral
                if qtd_sucessos == total_vinculos:
                    status_execucao = "sucesso"
                    status_final = "RHNet"
                    quantidade_solicitacoes_sucesso += 1
                elif qtd_sucessos > 0:
                    status_execucao = "parcial"
                    status_final = "Aguardando"
                else:
                    status_execucao = "erro"
                    status_final = "Aguardando"
    
                # Estrutura final do JSON que será salvo no banco
                resposta_lancamento_json = {
                    "status_execucao": status_execucao,
                    "detalhes": respostas_vinculos,
                    "cpf": solicitacao['cpf']
                }
                
                prioridades = ['242', '284', '285', '57']
                codigo_ocorrencia = next((c for c in prioridades if c in codigos_processados), None)
                
                atualizar_registro(solicitacao['id'], resposta_lancamento_json, status_final, codigo_ocorrencia, folha_referencia)
                
            return quantidade_solicitacoes_sucesso
        
        except Exception as e:
            logging.error(f"Erro ao lançar atestados no RHNet: {e}")
            raise e
            
def atualizar_registro(id, resposta_lancamento, status, codigo_ocorrencia, folha_referencia):
    try:
        
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_atestados/resposta_automacao',
            headers={"Content-Type": "application/json"},
            json={
                "id": id,
                "resposta_lancamento": resposta_lancamento,
                "status": status,
                "codigo_ocorrencia": codigo_ocorrencia,
                "folha_referencia": folha_referencia
            })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
        
        # Registra o log 
        if isinstance(resposta_lancamento, dict) and resposta_lancamento.get('status_execucao') == 'sucesso':
            registrar_log('info', f'Foi incluída a ocorrência da solicitação de atestado de ID {id}.')
    
    except Exception as e:
        logging.error(f"Erro ao atualizar registro na API: {e}")

def calcular_data_termino(data_inicio, tempo_de_atestado, tipo_periodo, carga_horaria):
    
    try:
        parsed_date = datetime.strptime(data_inicio, '%d/%m/%Y')

        if tipo_periodo in ('dia', 'dias'):
            dia_para_adicionar = tempo_de_atestado - 1
        else:
            dia_para_adicionar = math.ceil((tempo_de_atestado / int(float(carga_horaria)/5))) - 1

        return (parsed_date + timedelta(days=dia_para_adicionar)).strftime('%d/%m/%Y')
    
    except Exception as e:
        logging.error(f"Erro ao calcular data de término do atestado: {e}")