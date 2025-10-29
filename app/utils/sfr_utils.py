# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date
import os
import time

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.config.socketio import socketio
from app.utils.exceptions import ErroTirarPrintContracheque
from app.utils.selenium_utils import *
from app.utils.rhnet_utils import *
from app.utils.formatacoes_utils import formatar_cpf
from app.config.requests import requests_session

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def acessar_sfr(driver: webdriver.Chrome, portal: str = "Expresso"):
    """
    Acessa o sistema SFR com uma instância do WebDriver já logada.
    """
    try:

        # Acessa a página do expresso
        driver.get("https://aplicacoes.expresso.go.gov.br/") if portal == "Expresso" else driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

        # Entra no sistema SFR
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="SFR"]'))
    
    except Exception as e:
        raise Exception(f"Erro ao acessar o SFR: {str(e)}")


def buscar_dados_sfr(driver: webdriver, cpf: str, exception: bool = True):
    """
    Retorna um dicionário com os dados do servidor no SFR.
    """

    try:

        # Acessa a página
        driver.switch_to.default_content()
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dados do Servidor"]'))
        switch_to_frame(driver, (By.NAME, "principal"))

        # Busca os dados
        send_keys(driver, (By.ID, "formulario:campoCpfServidor"), cpf)
        click(driver, (By.ID, "formulario:botaoPesquisarServidor"))

        # Verifica por alerta
        if alert_is_present(driver):
            alerta = driver.switch_to.alert
            text = alerta.text
            alerta.accept()
            return {"observacao": text}

        # Dados da página
        situacao_funcional_element = get_selected_option(driver, (By.NAME, "formulario:j_id20"))
        situacao_funcional = situacao_funcional_element.text if situacao_funcional_element else None

        regime_element = get_selected_option(driver, (By.ID, "formulario:regime"))
        regime = regime_element.text if regime_element else None
        
        tipo_element = get_selected_option(driver, (By.NAME, "formulario:tipo"))
        tipo = tipo_element.text if tipo_element else None

        ch_diaria = driver.find_element(By.ID, "formulario:cargaHorariaDiaria").get_attribute('value')
        ch_semanal = driver.find_element(By.ID, "formulario:cargaHorariaSemanal").get_attribute('value')
        dispensa_de_ponto = driver.find_element(By.ID, "formulario:j_id95").get_attribute('value')

        nivel_de_acesso_element = get_selected_option(driver, (By.NAME, "formulario:j_id87"))
        nivel_de_acesso = nivel_de_acesso_element.text if nivel_de_acesso_element else None

        perfil_para_ocorrencia_element = get_selected_option(driver, (By.NAME, "formulario:j_id91"))
        perfil_para_ocorrencia = perfil_para_ocorrencia_element.text if perfil_para_ocorrencia_element else None

        cargos_data = get_table_data(driver, (By.ID, "formulario:tabelaServidorPessoa:tbody_element"))
        cargos_formatted = [{"cargo": cargo[0], "inicio": cargo[1], "termino": cargo[2]} for cargo in cargos_data] if cargos_data != [['']] else None

        lotacoes_data = get_table_data(driver, (By.ID, "formulario:tabelaServidorUnidade:tbody_element"))
        lotacoes_formatted = [{"orgao": lotacao[0], "unidade": lotacao[1], "inicio": lotacao[2], "termino": lotacao[3]} for lotacao in lotacoes_data] if lotacoes_data != [['']] else None

        tabelas_data = get_table_data(driver, (By.ID, "formulario:gridTabela:tbody_element"))
        tabelas_formatted = [{"codigo": tabela[0], "tabela": tabela[1], "valida_a_partir_de": tabela[2]} for tabela in tabelas_data] if tabelas_data != [['']] else None

        try:
            maquinas = driver.execute_script("""
                return Array.from(arguments[0].querySelectorAll('tr'))
                    .filter(row => {
                        const checkbox = row.querySelector('input[type="checkbox"]');
                        return checkbox && checkbox.checked;
                    })
                    .map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))
                    .flat();
            """, driver.find_element(By.ID, "formulario:tabelaLocaisRegistro:tbody_element"))
        except NoSuchElementException:
            maquinas = []

        # Limpa antes de continuar a busca
        click_on_invisible_element(driver, (By.ID, "formulario:botaoLimpar"))
        return {
            "situacao_funcional": situacao_funcional,
            "regime": regime,
            "tipo": tipo,
            "cargos": cargos_formatted,
            "lotacoes": lotacoes_formatted,
            "ch_diaria": ch_diaria,
            "ch_semanal": ch_semanal,
            "dispensa_de_ponto": dispensa_de_ponto,
            "nivel_de_acesso": nivel_de_acesso,
            "perfil_para_ocorrencia": perfil_para_ocorrencia,
            "maquinas": maquinas,
            "tabelas": tabelas_formatted
        }
    
    except Exception as e:

        if exception:
            raise Exception(f"Erro ao buscar dados do CPF {cpf}: {str(e)}")
        
        return []


