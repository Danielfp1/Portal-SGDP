# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import shutil
import logging

# Imports de terceiros
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, UnexpectedAlertPresentException

# Imports locais
from app.config.socketio import socketio
from app.utils.exceptions import ErroTirarPrintContracheque
from app.utils.selenium_utils import click, get_table_data, send_keys, clear, switch_to_frame, click_on_invisible_element, select_option, alert_is_present, alert_is_present, switch_to_window, find, remove_implicit_wait_for

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def acessar_rhnet(driver: webdriver.Chrome, portal: str = "Expresso"):
    """
    Acessa o sistema RHNet com uma instância do WebDriver já logada.
    """
    try:
        # Acessa a página do expresso
        driver.get("https://aplicacoes.expresso.go.gov.br/") if portal == "Expresso" else driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

        # Entra no sistema RHNet
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
    
    except Exception as e:
        raise Exception(f"Erro ao acessar o RHNet: {str(e)}")


def buscar_vinculos_por_cpf(
    driver: webdriver,
    cpf: str,
    filtro_vinculos: str = "ambos",  # "ativos", "inativos", "ambos"
    exception: bool = True
) -> list[str]:
    """
    Retorna uma lista com os valores dos vínculos (crus) de um CPF.
    
    Args:
        driver: Instância do Selenium WebDriver.
        cpf: CPF a ser consultado.
        filtro_vinculos: Filtra vínculos ("ativos", "inativos" ou "ambos").
        exception: Se True, levanta exceções em caso de erro.
    
    Returns:
        Lista de strings com os valores dos vínculos (ex: ["1", "2"]).
    """
    try:
        # Muda para o frame principal e depois para o frame 'principal'
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Acessa a tela de consulta de ocorrências
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
        
        # Insere o CPF no campo
        send_keys(driver, (By.NAME, "CPF"), cpf)
        
        # Clica no botão 'Consultar' (para carregar os vínculos)
        click(driver, (By.NAME, 'Consultar'))
        
        if alert_is_present(driver):
            alerta = driver.switch_to.alert
            raise Exception(alerta.text)

        # Aguarda o elemento <select> de vínculos carregar
        select_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codVinculo"))
        )
        
        # Extrai todos os valores e textos dos vínculos
        vinculos = driver.execute_script("""
            var select = arguments[0];
            var options = select.querySelectorAll('option');
            var result = [];
            
            for (var i = 0; i < options.length; i++) {
                if (options[i].value) {  // Ignora opções vazias
                    result.push({
                        "value": options[i].value,
                        "text": options[i].text.trim()
                    });
                }
            }
            return result;
        """, select_element)
        
        # Filtra os vínculos conforme parâmetro
        valores_finais = []
        for vinculo in vinculos:
            texto = vinculo["text"].lower()
            valor = vinculo["value"]
            
            if filtro_vinculos == "ambos":
                valores_finais.append(valor)
            elif filtro_vinculos == "ativos" and "ativo" in texto:
                valores_finais.append(valor)
            elif filtro_vinculos == "inativos" and "inativo" in texto:
                valores_finais.append(valor)
        
        return list(set(valores_finais))
    
    except Exception as e:
        if exception:
            raise Exception(f"Erro ao buscar vínculos para o CPF {cpf}: {str(e)}")
        return []


