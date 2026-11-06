import os
import logging
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from flask import session

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Importando os utilitários baseados no seu lancar_rhnet.py
from app.utils.rhnet_utils import acessar_rhnet
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.utils.selenium_utils import *

from app.utils.log_utils import registrar_log
from app.config.requests import requests_session

def incluir_licenca_premio_rhnet(data):
    """
    Função principal que itera sobre os processos e lança no RHNet.
    """
    with iniciar_chrome() as driver:
        try:
            quantidade_processos_sucesso = 0
            
            # Login no Expresso e acesso ao RHNet
            realizar_login_portal_antigo_with_credentials(
                driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso")
            )
            acessar_rhnet(driver, "Portal")
            
            for processo in data:
                
                cpf = processo.get('cpf')
                vinculo = processo.get('vinculo')
                inicio_gozo_str = processo.get('data_inicio_gozo')
                data_processo = datetime.strptime(processo.get('data_inicio'), '%d/%m/%Y')
                qtd_concedida = int(processo.get('qtd_meses_concedidos', 3))
                processo_sei = processo.get('processo')
                numero_requerimento = processo.get('respostas_automacoes').get('evento_requerimento')

                blocos_3_meses = qtd_concedida // 3
                meses_remanescentes = qtd_concedida % 3
                
                data_atual_gozo = datetime.strptime(inicio_gozo_str, '%d/%m/%Y')
                sucesso_total_vinculo = True
                
                for aux in range(blocos_3_meses):
                    try:
                        # Reseta para o frame principal
                        driver.switch_to.default_content()
                        switch_to_frame(driver, (By.NAME, "principal"))
                        
                        # Acessa Menu de Afastamento
                        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))
                        
                        # Chama a função auxiliar para preencher o formulário
                        mensagem_retorno = _preencher_formulario_licenca(
                            driver, cpf, vinculo, data_atual_gozo, data_processo, 
                            processo_sei, numero_requerimento, quantidade_meses=3
                        )
                        
                        if "sucesso" not in mensagem_retorno.lower():
                            sucesso_total_vinculo = False
                            _atualizar_status_banco(processo['id'], "Erro ao inserir RH")
                            break
                        
                        # Calcula a próxima data: adiciona 3 meses e 1 dia
                        data_atual_gozo = data_atual_gozo + relativedelta(months=3, days=1)
                        
                    except Exception as e:
                        sucesso_total_vinculo = False
                        _tratar_janelas_erro(driver)
                        break


                if sucesso_total_vinculo and meses_remanescentes > 0:
                    try:
                        driver.switch_to.default_content()
                        switch_to_frame(driver, (By.NAME, "principal"))
                        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))

                        mensagem_retorno = _preencher_formulario_licenca(
                            driver, cpf, vinculo, data_atual_gozo, data_processo, 
                            processo_sei, numero_requerimento, quantidade_meses=meses_remanescentes
                        )

                        if "sucesso" not in mensagem_retorno.lower():
                            sucesso_total_vinculo = False
                            _atualizar_status_banco(processo['id'], "Erro ao inserir RH (Dias remanescentes)")

                    except Exception as e:
                        sucesso_total_vinculo = False
                        _tratar_janelas_erro(driver)
                        break
                
                if sucesso_total_vinculo:
                    quantidade_processos_sucesso += 1
                    _atualizar_status_banco(processo['id'], "Ocorrência de afastamento incluída com sucesso.")
                    
                    # Chama a função para tirar print após o sucesso de todos os quinquênios
                    _tirar_print_consulta_ocorrencia(driver, cpf, vinculo, processo_sei, exception=False)

            return quantidade_processos_sucesso

        except Exception as e:
            logging.error(f"Erro fatal no Selenium ao lançar Licença Prêmio: {str(e)}")
            _tratar_janelas_erro(driver)


def _tratar_janelas_erro(driver):
    """Função auxiliar para limpar o estado em caso de erro na iteração."""
    if len(driver.window_handles) > 1:
        driver.switch_to.window(driver.window_handles[-1])
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
    if alert_is_present(driver):
        driver.switch_to.alert.accept()