def consultar_cpf_no_sfr(driver: webdriver, cpf: str):
    """
    Consulta um CPF no SFR e retorna a observação caso haja algum problema.
    """

    # Acessa a página
    acessar_sfr(driver, portal='Portal Antigo')
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dados do Servidor"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    send_keys(driver, (By.ID, "formulario:campoCpfServidor"), cpf)
    click(driver, (By.ID, "formulario:botaoPesquisarServidor"))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        raise Exception(text)
    

def salvar_e_reconsultar_cpf_no_sfr(driver: webdriver, cpf: str):
    """
    Reconsulta um CPF no SFR e retorna a observação caso haja algum problema.
    """

    # Clica em salvar
    click_on_invisible_element(driver, (By.ID, "formulario:botaoIncluir"))

    # Verifica o alerta
    alerta = driver.switch_to.alert
    text = alerta.text
    alerta.accept()
    if text != "Servidor salvo com sucesso!":
        raise Exception(f"Erro ao salvar dados do servidor: {text}")
    
    # Reconsulta o servidor
    consultar_cpf_no_sfr(driver, cpf)


def incluir(driver: webdriver, cpf: str, regime: str, tipo: str, situacao_funcional: str, data_de_inicio: str, cargo: str, carga_horaria_diaria: str, carga_horaria_semanal: str, nivel_de_acesso: str, perfil_para_ocorrencia: str, lotacao: str, maquinas_de_ponto: list, tabela_de_horarios: str, dispensa_de_ponto: str) -> None:
    """
    Inclui um servidor no SFR.
    """

    try:

        # Consulta o CPF no SFR
        consultar_cpf_no_sfr(driver, cpf)

    except Exception as e:

        # Verifica se é necessário cadastrar no portal
        if "é necessário criar um usuário no portal." in str(e):
            acessar_rhnet(driver, portal='Antigo')
            dados_cadastro = consulta_servidor_pensionista_previdenciario(driver, cpf)
            cadastrar_no_portal(dados_cadastro)
            consultar_cpf_no_sfr(driver, cpf)
        else:
            raise e
    
    # Altera o regime, tipo, situação funcional e nível de acesso
    select_option(driver, (By.ID, "formulario:regime"), regime)
    select_option(driver, (By.NAME, "formulario:tipo"), tipo)
    select_option(driver, (By.NAME, "formulario:j_id20"), situacao_funcional)
    select_option(driver, (By.NAME, "formulario:j_id87"), nivel_de_acesso)
    select_option(driver, (By.NAME, "formulario:j_id91"), perfil_para_ocorrencia)

    # Adiciona o cargo na data de início
    reload_checker = driver.find_element(By.ID, "formulario:tabelaServidorPessoa:tbody_element")
    select_option(driver, (By.ID, "formulario:comboCargos"), cargo)
    send_keys(driver, (By.ID, "formulario:dataInicioCargo"), data_de_inicio)
    click(driver, (By.ID, "formulario:btnAdicionarCargo"))
    
    # Espera a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        if text != "Cargo já adicionado na data de início informada." and\
        text != "O cargo atual é o mesmo.":
            raise Exception(f"Erro ao adicionar o cargo: {text}")

    # Insere a carga horária diária e semanal
    send_keys(driver, (By.ID, "formulario:cargaHorariaDiaria"), carga_horaria_diaria)
    send_keys(driver, (By.ID, "formulario:cargaHorariaSemanal"), carga_horaria_semanal)

    # Salva e busca novamente os dados para confirmar
    salvar_e_reconsultar_cpf_no_sfr(driver, cpf)

    # Adiciona a lotação na data de início
    reload_checker = driver.find_element(By.ID, "formulario:tabelaServidorUnidade:tbody_element")
    send_keys(driver, (By.ID, "formulario:campoCodigoUnidade"), lotacao)
    send_keys(driver, (By.ID, "formulario:dataInicioUnidade"), data_de_inicio)
    proximaLotacao = Select(driver.find_element(By.ID, "formulario:unidadeAdministrativa")).first_selected_option.text # Pega o nome da lotação para verificação posterior
    click(driver, (By.ID, "formulario:btnAdicionar"))

    # Espera a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        if text == "Servidor já alocado na unidade informada.":
            pass
        elif text != "Servidor já alocado em uma unidade na data de início informada.": # Verifica se é a mesma unidade
            lotacaoAtual = driver.find_element(By.XPATH, "//*[@id='formulario:tabelaServidorUnidade:tbody_element']/tr[1]/td[2]").text
            if proximaLotacao not in lotacaoAtual:
                raise Exception(f"Erro ao adicionar a lotação: {text}")
        else:
            raise Exception(f"Erro ao adicionar a lotação: {text}")

    # Seleciona as máquinas de ponto
    qtd_maquinas = 0
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

    tabela_maquinas = driver.find_element(By.ID, "formulario:tabelaLocaisRegistro:tbody_element")
    inputs = tabela_maquinas.find_elements(By.TAG_NAME, "input")
    for input_element in inputs:
        if input_element.is_selected():
            driver.execute_script("arguments[0].click();", input_element) # Desmarca todas as máquinas

    if not (maquinas_de_ponto == [] or maquinas_de_ponto == ['']):
        for maquina in maquinas_de_ponto:
            maquina_elements = driver.find_elements(By.XPATH, f"//span[contains(text(), '{maquina}')]")
            for maquina_element in maquina_elements:
                parent_element = maquina_element.find_element(By.XPATH, "..")
                input_child = parent_element.find_element(By.TAG_NAME, "input")
                driver.execute_script("arguments[0].click();", input_child)
                qtd_maquinas += 1
            time.sleep(0.1)

    if qtd_maquinas == 0 and not dispensa_de_ponto:
        raise Exception("Máquinas de ponto não encontradas.")
    
    # Salva e busca novamente os dados para confirmar
    salvar_e_reconsultar_cpf_no_sfr(driver, cpf)
    
    # Insere a tabela de horários
    reload_checker = driver.find_element(By.ID, "formulario:gridTabela:tbody_element")
    send_keys(driver, (By.ID, "formulario:numeroHorario"), tabela_de_horarios)
    send_keys(driver, (By.ID, "formulario:campoDataInicio"), data_de_inicio)
    click(driver, (By.ID, "formulario:j_id114"))

    # Confirma 
    if driver.switch_to.alert.text == "Não será possível desfazer essa operação. Deseja prosseguir com a atribuição da tabela?":
        driver.switch_to.alert.accept()

    # Espera a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        if text != "O horário já está sendo utilizado por este servidor." and "A data inicial deve ser maior que" not in text:
            raise Exception(f"Erro ao adicionar a tabela de horários: {text}")


