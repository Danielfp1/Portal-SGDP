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
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException, UnexpectedAlertPresentException

# Imports locais
from app.config.socketio import socketio
from app.utils.exceptions import ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto, ErroTirarPrintContracheque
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

    # Aguarda até o alerta ou a linha do vínculo aparecer, em qualquer situação
    linhas_do_vinculo = f'//tr[td[4][normalize-space(text())="{vinculo}"]]'
    espera = 0
    while not alert_is_present(driver) and len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, linhas_do_vinculo)) == 0:
        time.sleep(0.1)

        # Desiste depois de 30 segundos para quem chamou tentar o servidor de novo. Com o RHNet lento, a busca demora
        espera += 1
        if espera > 300:
            raise Exception(f"O vínculo {vinculo} do CPF {cpf} não apareceu na busca do RHNet.")

    # Verifica por alerta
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

    # Vínculo que aparece na busca sem nenhuma linha "Ativo"
    linha_ativa = f'//tr[td[4][normalize-space(text())="{vinculo}"] and td[7][normalize-space(text())="Ativo"]]/td[1]/input'
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, linha_ativa)) == 0:
        return [{
            "periodo_aquisitivo": None,
            "data_de_inicio": None,
            "data_de_termino": None,
            "numero_de_parcelas": None,
            "gozos": [],
            "observacao": "Vínculo inativo no RHNet."
        }]

    # Seleciona o vínculo que está ATIVO
    click(driver, (By.XPATH, linha_ativa))
    click(driver, (By.NAME, 'Consultar'))

    #  Verifica os períodos
    click(driver, (By.XPATH, '//*[text()="Manter Programação de Férias - NOVO"]'))
    switch_to_window(driver, 1)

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

    # Coloca todos os períodos aquisitivos em uma página só e aguarda a tabela carregar
    select_option(driver, (By.XPATH, '//*[@id="frmSolicitacaoFerias:tblPeriodos_paginator_bottom"]/select'), option_value="50")
    time.sleep(0.3)
    espera = 0
    while find(driver, (By.ID, "ajaxStatusPanelGeral_start")).is_displayed():
        time.sleep(0.1)

        # Desiste depois de 30 segundos para quem chamou tentar o servidor de novo
        espera += 1
        if espera > 300:
            raise Exception(f"A tabela de períodos aquisitivos do CPF {cpf} não carregou.")

    # Lê a tabela de períodos aquisitivos de uma vez, marcando quais linhas têm parcelas de gozo para abrir
    linhas = driver.execute_script("""
        var corpo = document.getElementById('frmSolicitacaoFerias:tblPeriodos_data');
        return Array.from(corpo.rows).map(function (tr) {
            return {
                "indice": tr.getAttribute('data-ri'),
                "celulas": Array.from(tr.cells).map(function (td) { return td.innerText.trim(); }),
                "expansivel": tr.cells[0].querySelector('div') !== null
            };
        });
    """)

    # Abre as linhas que têm parcelas de gozo, sem fechar as anteriores, e aguarda cada tabela surgir
    trs_aquisitivo = driver.find_elements(By.XPATH, "//*[@id='frmSolicitacaoFerias:tblPeriodos_data']/tr")
    for posicao, tr_aquisitivo in enumerate(trs_aquisitivo):

        if not linhas[posicao]["expansivel"]:
            continue

        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tr_aquisitivo)
        tr_aquisitivo.find_elements(By.TAG_NAME, "td")[0].click()

        # Aguarda a tabela da própria linha surgir. A linha de indenização abre mais de uma, por isso a contagem é por linha
        espera = 0
        while driver.execute_script("return document.querySelectorAll(\"[id^='frmSolicitacaoFerias:tblPeriodos:\" + arguments[0] + \":'][id*='_data']\").length;", linhas[posicao]["indice"]) == 0:
            time.sleep(0.05)

            # Desiste depois de 5 segundos para quem chamou tentar o servidor de novo
            espera += 1
            if espera > 100:
                raise Exception(f"A tabela de parcelas de gozo do CPF {cpf} não abriu.")

    # Lê todas as tabelas abertas de uma vez, com o título de cada uma para saber se é gozo, indenização ou histórico
    tabelas_das_linhas = driver.execute_script("""
        var tabelas = {};
        document.querySelectorAll("[id^='frmSolicitacaoFerias:tblPeriodos:'][id*='_data']").forEach(function (corpo) {
            var indice = corpo.id.split(':')[2];
            var pai = corpo.closest('.ui-datatable');
            var cabecalho = pai ? pai.querySelector('.ui-datatable-header') : null;

            if (!tabelas[indice]) {
                tabelas[indice] = [];
            }

            tabelas[indice].push({
                "titulo": cabecalho ? cabecalho.innerText.trim() : "",
                "linhas": Array.from(corpo.rows).map(function (tr) {
                    return Array.from(tr.cells).map(function (td) { return td.innerText.trim(); });
                })
            });
        });
        return tabelas;
    """)

    # Monta os períodos aquisitivos com os seus gozos e indenizações
    aquisitivos = []
    for linha in linhas:

        aquisitivo = {
            "periodo_aquisitivo": linha["celulas"][0],
            "data_de_inicio": linha["celulas"][1],
            "data_de_termino": linha["celulas"][2],
            "numero_de_parcelas": linha["celulas"][3],
            "gozos": [],
            "observacao": None,
        }

        # Pega o processo na tabela de histórico de indenização, quando o período tiver uma
        processo = None
        for tabela in tabelas_das_linhas.get(linha["indice"], []):
            if "Histórico" in tabela["titulo"] and tabela["linhas"]:
                processo = tabela["linhas"][0][0]

        # Percorre as linhas de todas as tabelas do período, que pode ter gozo, abono pecuniário, indenização e histórico
        for tabela in tabelas_das_linhas.get(linha["indice"], []):
            for celulas in tabela["linhas"]:

                # Linha de indenização: Tipo, Quantidade de Dias, Data de Pagamento e Situação Pagamento.
                # A linha de abono pecuniário fica de fora, porque não é férias indenizada
                if celulas and celulas[0] == "Indenização":
                    aquisitivo["gozos"].append({
                        "periodo_gozo": None,
                        "data_de_inicio_gozo": None,
                        "data_de_termino_gozo": None,
                        "dias_de_gozo": celulas[1],
                        "status": None,
                        "tipo": "Indenização",
                        "processo": processo,
                    })
                    continue

                # Linha de gozo, que começa com a parcela e a data de início. O resto das tabelas cai fora aqui
                if len(celulas) < 5:
                    continue

                try:
                    datetime.strptime(celulas[1], "%d/%m/%Y")
                except ValueError:
                    continue

                aquisitivo["gozos"].append({
                    "periodo_gozo": celulas[0],
                    "data_de_inicio_gozo": celulas[1],
                    "data_de_termino_gozo": celulas[2],
                    "dias_de_gozo": celulas[3],
                    "status": celulas[4],
                    "tipo": "Gozo",
                    "processo": None,
                })

        # Registra o período aquisitivo que não tem nenhuma parcela lançada
        if not aquisitivo["gozos"]:
            aquisitivo["gozos"].append({
                "periodo_gozo": None,
                "data_de_inicio_gozo": None,
                "data_de_termino_gozo": None,
                "dias_de_gozo": None,
                "status": None,
                "tipo": "Gozo",
                "processo": None,
            })

        aquisitivos.append(aquisitivo)

    # Retorna para a janela anterior
    driver.close()
    switch_to_window(driver, 0)

    # Retorna os dados encontrados
    return aquisitivos