def _preencher_formulario_licenca(driver, cpf, vinculo, data_inicio_gozo, data_processo, processo_sei, num_requerimento, quantidade_meses):
    """
    Função auxiliar que traduz a 'insercaoRH_AUX' do VBA.
    """
    # 1. Seleciona o Código 65 (Licença Prêmio)
    click_on_invisible_element(driver, (By.NAME, 'consultarTO'))
    switch_to_window(driver, -1)
    click_on_invisible_element(driver, (By.XPATH, '//input[@value="65"]'))
    click_on_invisible_element(driver, (By.XPATH, '//input[@value="ok" or @value="OK"]'))
    
    switch_to_window(driver, 0)
    switch_to_frame(driver, (By.NAME, "principal"))
    
    # 2. Preenche CPF e clica em Incluir/Avançar
    send_keys(driver, (By.NAME, "CPF"), cpf)
    
    click_on_invisible_element(driver, (By.XPATH, '//input[@type="button" and (@value="Incluir" or @name="ok")]'))
    
    if alert_is_present(driver):
        raise Exception(driver.switch_to.alert.text)

    # 3. Seleciona o Vínculo
    select_element = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "vinculo")))
    script_vinculo = """
        try {
            var select = arguments[0];
            var numeroProcurado = arguments[1].toString().trim();
            var optionEncontrada = null;
            for (var i = 0; i < select.options.length; i++) {
                var val = select.options[i].value.trim();
                var text = select.options[i].text.trim();
                if (val.startsWith(numeroProcurado) || text.includes(numeroProcurado)) {
                    optionEncontrada = select.options[i];
                    break;
                }
            }
            if (optionEncontrada) {
                select.value = optionEncontrada.value;
                ['change', 'input', 'click'].forEach(function(eventType) {
                    select.dispatchEvent(new Event(eventType, { bubbles: true }));
                });
                return true;
            }
            return false;
        } catch (e) { return false; }
    """
    if not driver.execute_script(script_vinculo, select_element, vinculo):
        raise Exception(f"Vínculo {vinculo} não encontrado.")

    # 4. Preenche Data de Início e Meses
    driver.find_element(By.NAME, "dataInicioDia").clear()
    driver.find_element(By.NAME, "dataInicioDia").send_keys(f"{data_inicio_gozo.day:02d}")
    driver.find_element(By.NAME, "dataInicioMes").clear()
    driver.find_element(By.NAME, "dataInicioMes").send_keys(f"{data_inicio_gozo.month:02d}")
    driver.find_element(By.NAME, "dataInicioAno").clear()
    driver.find_element(By.NAME, "dataInicioAno").send_keys(str(data_inicio_gozo.year))
    
    driver.find_element(By.NAME, "licencaPremioMeses").clear()
    driver.find_element(By.NAME, "licencaPremioMeses").send_keys(f"{quantidade_meses}")

    # 5. Chama Diploma Legal (Código 58 no VBA)
    driver.execute_script("chamaDiplomaLegal();")
    switch_to_window(driver, -1)
    click_on_invisible_element(driver, (By.XPATH, '//input[@value="codg_58"]'))
    click_on_invisible_element(driver, (By.XPATH, '//input[@value="ok" or @value="OK"]'))
    
    switch_to_window(driver, 0)
    switch_to_frame(driver, (By.NAME, "principal"))
    
    # 6. Preenche Dados do Diploma Legal e Histórico
    driver.find_element(By.NAME, "numDL").clear()
    driver.find_element(By.NAME, "numDL").send_keys(processo_sei)
    
    driver.find_element(By.NAME, "dataDLDia").clear()
    driver.find_element(By.NAME, "dataDLDia").send_keys(f"{data_processo.day:02d}")
    driver.find_element(By.NAME, "dataDLMes").clear()
    driver.find_element(By.NAME, "dataDLMes").send_keys(f"{data_processo.month:02d}")
    driver.find_element(By.NAME, "dataDLAno").clear()
    driver.find_element(By.NAME, "dataDLAno").send_keys(str(data_processo.year))
    
    driver.find_element(By.NAME, "historico").clear()
    driver.find_element(By.NAME, "historico").send_keys(f"Número do Evento do requerimento: {num_requerimento}")

    # 7. Salva a Ocorrência
    click_on_invisible_element(driver, (By.XPATH, '//input[@value="OK" or @value="ok"]'))
    
    WebDriverWait(driver, 10).until(EC.alert_is_present())
    alert = driver.switch_to.alert
    mensagem_alerta = alert.text
    alert.accept()

    if alert_is_present(driver):
        alert2 = driver.switch_to.alert
        if "ocorrência não considerada" in alert2.text.lower() or "não é permitido lançar" in alert2.text.lower():
            alert2.accept()
        else:
            raise Exception(alert2.text)

    return mensagem_alerta