def dispensar(driver: webdriver, cpf: str, data_de_inicio: str) -> None:
    """
    Dispensa o servidor de bater ponto.
    """

    # Acessa a página
    acessar_sfr(driver, portal='Portal Antigo')
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dispensa de Ponto"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    reload_checker = driver.find_element(By.ID, "descricao")
    send_keys(driver, (By.ID, "formulario:cpf"), cpf)
    click(driver, (By.XPATH, "//input[@value='Consultar']"))

    # Aguarda a consulta do servidor
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        raise Exception(text)

    # Clica em Incluir
    click_on_invisible_element(driver, (By.XPATH, "//input[@value='Incluir']"))

    # Opções da inclusão
    send_keys(driver, (By.NAME, "formulario:dataInicio"), data_de_inicio)
    click(driver, (By.NAME, "formulario:j_id19"))
    send_keys(driver, (By.NAME, "formulario:j_id21"), "UNIDADE SEM PONTO ELETRÔNICO IMPLANTADO")
    select_option(driver, (By.NAME, "formulario:comboMotivos"), "IBERAÇÃO DO PONTO ELETRÔNICO AO SERVIDOR LOTADO EM UNIDADE ADMINISTRATIVA ONDE NÃO EXISTA PONTO ELETRÔNICO IMPLANTADO")
    click(driver, (By.NAME, "formulario:j_id25"))

    # Verifica se registrou corretamente
    if driver.switch_to.alert.text == "Registro incluido com sucesso!":
        driver.switch_to.alert.accept()
    elif driver.switch_to.alert.text == "Servidor já possui uma dispensa aberta (sem data de termino).":
        driver.switch_to.alert.accept()
    else:
        raise Exception(driver.switch_to.alert.text)