def buscar_ocorrencias_por_valor(
    driver: webdriver,
    cpf: str,
    vinculo: str,
    valor: str = None,
    Identificador: str = None,
    Rubrica: str = None,
    Tipo_de_Ocorrencia: str = None,
    Grupo_de_Ocorrencia: str = None,
    Data_da_Transacao: str = None,
    Data_de_Inicio: str = None,
    Data_de_Termino: str = None,
    Data_de_Invalidacao: str = None,
    Dados_da_Invalidacao: str = None,
    exception: bool = True
) -> list[dict]:
    """
    Busca ocorrências no RHNet com filtros avançados.
    
    Args:
        driver: Instância do WebDriver
        cpf: CPF a ser consultado
        vinculo: Vínculo a ser consultado
        valor: Texto para busca genérica em qualquer coluna da tabela.
        Identificador: Identificador da ocorrência na tabela do RHNet.
        Rubrica: Rubrica da ocorrência na tabela do RHNet.
        Tipo_de_Ocorrencia: Tipo de ocorrência na tabela do RHNet.
        Grupo_de_Ocorrencia: Grupo de ocorrência na tabela do RHNet.
        Data_da_Transacao: Data da transação na tabela do RHNet.
        Data_de_Inicio: Data de início na tabela do RHNet.
        Data_de_Termino: Data de término na tabela do RHNet.
        Data_de_Invalidacao: Data de invalidação na tabela do RHNet.
        Dados_da_Invalidacao: Dados da invalidação na tabela do RHNet.
            -> Valor que será buscados na coluna com respectivo nome do argumento, se tiver vazio é ignorado
            (aceitam "!=valor" para encontrar as linhas com valores que são diferentes da busca)
        Exception: Se True, lança uma exceção em caso de erro. Se False, retorna uma lista vazia.

    Exceções:
        Se a flag exception estiver ativa, lança uma exceção em caso de erro. Caso contrário, retorna uma lista vazia.

    Returns:
        Lista de dicionários com os dados das ocorrências que atendem à busca ou lista vazia se não houver correspondência.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    # Envia o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)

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
                    raise Exception(f"Vínculo {vinculo} não encontrado entre as opções do servidor {cpf}.")
                
                return []
            
        # Verifica o resultado real
        selected_value = driver.execute_script("return arguments[0].value;", select_element)
        if selected_value != str(vinculo):

            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()

                if exception:
                    raise Exception(f"Não foi possível selecionar o vínculo {vinculo} desejado para o servidor {cpf}.")
                
                return []

            # Verifica se a flag exception está ativa
            if exception:
                raise Exception(f"Não foi possível selecionar o vínculo {vinculo} desejado para o servidor {cpf}.")
            
            return []

    except Exception as e:

        # Verifica se a flag exception está ativa
        if exception:
            raise Exception(f"Erro ao selecionar vínculo {vinculo} do servidor {cpf}. Traceback: {str(e)}")
    
        return []
    
    # Consulta o vínculo selecionado
    click(driver, (By.NAME, "Consultar"))
    
    # Pega os dados da tabela no formato lista de listas
    table_data = get_table_data(driver, (By.XPATH, '//div[@class="dataTables_scrollBody"]//tbody'))
    
    # Considera pra busca só os parâmetros fornecidos (que são não nulos)
    COLUNAS = {
        'Identificador': 1,
        'Rubrica': 2,
        'Tipo_de_Ocorrencia': 3,
        'Grupo_de_Ocorrencia': 4,
        'Data_da_Transacao': 5,
        'Data_de_Inicio': 6,
        'Data_de_Termino': 7,
        'Data_de_Invalidacao': 8,
        'Dados_da_Invalidacao': 9
    }
    parametros = {
        'Identificador': Identificador,
        'Rubrica': Rubrica,
        'Tipo_de_Ocorrencia': Tipo_de_Ocorrencia,
        'Grupo_de_Ocorrencia': Grupo_de_Ocorrencia,
        'Data_da_Transacao': Data_da_Transacao,
        'Data_de_Inicio': Data_de_Inicio,
        'Data_de_Termino': Data_de_Termino,
        'Data_de_Invalidacao': Data_de_Invalidacao,
        'Dados_da_Invalidacao': Dados_da_Invalidacao
    }
    parametros_fornecidos = {k: v for k, v in parametros.items() if v is not None}
    linhas_correspondentes = []
    
    # Organiza os resultados em uma lista de dicionários
    for linha in table_data:

        # Cria um dicionário com os valores das colunas
        linha_dict = {
            nome: linha[indice].strip()
            for nome, indice in COLUNAS.items()
        }

        # Filtra os resultados com base nos parâmetros fornecidos, se houver
        if parametros_fornecidos:

            # Inicia flag de correspondência como True
            corresponde = True
            
            for parametro, valor_esperado in parametros_fornecidos.items():
                valor_celula = linha_dict[parametro]
                
                #  Trata o operador "diferente de" - Se começa com "!=" então considera só a partir do 3o caractere e seta False pra correspondência se for igual (ou seja vai retornar os diferentes)
                if isinstance(valor_esperado, str) and valor_esperado.startswith("!="):
                    valor_comparacao = valor_esperado[2:].strip()
                    if valor_celula == valor_comparacao:
                        corresponde = False
                        break

                # Busca padrão se não tiver o operador, seta como False se for diferente do valor buscado (ou seja retorna corresponde True se for igual)
                else:
                    if str(valor_celula) != str(valor_esperado).strip():
                        corresponde = False
                        break
                        
            if corresponde:
                linhas_correspondentes.append(linha_dict)
                
        #  Busca o valor em todas as colunas se não for especificada a coluna
        elif valor:
            if any(valor.strip() in celula.strip() for celula in linha[1:10]):
                linhas_correspondentes.append(linha_dict)
        
        # Ignora o filtro
        else:
            linhas_correspondentes.append(linha_dict)
    
    return linhas_correspondentes


def tirar_print_contracheque(driver: webdriver, cpf: str, vinculo: str, caminho: str):
    """
    Emite o contrachque online do servidor 
    
    Args:
        driver: Instância do WebDriver
        cpf: CPF a ser consultado
        vinculo: Vínculo a ser consultado
        caminho: Caminho em que será armazenado o print

    Returns:
        Boolean indicando o resultado
    """
    try:
        # Muda para o frame desejado
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Acessa a tela de consulta de ocorrências
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Gerar Demonstrativo de Pagamento On-Line"]'))

        # Preenche o campo do CPF 
        send_keys(driver, (By.NAME, "txtCPF"), cpf)

        # Clica em consultar
        #click(driver, (By.ID, "buttonConsultar" ))

        # # Define a caixa de selecao
        # select = driver.find_element(By.NAME, 'txtCargoAtividade')

        # # Verifica se o vinculo desejado já foi selecionado
        # for option in select.find_elements(By.TAG_NAME, "option"):
        #     if str(option.get_attribute("value"))[:6] == str(vinculo):
        #         option.click()

        #  # Clica em OK
        # click(driver, (By.ID, "buttonOK" ))
        # time.sleep(2)

        # # Verifica se tem alerta 
        # if alert_is_present(driver):
        #     alert = driver.switch_to.alert
        #     alert.accept()
        #     raise Exception(alert.text)
        
        # # Aguarda o botão que aparece na tela do contracheque
        # WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "buttonCancelar")))
        driver.save_screenshot(caminho)
        
        return True

    except Exception as e:
        raise ErroTirarPrintContracheque()
    

def consulta_servidor_pensionista_previdenciario(
    driver: webdriver,
    cpf: str
) -> dict:
    """
    Retorna os dados da consulta Consulta_Servidor_Pensionista_Previdenciário do RHNet.
    
    Args:
        driver: Instância do Selenium WebDriver.
        cpf: CPF a ser consultado.
    
    Returns:
        dict: dicionário com os dados encontrados no RHNet.
    """

    # Muda para o frame principal e depois para o frame 'principal'
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Servidor / Pensionista Previdenciário"]'))
    
    # Busca o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)
    click(driver, (By.NAME, 'pesquisar'))

    # Verifica por erro na consulta
    if alert_is_present(driver):
        alert = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        raise Exception(alert)

    # Seleciona o registro na tabela
    table = WebDriverWait(driver, 2).until(EC.presence_of_element_located((By.CLASS_NAME, "gridRh")))
    driver.find_element(By.NAME, "selRegistro").click()
    click(driver, (By.NAME, 'Consultar'))

    # Extrai os dados
    estado_civil = Select(driver.find_element(By.NAME, "estadoCivil")).first_selected_option.text
    rg = driver.find_element(By.NAME, "numRG").get_attribute("value")
    nome = driver.find_element(By.NAME, "nome").get_attribute("value")
    nome_mae = driver.find_element(By.NAME, "nomeMae").get_attribute("value")
    nome_pai = driver.find_element(By.NAME, "nomePai").get_attribute("value")
    data_de_nascimento_dia = driver.find_element(By.NAME, "dataNascimentoDia").get_attribute("value")
    data_de_nascimento_mes = driver.find_element(By.NAME, "dataNascimentoMes").get_attribute("value")
    data_de_nascimento_ano = driver.find_element(By.NAME, "dataNascimentoAno").get_attribute("value")
    data_de_nascimento = f"{data_de_nascimento_dia}/{data_de_nascimento_mes}/{data_de_nascimento_ano}"
    sexo = Select(driver.find_element(By.NAME, "sexo")).first_selected_option.text
    estado_civil = Select(driver.find_element(By.NAME, "estadoCivil")).first_selected_option.text

    # Retorna à pagina inicial
    click(driver, (By.NAME, 'OK'))

    # Retorna os dados
    return {
        "cpf": cpf,
        "rg": rg,
        "estado_civil": estado_civil,
        "nome": nome,
        "nome_mae": nome_mae,
        "nome_pai": nome_pai,
        "data_de_nascimento": data_de_nascimento,
        "sexo": sexo,
        "estado_civil": estado_civil
    }


def consulta_curso_servidor_pensionista_previdenciario(
    driver: webdriver,
    cpf: str
) -> dict:
    """
    Retorna os cursos da consulta de servidores / pensionistas do RHNet.
    
    Args:
        driver: Instância do Selenium WebDriver.
        cpf: CPF a ser consultado.
    
    Returns:
        dict: dicionário com os dados encontrados no RHNet.
    """

    # Muda para o frame principal e depois para o frame 'principal'
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Servidor / Pensionista Previdenciário"]'))
    
    # Busca o CPF
    send_keys(driver, (By.NAME, "CPF"), cpf)
    click(driver, (By.NAME, 'pesquisar'))
    
    # Verifica por erro na consulta
    if alert_is_present(driver):
        alert = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        raise Exception(alert)

    # Seleciona o registro na tabela
    table = WebDriverWait(driver, 2).until(EC.presence_of_element_located((By.CLASS_NAME, "gridRh")))
    driver.find_element(By.NAME, "selRegistro").click()
    click(driver, (By.NAME, 'Consultar'))

    # Abre a janela de formação escolar
    click(driver, (By.XPATH, '//*[text()="Manter Formação Escolar"]'))
    switch_to_window(driver, -1)
    data = get_table_data(driver, (By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody'))
    if data[0][0] == 'Nenhum registro disponível.':
        formatted_data = [{'CURSO': 'Nenhum registro disponível.', 'INSTITUIÇÃO': '', 'INÍCIO': '', 'DATA CONCLUSÃO': ''}]
    else:
        formatted_data = [{'CURSO': d[1], 'INSTITUIÇÃO': d[2], 'INÍCIO': d[3], 'DATA CONCLUSÃO': d[4]} for d in data]

    # Retorna à pagina inicial
    driver.close()
    switch_to_window(driver, 0)
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click(driver, (By.NAME, 'OK'))

    # Retorna os dados
    return formatted_data


def buscar_dados_ferias(driver: webdriver, cpf: str, vinculo: str) -> dict:
    """
    Busca os dados de período aquisitivo e de gozo do servidor.
    
    Args:
        driver: Instância do WebDriver.
        cpf: CPF a ser consultado.
        vinculo: Vínculo a ser consultado.

    Returns:
        dict: dicionário com os dados encontrados.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca o CPF e seleciona o vínculo
    driver.execute_script("arguments[0].click();", driver.find_elements(By.XPATH, '//*[text()="Vínculo"]')[1])
    send_keys(driver, (By.NAME, "txtCPF"), cpf)
    click(driver, (By.XPATH, "/html/body/form/table/tbody/tr[1]/td[2]/input[2]"))

    # Aguarda por alerta
    time.sleep(1)
    if alert_is_present(driver):
        text = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": text
        }]

    try:
        # Tenta selecionar o vínculo que está ATIVO (Adicionado o 'and' que faltava no XPath)
        remove_implicit_wait_for(driver, click, driver, (By.XPATH, f'//tr[td[4][normalize-space(text())="{vinculo}"] and td[7][normalize-space(text())="Ativo"]]/td[1]/input'), 5, 0.25, True, True)
        # remove_implicit_wait_for(driver, click, driver, (By.XPATH, f'//tr[td[4][normalize-space(text())="{vinculo}"]]/td[1]/input'), 5, 0.25, True, True)
        # remove_implicit_wait_for(driver, click, driver, (By.XPATH, f'//*[text()="{vinculo}"]/../td[1]/input'), 5, 0.25, True, True)
    except Exception:
        # Se NÃO achar o vínculo ativo, printa o aviso e PULA todo o restante do código da função
        print(f"Vínculo '{vinculo}' ativo não encontrado. Pulando execução.")
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": f"Vínculo '{vinculo}' não está ativo ou não foi localizado."
        }]
    click(driver, (By.NAME, 'Consultar'))

    #  Verifica os períodos
    click(driver, (By.XPATH, '//*[text()="Manter Programação de Férias - NOVO"]'))
    switch_to_window(driver, 1)
    #driver.maximize_window()
    
    # Verifica por erro
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[contains(text(),'Nenhum período aquisitivo encontrado.')]")) > 0:

        # Retorna para a janela anterior
        driver.close()
        switch_to_window(driver, 0)

        # Retorna resposta com mensagem de erro
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": "Nenhum período aquisitivo encontrado."
        }]

    # Aguarda a tabela de períodos aquisitivos carregar
    select_option(driver, (By.XPATH, '//*[@id="frmSolicitacaoFerias:tblPeriodos_paginator_bottom"]/select'), option_value="50")
    time.sleep(1)
    while find(driver, (By.ID, "ajaxStatusPanelGeral_start")).is_displayed():
        time.sleep(1)

    # Busca os períodos aquisitivos da tabela
    tbody_aquisitivo = driver.find_element(By.ID, "frmSolicitacaoFerias:tblPeriodos_data")
    trs_aquisitivo = tbody_aquisitivo.find_elements(By.TAG_NAME, "tr")
    aquisitivos = []
    
    for tr_aquisitivo in trs_aquisitivo:

        # Extrai o período aquisitivo
        tds_aquisitivo = tr_aquisitivo.find_elements(By.TAG_NAME, "td")
        aquisitivo = {
            "periodo_aquisitivo": tds_aquisitivo[0].text,
            "data_de_inicio": tds_aquisitivo[1].text,
            "data_de_termino": tds_aquisitivo[2].text,
            "numero_de_parcelas": tds_aquisitivo[3].text,
            "gozos": [],
            "observacao": None,
        }

        # Verifica se possui gozos
        if len(remove_implicit_wait_for(driver, tds_aquisitivo[0].find_elements, By.TAG_NAME, "div")) == 0:
            aquisitivo["gozos"].append({
                "periodo_gozo": None,
                "data_de_inicio_gozo": None,
                "data_de_termino_gozo": None,
                "dias_de_gozo": None,
                "status": None
            })
            aquisitivos.append(aquisitivo)

            #Scroll para baixo a cada 4 coletas para evitar bugs
            driver.execute_script("window.scrollBy(0, 18);")
            continue

        # Abre a tabela de gozo de ferias
        tds_aquisitivo[0].click()
        while len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")) == 0:
            time.sleep(0.5)

        # Extrai os dados do gozo de férias
        tabela_gozo = WebDriverWait(tr_aquisitivo, 10).until(EC.presence_of_element_located((By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")))
        trs_gozo = tabela_gozo.find_elements(By.TAG_NAME, "tr")

        for tr_gozo in trs_gozo:
            tds_gozo = tr_gozo.find_elements(By.TAG_NAME, "td")
           
            try:
            # Tenta converter o texto para o formato dd/mm/yyyy
             datetime.strptime(tds_gozo[1].text.strip(), "%d/%m/%Y")
            except ValueError:
                # Se der erro (não for data ou estiver em outro formato), ignora esta linha e vai para o próximo tr
                continue
                
            aquisitivo["gozos"].append({
                "periodo_gozo": tds_gozo[0].text,
                "data_de_inicio_gozo": tds_gozo[1].text,
                "data_de_termino_gozo": tds_gozo[2].text,
                "dias_de_gozo": tds_gozo[3].text,
                "status": tds_gozo[4].text,
            })

        # Fecha a tabela de gozo de férias
        tds_aquisitivo[0].click()
        while len(remove_implicit_wait_for(driver, tr_aquisitivo.find_elements, By.XPATH, "//*[starts-with(@id, 'frmSolicitacaoFerias:tblPeriodos:') and contains(@id, '_data')]")) != 0:
            time.sleep(0.5)

        # Adiciona os dados a lista
        aquisitivos.append(aquisitivo)
        
        driver.execute_script("window.scrollBy(0, 18);")
        time.sleep(0.5)


    # Retorna para a janela anterior
    driver.close()
    switch_to_window(driver, 0)

    # Retorna os dados encontrados
    return aquisitivos


def baixar_ficha_financeira_anual_completa(driver: webdriver, cpf: str, download_folder: str, storage_folder: str, filename: str):
    """
    Baixa a ficha financeira do servidor.
    
    Args:
        driver: Instância do WebDriver.
        cpf: CPF a ser consultado.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de ficha financeira
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Ficha Financeira Anual Completa"]'))

    # Preenche os dados da consulta
    driver.execute_script("""
        var element = arguments[0];
        element.value = '1900';
        var event = new Event('input', { bubbles: true });
        element.dispatchEvent(event);
    """, driver.find_element(By.NAME, "frCadastro:anoIni")) # Não foi possível utilizar send_keys aqui por algum motivo estranho do sistema
    driver.execute_script(f"""
        var element = arguments[0];
        element.value = '{datetime.now().year}';
        var event = new Event('input', {{ bubbles: true }});
        element.dispatchEvent(event);
    """, driver.find_element(By.NAME, "frCadastro:anoFim"))
    send_keys(driver, (By.NAME, "frCadastro:txtCpf"), cpf) # Não foi possível utilizar send_keys aqui por algum motivo estranho do sistema
    click(driver, (By.XPATH, "//*[text()='Consultar CPF']"))
    if not click(driver, (By.XPATH, '//tbody[@id="frCadastro:tbpessoasFisicas_data"]/tr'), exception=False):
        return False
    
    # Gera o relatório e move o arquivo
    click(driver, (By.XPATH, "//*[text()='Gerar Relatório']"))
    while True:
        
        # Aguarda o download finalizar        
        time.sleep(1)
        files = os.listdir(download_folder)
        if len(files) == 1 and files[0].endswith(".pdf"):
            break
        
        # Se, por algum erro, baixar mais de um arquivo, deleta todos e tenta gerar o relatório novamente
        elif len(files) > 1:
            for f in files:
                os.remove(os.path.join(download_folder, f))
            click(driver, (By.XPATH, "//*[text()='Gerar Relatório']"))
            
        # Verifica se houve erro na geração do relatório
        elif len(driver.find_elements(By.XPATH, "//*[text()='* Adicione um ou mais cpfs válidos a LISTA DE CPFs!']")) > 0:
            return False

    # Move o arquivo para a pasta de armazenamento com o nome correto
    shutil.move(os.path.join(download_folder, files[0]), os.path.join(storage_folder, filename))
    
    # Verifica se o arquivo foi movido
    while not os.path.exists(os.path.join(storage_folder, filename)):
        time.sleep(0.5)
        logging.info("Aguardando o arquivo ser movido...")
        
    return True


def buscar_lotacoes_rhnet(driver: webdriver, cpf: str, vinculo: str) -> list[dict]:
    """
    Busca as lotações do servidor no RHNet.
    
    Args:
        driver: Instância do WebDriver.
        cpf: CPF a ser consultado.
        vinculo: Vínculo a ser consultado.
        
    Returns:
        Lista de dicionários com os dados das lotações.
    """
    
    # Verifica as ocorrências
    ocorrencias = buscar_ocorrencias_por_valor(driver, cpf, vinculo, exception=False)
    
    # Verifica a ocorrência de inclusão e de altera lotação
    tipos_de_ocorrencia = ['Remoção a Pedido, a Critério da Administração', 'Inclusão de Servidor por Contrato Temporário', 'Investidura em Cargo Público de Provimento Efetivo', 'Altera Lotação do Servidor no mesmo Órgão']
    ocorrencias = [o for o in ocorrencias if o['Tipo_de_Ocorrencia'] in tipos_de_ocorrencia]
    
    # Abre os detalhes da ocorrência
    for ocorrencia in ocorrencias:
        
        # Clica na ocorrência
        click(driver, (By.XPATH, f'//td[text()="{ocorrencia["Identificador"]}"]/../td/input'))
        click(driver, (By.XPATH, '/html/body/form/center/input[4]'))
        
        # Muda para a janela
        while len(driver.window_handles) < 2:
            time.sleep(0.1)
        driver.switch_to.window(driver.window_handles[-1])
        time.sleep(1)

        # Verifica por alerta
        if alert_is_present(driver):
            driver.switch_to.alert.accept()
        
        # Pega os dados da lotação
        def pegar_dados_lotacao():
            try:
                ocorrencia['unidade'] = {
                    'código': driver.find_element(By.NAME, 'txtCodigoUnAdmExerc').get_attribute('value'),
                    'descrição': driver.find_element(By.NAME, 'txtDescricaoUnAdmExerc').get_attribute('value'),
                }
            except NoSuchElementException:
                ocorrencia['unidade'] = {
                    'código': driver.find_element(By.NAME, 'txtCodigo').get_attribute('value'),
                    'descrição': driver.find_element(By.NAME, 'txtDescricao').get_attribute('value'),
                }
        
        try:
            pegar_dados_lotacao()
        except UnexpectedAlertPresentException:
            driver.switch_to.alert.accept()
            pegar_dados_lotacao()
        
        # Volta para a tela de ocorrências
        driver.execute_script("window.close();")
        while len(driver.window_handles) > 1:
            time.sleep(1)
        driver.switch_to.window(driver.window_handles[0])
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        
    return ocorrencias