def _tirar_print_consulta_ocorrencia(driver, cpf, vinculo, num_processo, exception: bool = True):
    """
    Acessa a tela de Consulta de Ocorrências e salva um print em formato PNG.
    """
    try:
        
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
        
        # Preenche filtro da consulta
        send_keys(driver, (By.NAME, "CPF"), cpf)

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
                        var option = select.querySelector('option[value="{vinculo}"]');
                        
                        if (option) {{
                            select.value = "{vinculo}";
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
                        raise Exception(f"Vínculo {vinculo} não encontrado entre as opções.")
                    
                    return []
            
            # Verifica o resultado real
            selected_value = driver.execute_script("return arguments[0].value;", select_element)
            if selected_value != str(vinculo):
    
                if alert_is_present(driver):
                    alert = driver.switch_to.alert
                    alert.accept()
    
                    if exception:
                        raise Exception(f"Não foi possível selecionar o vínculo {vinculo}.")
                    
                    return []
    
                # Verifica se a flag exception está ativa
                if exception:
                    raise Exception(f"Não foi possível selecionar o vínculo {vinculo}.")
                
                return []
    
        except Exception as e:
    
            # Verifica se a flag exception está ativa
            if exception:
                raise Exception(f"Erro ao selecionar vínculo {vinculo}. Traceback: {str(e)}")
        
            return []

        # Consulta o vínculo selecionado
        click(driver, (By.NAME, "Consultar"))

        # Busca todas as Licença-Prêmio lançadas na data atual
        hoje = datetime.today().strftime('%d/%m/%Y')
        xpath_lincencas = f'//tr[td[contains(text(), "Licença-Prêmio")] and td[6][contains(text(), "{hoje}")]]/td[1]/input'

        total_licencas = len(driver.find_elements(By.XPATH, xpath_lincencas))

        # Consulta as licenças lançadas e tira print da tela
        for i in range(1, total_licencas + 1):
            try:

                # Seleciona licença
                click(driver, (By.XPATH, f'({xpath_lincencas})[{i}]'))

                # Clica no botão "Consultar" e troca para a nova janela
                click(driver, (By.XPATH, '(//*[@name="Consultar"])[2]'))
                switch_to_window(driver, -1)

                try:
                    wait_for_staleness_or_timeout(driver, None, find(driver, (By.XPATH, '//input[@name="txtCodigoTipoOcorrencia"]')), 2)

                    # Define o caminho de salvamento do print
                    caminho_base = r"Z:\SUPGDP\SISTEMA_SGDP\licenca_premio\prints"

                    caminho_pasta = os.path.join(caminho_base, str(num_processo))
                    os.makedirs(caminho_pasta, exist_ok=True)

                    nome_arquivo = f"captura_de_tela_{i}.png"
                    caminho_completo = os.path.join(caminho_pasta, nome_arquivo)

                    driver.save_screenshot(caminho_completo)
                
                except Exception as e:
                    print(f"Erro na iteração {i}: {str(e)}")

            except Exception as e:
                print(f"Erro ao concultar licenças lançadas: {str(e)}")

            # Volta para a tela de consulta
            try:
    
                # Clica em 'ok' para fechar os detalhes
                click(driver, (By.NAME, 'ok'))
    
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
        
    except Exception as e:
        logging.error(f"Erro ao tirar print do processo {num_processo}: {str(e)}")

def _atualizar_status_banco(id_processo, status_msg):
    """
    Atualiza o banco de dados da aplicação através da API local.
    """
    try:
        requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_licencas/atualizar_status',
            headers={"Content-Type": "application/json"},
            json={
                "id": id_processo,
                "status": status_msg
            }
        )
    except Exception as e:
        logging.error(f"Falha ao atualizar status no BD para o processo {id_processo}: {str(e)}")