def lancar_gozo_ferias(driver: webdriver, cpf: str, vinculo: str, inicio_aquisitivo: str, fim_aquisitivo: str, inicio_gozo: str, dias, somente_conferir: bool = False) -> str:
    """
    Lança uma parcela de gozo na programação de férias do servidor.

    Args:
        driver: Instância do WebDriver, já logada no RHNet.
        cpf: CPF a ser consultado.
        vinculo: Vínculo a ser consultado.
        inicio_aquisitivo: Início do período aquisitivo, em dd/mm/aaaa, que identifica a linha da tabela.
        fim_aquisitivo: Fim do período aquisitivo, em dd/mm/aaaa.
        inicio_gozo: Data de início do gozo, em dd/mm/aaaa.
        dias: Quantidade de dias da parcela.
        somente_conferir: True só confere se o gozo já está lançado, sem lançar; o gozo que não está no RHNet é erro.

    Returns:
        str: o que foi feito, para a esteira registrar.
    """

    # A navegação até a tela é a mesma de buscar_dados_ferias, copiada de propósito: aquela função
    # alimenta o scraping noturno do banco e não deve ser mexida para atender a esteira.
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Busca o CPF e seleciona o vínculo
    driver.execute_script("arguments[0].click();", driver.find_elements(By.XPATH, '//*[text()="Vínculo"]')[1])
    send_keys(driver, (By.NAME, "txtCPF"), cpf)
    click(driver, (By.XPATH, "/html/body/form/table/tbody/tr[1]/td[2]/input[2]"))

    # Aguarda até o alerta ou a linha do vínculo ativo aparecer
    linha_do_vinculo = f'//tr[td[4][normalize-space(text())="{vinculo}"] and td[7][normalize-space(text())="Ativo"]]/td[1]/input'
    for _ in range(20):
        if alert_is_present(driver) or len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, linha_do_vinculo)) > 0:
            break
        time.sleep(0.1)

    # Verifica por alerta
    if alert_is_present(driver):
        texto = driver.switch_to.alert.text
        driver.switch_to.alert.accept()
        raise Exception(texto)

    # Seleciona o vínculo que está ATIVO
    if not remove_implicit_wait_for(driver, click, driver, (By.XPATH, linha_do_vinculo), 1, 0, False, False):
        raise Exception(f"Vínculo '{vinculo}' não está ativo ou não foi localizado.")
    click(driver, (By.NAME, 'Consultar'))

    # Abre a programação de férias, que sai em outra janela
    click(driver, (By.XPATH, '//*[contains(text(), "Férias")]'))
    switch_to_window(driver, 1)

    # Daqui para a frente a janela precisa ser fechada mesmo quando dá erro, senão a próxima parcela
    # do lote começa na janela errada
    try:

        # Espera o AJAX do PrimeFaces terminar. O sleep antes é necessário: o painel demora a aparecer
        def aguardar_ajax():
            time.sleep(0.3)
            while find(driver, (By.ID, "ajaxStatusPanelGeral_start")).is_displayed():
                time.sleep(0.1)

        # Verifica por erro
        if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[contains(text(),'Nenhum período aquisitivo encontrado.')]")) > 0:
            raise Exception("Nenhum período aquisitivo encontrado.")

        # Coloca todos os períodos aquisitivos em uma página só e aguarda a tabela carregar
        select_option(driver, (By.XPATH, '//*[@id="frmSolicitacaoFerias:tblPeriodos_paginator_bottom"]/select'), option_value="50")
        aguardar_ajax()

        # Lê a tabela de períodos aquisitivos de uma vez para achar a linha do período da parcela
        linhas = driver.execute_script("""
            var corpo = document.getElementById('frmSolicitacaoFerias:tblPeriodos_data');
            return Array.from(corpo.rows).map(function (tr) {
                return {
                    "indice": tr.getAttribute('data-ri'),
                    "celulas": Array.from(tr.cells).map(function (td) { return td.innerText.trim(); })
                };
            });
        """)

        # A tabela mostra o início e o fim do período aquisitivo nas colunas 2 e 3, no mesmo formato que vem da API
        indice = next(
            (linha["indice"] for linha in linhas if linha["celulas"][1] == inicio_aquisitivo and linha["celulas"][2] == fim_aquisitivo),
            None
        )
        if indice is None:

            # O RHNet só abre o período seguinte quando o anterior completa os 30 dias: o período que começa depois do
            # último da tabela ainda vai abrir, e a parcela fica pendente. O que não bate com nenhum é dado errado no cadastro
            periodos = []
            for linha in linhas:
                try:
                    periodos.append((datetime.strptime(linha["celulas"][1], "%d/%m/%Y"), linha["celulas"][1], linha["celulas"][2]))
                except (IndexError, ValueError):
                    continue

            if periodos and datetime.strptime(inicio_aquisitivo, "%d/%m/%Y") > max(periodos)[0]:
                _, inicio_do_ultimo, fim_do_ultimo = max(periodos)
                raise ErroPeriodoAquisitivoNaoAberto(
                    f"O período aquisitivo de {inicio_aquisitivo} a {fim_aquisitivo} ainda não abriu no RHNet. O último período "
                    f"no RHNet é de {inicio_do_ultimo} a {fim_do_ultimo}: o próximo só aparece quando ele completa os 30 dias."
                )

            raise Exception(f"O período aquisitivo de {inicio_aquisitivo} a {fim_aquisitivo} não existe no RHNet.")

        # Abre uma linha da tabela de períodos, quando ainda não estiver aberta, e devolve as datas de início dos gozos
        # lançados nela, ou None quando a tabela de parcelas não abre
        def gozos_lancados(indice_da_linha):

            seletor_das_parcelas = f"[id^='frmSolicitacaoFerias:tblPeriodos:{indice_da_linha}:'][id*='_data']"

            if driver.execute_script(f"return document.querySelectorAll(\"{seletor_das_parcelas}\").length;") == 0:

                tr_aquisitivo = find(driver, (By.XPATH, f"//*[@id='frmSolicitacaoFerias:tblPeriodos_data']/tr[@data-ri='{indice_da_linha}']"))
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tr_aquisitivo)
                tr_aquisitivo.find_elements(By.TAG_NAME, "td")[0].click()

                # Desiste depois de 5 segundos
                espera = 0
                while driver.execute_script(f"return document.querySelectorAll(\"{seletor_das_parcelas}\").length;") == 0:
                    time.sleep(0.05)
                    espera += 1
                    if espera > 100:
                        return None

            # A linha de gozo começa com a parcela e a data de início; as linhas das outras tabelas caem fora
            return driver.execute_script(f"""
                var datas = [];
                document.querySelectorAll("{seletor_das_parcelas}").forEach(function (corpo) {{
                    Array.from(corpo.rows).forEach(function (tr) {{
                        if (tr.cells.length >= 5) {{
                            datas.push(tr.cells[1].innerText.trim());
                        }}
                    }});
                }});
                return datas;
            """)

        # A linha do período só ganha o botão de expandir, na primeira célula, quando tem gozo lançado
        def tem_gozo_lancado(indice_da_linha):
            botao_expandir = f"//*[@id='frmSolicitacaoFerias:tblPeriodos_data']/tr[@data-ri='{indice_da_linha}']/td[1]/div"
            return len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, botao_expandir)) > 0

        # Parcela já lançada não entra de novo: é o que torna segura a nova tentativa depois de uma falha
        if tem_gozo_lancado(indice):
            gozos = gozos_lancados(indice)

            # Sem ler os gozos não dá para saber se a parcela já entrou, e lançar de novo a duplicaria: desiste para
            # quem chamou tentar o servidor de novo
            if gozos is None:
                raise Exception(f"A tabela de parcelas de gozo do CPF {cpf} não abriu.")

            if inicio_gozo in gozos:
                return "Já lançado no RHNet"

        # Quem lança a extemporânea é a SEAD: aqui só se confere, e o gozo que não está no RHNet é erro
        if somente_conferir:
            raise Exception(f"O gozo de {inicio_gozo} ainda não foi lançado no RHNet.")

        # Com a folha bloqueada o RHNet desabilita os botões da linha e avisa na tela. Não é falha da
        # parcela: basta repetir quando a folha abrir.
        botao_incluir = f"frmSolicitacaoFerias:tblPeriodos:{indice}:btnIncluirGozo"
        if not find(driver, (By.ID, botao_incluir)).is_enabled():

            aviso = remove_implicit_wait_for(driver, driver.find_elements, By.CLASS_NAME, "ui-messages-warn-summary")
            texto = aviso[0].text if aviso else "Folha bloqueada. Aguarde liberação do sistema."

            # A folha fechada é temporária e vira pendência; o botão travado por outro motivo é erro mesmo
            if "folha bloqueada" in texto.lower():
                raise ErroFolhaBloqueada(texto)

            raise Exception(f"O RHNet não permitiu incluir o gozo: {texto}")

        # Abre o modal "Registro de Gozo"
        click(driver, (By.ID, botao_incluir))
        aguardar_ajax()

        # A data de início é um datepicker somente-leitura, então o valor entra por JavaScript
        driver.execute_script("""
            var campo = arguments[0];
            campo.removeAttribute('readonly');
            campo.value = arguments[1];
            campo.dispatchEvent(new Event('input', { bubbles: true }));
            campo.dispatchEvent(new Event('change', { bubbles: true }));
        """, find(driver, (By.ID, "frmSolicitacaoFerias:dataInicioGozo_input")), inicio_gozo)
        aguardar_ajax()

        # Parcela única (30 dias) é o padrão do modal: o campo de dias já vem com 30 e desabilitado, então não há o que digitar.
        # Só a parcela menor que 30 exige marcar "Férias parceladas: Sim", que habilita o campo.
        if dias < 30:
            click(driver,(By.XPATH, '//*[@id="frmSolicitacaoFerias:feriasParcelada"]/tbody/tr/td[1]/div/div[2]'))

            # A quantidade de dias tem máscara, e por isso o valor digitado não bate com o que fica no campo.
            # A data fim o RHNet calcula sozinho, e o campo "Informação" fica em branco.
            send_keys(driver, (By.ID, "frmSolicitacaoFerias:numeroDiasGozo"), str(dias), check_value=False)

        # Inclui a parcela
        click(driver, (By.ID, "frmSolicitacaoFerias:incluirGozoFerias"))
        aguardar_ajax()

        # Confere na tabela que o gozo entrou mesmo, que é a única prova real da inclusão. Olha as duas primeiras linhas:
        # a parcela que fecha os 30 dias faz o RHNet abrir o período seguinte no topo, e o período lançado desce para a segunda.
        # O RHNet ainda redesenha a tabela depois do AJAX e a segunda linha costuma já ter gozo de antes, então a leitura
        # se repete até o gozo aparecer. A linha que o redesenho tira da página no meio da leitura só gera nova tentativa
        prazo = time.time() + 10
        while time.time() < prazo:
            try:
                if any(tem_gozo_lancado(indice_da_linha) and inicio_gozo in (gozos_lancados(indice_da_linha) or []) for indice_da_linha in ("0", "1")):
                    return "Lançado no RHNet"

            except StaleElementReferenceException:
                pass

            time.sleep(0.2)

        erro = remove_implicit_wait_for(driver, driver.find_elements, By.CLASS_NAME, "ui-messages-error-summary")
        raise Exception(erro[0].text if erro else f"O gozo de {inicio_gozo} não apareceu na programação depois da inclusão.")

    finally:

        # Fecha a janela da programação de férias e volta para a do RHNet
        driver.close()
        switch_to_window(driver, 0)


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