def remover_dispensa(driver: webdriver, cpf: str, data_de_termino: str) -> None:
    """
    Remove a dispensa de ponto do servidor.
    """

    # Acessa a página
    acessar_sfr(driver, portal='Portal Antigo')
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Dispensa de Ponto"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    reload_checker = driver.find_element(By.ID, "descricao")
    send_keys(driver, (By.ID, "formulario:cpf"), cpf)
    click(driver, (By.XPATH, "//input[@value='Consultar']"))

    # Aguarda a consulta do servidor
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        raise Exception(text)

    # Verifica se o servidor possui dispensa
    if driver.find_elements(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr[1]/td[3]") == []:
        raise Exception("Servidor não possui dispensa de ponto.")

    # Adiciona a data de término, se não tiver
    elif driver.find_element(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[3]").text == "":
        driver.find_element(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[5]/a/img").click()
        driver.find_element(By.NAME, "formulario:dataTermino").send_keys(data_de_termino)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        driver.find_element(By.NAME, "formulario:j_id25").click()
        driver.switch_to.alert.accept()

    # Verifica se já possui data de término
    else:
        raise Exception("Já possui dispensa de " + driver.find_element(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[2]").text + " até " + driver.find_element(By.XPATH, "/html/body/div[1]/form/div/center/table/tbody/tr/td/div[2]/table/tbody/tr/td[3]").text)
    

def gerenciar_acessos(driver: webdriver, cpf: str, perfis_para_adicionar: list = [], perfis_para_remover: list = []) -> None:
    """
    Concede acesso ao SFR para o servidor.
    """

    # Acessa a página
    driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="PORTAL"]'))
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Manutenção de Usuários"]'))

    # Busca o servidor
    send_keys(driver, (By.XPATH, "/html/body/div[3]/fieldset/form/div/table/tbody/tr/td[2]/div/input"), formatar_cpf(cpf))
    click(driver, (By.XPATH, "/html/body/div[3]/fieldset/form/div/button[1]"))
    time.sleep(1)
    
    # Verifica se o usuário foi encontrado
    if driver.find_element(By.ID, "modal-alert-text").text == "Usuário não encontrado.":
        click(driver, (By.XPATH, "/html/body/div[1]/div/div[1]/button"))
        raise Exception("Usuário não encontrado.")

    # Acessa a aba de acessos
    click(driver, (By.XPATH, "/html/body/div[3]/fieldset/form/div/button[1]"))
    select_option(driver, (By.NAME, "Perfis_length"), "100")

    # Adiciona os perfis
    for perfil in perfis_para_adicionar:
        send_keys(driver, (By.NAME, "txtCodigo"), perfil)
        click(driver, (By.XPATH, "//*[@value='Adicionar']"))
        time.sleep(1)
        click(driver, (By.XPATH, '//*[@id="modal-alert"]/div[1]/button'))

    # Remove os perfis, se possuir
    for perfil in perfis_para_remover:
        if click(driver, (By.XPATH, f"//td[contains(text(), '{perfil}')]/../td[5]/button"), retries=1, exception=False, verbose=False):
            click(driver, (By.ID, 'btnSimConfirm'))
            time.sleep(1)
            click(driver, (By.XPATH, '//*[@id="modal-alert"]/div[1]/button'))


def excluir(driver: webdriver, cpf: str, data_de_termino: str, inativo_exception: bool = True):
    """
    Exclui um servidor do SFR.
    """

    # Consulta o CPF no SFR
    consultar_cpf_no_sfr(driver, cpf)

    # Verifica se já se encontra inativo pela situação funcional
    situacao_funcional_element = get_selected_option(driver, (By.NAME, "formulario:j_id20"))
    situacao_funcional = situacao_funcional_element.text if situacao_funcional_element else None
    if situacao_funcional == "Inativo":
        if inativo_exception:
            raise Exception("Servidor já se encontra inativo no SFR.")
        else:
            return

    # Seleciona a lotação
    reload_checker = driver.find_element(By.ID, "formulario:tabelaServidorUnidade:tbody_element")
    click(driver, (By.NAME, "formulario:tabelaServidorUnidade:0:0:j_id76"))

    # Aguarda a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Adiciona a data de término
    send_keys(driver, (By.NAME, "formulario:dataTerminoUnidade"), data_de_termino)
    reload_checker = driver.find_element(By.ID, "formulario:tabelaServidorUnidade:tbody_element")
    click(driver, (By.ID, "formulario:btnAdicionar"))

    # Aguarda a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Seleciona a situação funcional
    select_option(driver, (By.NAME, "formulario:j_id20"), "Inativo")

    # Salva
    click_on_invisible_element(driver, (By.ID, "formulario:botaoIncluir"))

    # Verifica o alerta
    alerta = driver.switch_to.alert
    text = alerta.text
    alerta.accept()
    if text != "Servidor salvo com sucesso!":
        raise Exception(f"Erro ao salvar dados do servidor: {text}")
    

def alterar_carga_horaria(driver: webdriver, cpf: str, carga_horaria_diaria: str, carga_horaria_semanal: str, tabela_de_horarios: str = None, data_de_inicio: str = None) -> None:
    """
    Altera a carga horária de um servidor no SFR.
    """

    # Consulta o CPF no SFR
    consultar_cpf_no_sfr(driver, cpf)

    # Insere a carga horária diária e semanal
    send_keys(driver, (By.ID, "formulario:cargaHorariaDiaria"), carga_horaria_diaria)
    send_keys(driver, (By.ID, "formulario:cargaHorariaSemanal"), carga_horaria_semanal)

    # Salva e busca novamente os dados para confirmar
    if not tabela_de_horarios:

        # Salva
        click_on_invisible_element(driver, (By.ID, "formulario:botaoIncluir"))

        # Verifica o alerta
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        if text != "Servidor salvo com sucesso!":
            raise Exception(f"Erro ao salvar dados do servidor: {text}")

        return

    # Adiciona a tabela de horários
    salvar_e_reconsultar_cpf_no_sfr(driver, cpf)

    # Insere a tabela de horários
    reload_checker = driver.find_element(By.ID, "formulario:gridTabela:tbody_element")
    send_keys(driver, (By.ID, "formulario:numeroHorario"), tabela_de_horarios)
    send_keys(driver, (By.ID, "formulario:campoDataInicio"), data_de_inicio)
    click(driver, (By.ID, "formulario:j_id114"))

    # Confirma 
    if driver.switch_to.alert.text == "Não será possível desfazer essa operação. Deseja prosseguir com a atribuição da tabela?":
        driver.switch_to.alert.accept()

    # Espera a atualização da tabela
    WebDriverWait(driver, 30).until(EC.any_of(EC.staleness_of(reload_checker), EC.alert_is_present()))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        if text != "O horário já está sendo utilizado por este servidor." and "A data inicial deve ser maior que" not in text:
            raise Exception(f"Erro ao adicionar a tabela de horários: {text}")
        

def cadastrar_no_portal(dados_cadastro: dict) -> None:
    """
    Cadastra um usuário no portal Goiás.
    """

    # Abre outro navegador ainda não autenticado para cadastrar
    driver = iniciar_chrome()
    driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps") 

    # Clica em Cadastro
    click_on_invisible_element(driver, (By.XPATH, "//*[text()='Cadastro']"))
    switch_to_window(driver, -1)

    # Dispensa o tooltip
    click(driver, (By.XPATH, "//*[text()='Use-o!']"))

    # Preenche dados pessoais
    send_keys(driver, (By.NAME, "txtResposta1"), dados_cadastro["nome"])
    send_keys(driver, (By.NAME, "txtResposta2"), dados_cadastro["data_de_nascimento"]) 
    click(driver, (By.XPATH, "//*[@value='Pesquisar']"))

    # Espera o próximo campo aparecer
    while not driver.find_elements(By.NAME, "txtResposta1"):
        time.sleep(1)

    # Verifica se apareceu para preencher o nome da mae e RG
    if driver.find_elements(By.XPATH, "//*[text()='Informe o nome completo da sua mãe']"):
        send_keys(driver, (By.NAME, "txtResposta1"), dados_cadastro["nome_mae"])
        send_keys(driver, (By.NAME, "txtResposta2"), dados_cadastro["rg"])
        click(driver, (By.XPATH, "//*[@value='Consultar']"))
        time.sleep(1)

    # Verifica se apareceu a mensagem de erro
    if driver.find_elements(By.XPATH, "//*[@data-notify-html='mensagemHtml']"):
        mensagem = driver.find_element(By.XPATH, "//*[@data-notify-html='mensagemHtml']").text
        raise Exception(mensagem)

    # Preenche o CPF
    send_keys(driver, (By.NAME, "txtResposta1"), dados_cadastro["cpf"], check_value=False)
    click(driver, (By.XPATH, "//*[@value='Consultar']"))

    # Verifica se apareceu a mensagem de erro
    while not driver.find_elements(By.NAME, "txtLogin"):
        time.sleep(1)
        if driver.find_elements(By.XPATH, "//*[@data-notify-html='mensagemHtml']"):
            mensagem = driver.find_element(By.XPATH, "//*[@data-notify-html='mensagemHtml']").text
            raise Exception(mensagem)

    # Cria usuário
    cpf_apenas_numeros = ''.join(filter(str.isdigit, dados_cadastro["cpf"]))  # Remove os "." e "-" do CPF
    nomes = dados_cadastro["nome"].split()  # Separa o nome
    usuario = nomes[0] + "." + nomes[-1] + ".SEDUC"  # Monta o usuario como primeiro + ultimo nome
    send_keys(driver, (By.NAME, "txtLogin"), usuario)
    send_keys(driver, (By.NAME, "txtConfirmaLogin"), usuario) 
    send_keys(driver, (By.NAME, "txtSenha"), cpf_apenas_numeros)
    send_keys(driver, (By.NAME, "txtConfirmacao"), cpf_apenas_numeros)
    click(driver, (By.XPATH, "//*[@value='Cadastrar']"))

    # Verifica se foi cadastrado com sucesso
    if not driver.find_elements(By.CLASS_NAME, "btn-success"):
        raise Exception("Erro ao cadastrar usuário no portal.")
    time.sleep(1)
    driver.quit()


def sugerir_dados_para_insercao_no_sfr(modulacoes: dict = None, pendencia: dict = None):
    """
    Requisita os dados sugeridos para inserção no SFR. 
    """

    # Serializa os dados para enviar pela rede
    if pendencia:
        pendencia = pendencia.to_dict() if pendencia else None
        pendencia.pop("criado_em") # remove objeto datetime desnecessário
        pendencia.pop("atualizado_em") # remove objeto datetime desnecessário

    try:

        # Faz a requisição
        response = requests_session.post(f"{os.getenv("API_BASE_URL")}/api/sistema_de_frequencia/sugerir_dados_para_insercao_no_sfr", json={"modulacoes": modulacoes, "pendencia": pendencia})
        json = response.json()

        # Retorna os dados
        return json["data"]
    
    except Exception as e:
        raise Exception(json["traceback"])
    

def alterar_escala_dos_vigias(driver: webdriver, cpf: str, nome: str, nova_escala: str, data_de_inicio: str) -> None:
    """
    Altera a escala dos vigias no SFR.
    """

    pass

    # Acessa a página
    acessar_sfr(driver, portal='Portal Antigo')
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Escalas de Horário"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    send_keys(driver, (By.NAME, "formulario:j_id15"), cpf)
    click(driver, (By.ID, "formulario:botaoConsultar"))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        raise Exception(text)
    
    # Verifica se o servidor possui escala
    try:
        tbody = driver.find_element(By.ID, "formulario:gridConsulta:tbody_element")
    except NoSuchElementException:
        escala = criar_escala(driver, cpf, nome, nova_escala, data_de_inicio)
        acessar_sfr(driver, portal='Portal Antigo')
        driver.switch_to.default_content()
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Escalas de Horário"]'))
        switch_to_frame(driver, (By.NAME, "principal"))
        send_keys(driver, (By.NAME, "formulario:j_id15"), escala)
        click(driver, (By.ID, "formulario:botaoConsultar"))

    # Acessa a escala
    click(driver, (By.XPATH, "/html/body/div[1]/form/div/table[2]/tbody/tr/td/div[2]/table/tbody/tr/td[3]/a"))
    click(driver, (By.XPATH, "//*[@value='Calendarios..']"))

    # Altera a escala
    mesComeco = int(data_de_inicio.split("/")[1]) 
    diasDeFolgaNoMes = "Pares" if nova_escala == "Ímpares" else "Ímpares"
    for mes in range(mesComeco, 13):

        # Seleciona o mês/ano
        send_keys(driver, (By.NAME, "formulario:mesAno"), f"{mes:02d}/{data_de_inicio.split("/")[2]}")
        click(driver, (By.XPATH, "//*[@value='Consultar']"))
        time.sleep(1)
        
        # Remove todas as folgas
        click(driver, (By.XPATH, "//*[text()='Dia Útil']/../input"))
        tbody = driver.find_element(By.CLASS_NAME, "cldCalendario")
        tds = tbody.find_elements(By.TAG_NAME, "td")
        for i in range(9, len(tds)):

            # Verifica se é folga pelo estilo CSS
            if tds[i].value_of_css_property("background-color") == "rgba(253, 253, 241, 1)":
                tds[i].click()

            # Atualiza os elementos
            tbody = driver.find_element(By.CLASS_NAME, "cldCalendario")
            tds = tbody.find_elements(By.TAG_NAME, "td")

        # Adiciona as folgas da nova escala
        click(driver, (By.XPATH, "//*[text()='Folga']/../input"))
        tbody = driver.find_element(By.CLASS_NAME, "cldCalendario")
        tds = tbody.find_elements(By.TAG_NAME, "td")
        ultimoDiaDoMes = None
        for i in range(9, len(tds)):

            # Verifica se está nos dias do mês
            if not tds[i].text.isnumeric():
                continue

            # Atualiza o último dia do mês
            ultimoDiaDoMes = int(tds[i].text)

            # Verifica se é par ou ímpar
            dia = int(tds[i].text)
            if dia % 2 == 0 and diasDeFolgaNoMes == "Pares":
                tds[i].click()
            elif dia % 2 != 0 and diasDeFolgaNoMes == "Ímpares":
                tds[i].click()
                
            # Atualiza os elementos
            tbody = driver.find_element(By.CLASS_NAME, "cldCalendario")
            tds = tbody.find_elements(By.TAG_NAME, "td")

        # Salva o mês
        click(driver, (By.XPATH, "//*[@value='Adicionar']"))

        # Alterna a escala se o mês possuir uma quantia ímpar de dias
        if ultimoDiaDoMes and ultimoDiaDoMes % 2 != 0:
            diasDeFolgaNoMes = "Pares" if diasDeFolgaNoMes == "Ímpares" else "Ímpares"

    # Salva a alteração
    click_on_invisible_element(driver, (By.XPATH, "//*[@value='Confirmar']"))
    if driver.switch_to.alert.text != "Registro alterado com sucesso!":
        raise Exception(driver.switch_to.alert.text)
    driver.switch_to.alert.accept()


def criar_escala(driver: webdriver, cpf: str, nome: str, escala: str, data_de_inicio: date) -> str:
    """
    Cria uma escala dos vigias no SFR.
    """
    
    # Acessa a página
    click(driver, (By.XPATH, "//*[@value='Incluir']"))

    # Preenche os dados
    send_keys(driver, (By.ID, "formulario:focoInicial2"), f"{cpf} {nome.upper()}") # Descrição da escala
    send_keys(driver, (By.ID, "formulario:numeroHorario"), "1290")  # Tabela de horários da escala

    if escala == "Pares" and data_de_inicio.day == 1:
        dataTabela = date(data_de_inicio.year, data_de_inicio.month, 2)
    send_keys(driver, (By.ID, "formulario:campoDataInicio"), dataTabela)
    send_keys(driver, (By.ID, "formulario:campoDataTermino"), dataTabela)
    click(driver, (By.XPATH, "//*[@value='Adicionar']"))

    # Vincula servidor à escala
    click(driver, (By.XPATH, "//*[@value='Confirmar']"))
    driver.switch_to.alert.accept()
    click(driver, (By.XPATH, "//*[@value='Servidores..']"))
    send_keys(driver, (By.ID, "formulario:campoCpfServidor"), cpf)
    click(driver, (By.XPATH, "//*[@value='...']"))

    if alert_is_present(driver):
        raise driver.switch_to.alert.text
    
    # Confirmações
    click(driver, (By.ID, "formulario:j_id29"))
    click(driver, (By.ID, "formulario:botaoConfirmar"))
    driver.switch_to.alert.accept()
    time.sleep(0.5)
    click(driver, (By.ID, "formulario:j_id55"))
    time.sleep(0.5)
    click(driver, (By.ID, "formulario:botaoConfirmar"))
    time.sleep(0.5)
    driver.switch_to.alert.accept()
    time.sleep(0.5)
    
    # Pega o código mostrado
    return driver.find_element(By.ID, "formulario:focoInicial").get_attribute("value")


def remover_escala_dos_vigias(driver: webdriver, cpf: str, data_de_inicio: str) -> None:
    """
    Remove a escala dos vigias no SFR.
    """

    # Acessa a página
    acessar_sfr(driver, portal='Portal Antigo')
    driver.switch_to.default_content()
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Escalas de Horário"]'))
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca os dados
    send_keys(driver, (By.NAME, "formulario:j_id15"), cpf)
    click(driver, (By.ID, "formulario:botaoConsultar"))

    # Verifica por alerta
    if alert_is_present(driver):
        alerta = driver.switch_to.alert
        text = alerta.text
        alerta.accept()
        raise Exception(text)
    
    # Verifica se o servidor possui escala
    try:
        tbody = driver.find_element(By.ID, "formulario:gridConsulta:tbody_element")
    except NoSuchElementException:
        raise Exception("Escala não encontrada para o servidor.")

    # Acessa a escala
    click(driver, (By.XPATH, "/html/body/div[1]/form/div/table[2]/tbody/tr/td/div[2]/table/tbody/tr/td[3]/a"))
    click(driver, (By.XPATH, "//*[@value='Calendarios..']"))

    # Altera a escala
    mesComeco = int(data_de_inicio.split("/")[1]) 
    for mes in range(mesComeco, 13):

        # Exclui a escala do mês/ano
        click_on_invisible_element(driver, (By.XPATH, f"//*[text()='{mes:02d}/{data_de_inicio.split("/")[2]}']/../td[2]/a[2]"), retries=2, exception=False)
        time.sleep(1)