# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import time

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import UnexpectedAlertPresentException

# Imports locais
from app.utils.selenium_utils import *

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def login_sgg(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema SGG usando as credenciais fornecidas.

    Args:
        driver (webdriver): Instância do WebDriver.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: True se o login foi realizado com sucesso, False caso contrário.
    """
    
    # Acessa a página de login
    driver.get("https://app.sgg.net.br/index.php")

    # Verifica se já está logado
    if remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[text()='Empresas']") or remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[contains(text(),'Funcionário')]"):
        return

    # Faz login e espera resolução do captcha
    send_keys(driver, (By.NAME, "cliente_login"), "goias")
    send_keys(driver, (By.NAME, "NOME"), os.getenv('usuario_SGG', ''))
    send_keys(driver, (By.NAME, "SENHA"), os.getenv('senha_SGG', ''))
    while not driver.find_elements(By.ID, "toolbar"):
        time.sleep(1)

    # Verifica se há um aviso
    if driver.find_elements(By.CLASS_NAME, "x-tool-close"):
        click(driver, (By.CLASS_NAME, "x-tool-close"))


def navegar_para_a_lista_de_funcionarios_sgg(driver: webdriver, codigo_estabelecimento: str, setor: str = None):
    """Navega para a lista de funcionários no sistema SGG."""

    # Navega para a página
    driver.switch_to.default_content()
    try:
        click(driver, (By.XPATH, "//*[text()='Empresas']"))
    except:
        click(driver, (By.CLASS_NAME, "x-tool-close")) # Fecha possíveis modais abertos
        click(driver, (By.XPATH, "//*[text()='Empresas']"))
    switch_to_frame(driver, (By.NAME, "iframemeio"))
    click(driver, (By.XPATH, "//*[contains(text(),'Funcionário')]"))
    time.sleep(1)
    click(driver, (By.XPATH, "//*[@id=\"pesquisar_botao\"]"))
    while not driver.find_elements(By.XPATH, "//*[@value='empresa']"):
        time.sleep(1)
        click(driver, (By.XPATH, "//*[text()='Pesquisar']"))

    # Filtra pelo estabelecimento
    while True:
        try:

            # Aguarda o campo aparecer
            while not driver.find_elements(By.XPATH, "//*[@value='empresa']"):
                time.sleep(1)
            inputEmpresa = driver.find_element(By.XPATH, "//*[@value='empresa']")

            # Filtra pelo estabelecimento
            if not inputEmpresa.is_selected():
                inputEmpresa.click()
            send_keys(driver, (By.ID, "empresa"), codigo_estabelecimento)
            time.sleep(1)
            break

        # Trata possíveis alertas
        except UnexpectedAlertPresentException as e:
            try:
                driver.switch_to.alert.accept()
            except:
                pass
            time.sleep(1)
            continue

    # Desmarca o filtro de funcionário, se estiver marcado
    inputNomeFuncionario = driver.find_element(By.XPATH, "//*[@name='campos_pesquisa' and @value='nome_funcionario']")
    if inputNomeFuncionario.is_selected():
        inputNomeFuncionario.click()
    time.sleep(1)

    # Marca o filtro de setor, se fornecido
    if setor:
        inputSetor = driver.find_element(By.XPATH, "//*[@name='campos_pesquisa' and @value='setor_nome']")
        if not inputSetor.is_selected():
            inputSetor.click()
        send_keys(driver, (By.ID, "setor_filtro_listagem"), setor)
        click(driver, (By.XPATH, f"//td[text()='{setor}']"))
        time.sleep(1)

    # Marca o filtro de ativo, se fornecido
    inputAtivo = driver.find_element(By.XPATH, "//*[@name='campos_pesquisa' and @value='situacao_funcionario']")
    if not inputAtivo.is_selected():
        inputAtivo.click()
    select_option(driver, (By.ID, "situacao_funcionariotext"), "Ativo")
    time.sleep(1)

    # Pesquisa
    click(driver, (By.ID, "botao_pesquisar"))


def organizar_tabela_funcionarios_sgg(driver: webdriver):
    """Organiza a tabela de funcionários no sistema SGG para exibir apenas os campos relevantes."""

    # Organiza a ordem da tabela
    td_campos_mostrar = driver.find_elements(By.ID, "td_campos_mostrar")
    inputs = [input for td in td_campos_mostrar for input in td.find_elements(By.TAG_NAME, "input")]
    for input in inputs:
        if input.is_selected():
            input.click()

    # Marca os campos relevantes
    for input in inputs:
        if input.get_attribute("value") in ["CPF", "codigo_rh", "setor_nome", "CBO", "cargo", "funcao", "situacao_funcionario"]:
            input.click()
            time.sleep(0.5)


def extrair_dados_tabela_funcionarios_sgg(driver: webdriver, codigo_estabelecimento: str) -> list:
    """Extrai os dados da tabela de funcionários no sistema SGG."""

    servidores_estabelecimento = []

    navegar_para_a_lista_de_funcionarios_sgg(driver, codigo_estabelecimento)
    organizar_tabela_funcionarios_sgg(driver)

    # Busca a ordem dos itens na tabela
    tr_titulos_tabela = driver.find_element(By.CLASS_NAME, "tr_titulos_tabela")
    tds = tr_titulos_tabela.find_elements(By.TAG_NAME, "td")
    ordem = [td.text for td in tds]

    # Extrai os dados dos servidores vinculados ao estabelecimento
    servidores_estabelecimento = []
    while not remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[text()='Nenhum Dado Disponível para Exibição nesta Página!']"):

        # Extrai os dados da tabela
        script = """
        let ordem = arguments[0];
        let rows = document.querySelectorAll('.trTabelaListagemTroca, .trTabelaListagem');
        let data = [];

        rows.forEach(tr => {
            let tds = tr.querySelectorAll('td');
            let rowData = {};

            tds.forEach((td, i) => {
                if (i < ordem.length) {
                    rowData[ordem[i]] = td.innerText.trim();
                }
            });

            if (rowData["Situação"] === "Ativo") {
                data.push(rowData);
            }
        });

        return data;
        """
        servidores_pagina = driver.execute_script(script, ordem)

        # Adiciona os dados à tabela
        servidores_estabelecimento.extend(servidores_pagina)

        # Muda de página
        click(driver, (By.ID, "botao_prox"))

        # Aguarda carregar a página
        time.sleep(1)

    # Fecha o modal
    click(driver, (By.XPATH, "//*[text()='OK']"))

    return servidores_estabelecimento


def acessar_primeiro_servidor_e_extrair_setores(driver: webdriver, codigo_estabelecimento: str):
    """Acessa o primeiro servidor da lista e extrai os setores disponíveis no estabelecimento."""

    navegar_para_a_lista_de_funcionarios_sgg(driver, codigo_estabelecimento)

    # Acessa o primeiro servidor
    click(driver, (By.XPATH, '//*[@id="btn_emitir0_0"]'))
    click(driver, (By.XPATH, "//*[text()='Transferir']"))
    while not driver.find_elements(By.CLASS_NAME, "trTabelaListagemTroca"):

        # Abre os setores   
        click(driver, (By.NAME, "setor"))
        time.sleep(1)

    # Percorre a lista de setores
    setores_estabelecimento = []
    while True:

        # Extrai os setores
        table_setores = get_table_data(driver, (By.XPATH, '//*[@id="aux_auto_completa_setor_0"]/div/table/tbody'))
        for row in table_setores[1:]:
            if "Inativo" not in row[1]:
                setores_estabelecimento.append({
                    "codigo": row[0],
                    "setor": row[1]
                })

        # Verifica se existe o botão de próximo
        if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, "//*[text()='» Próximos resultados']")) == 0:
            break
        click(driver, (By.XPATH, "//*[text()='» Próximos resultados']"))
        time.sleep(1)

    return setores_estabelecimento


def cargo_existe_no_setor(driver: webdriver, servidor: dict) -> bool:
    """Checa se o cargo do servidor já existe no setor."""
    
    table_data = get_table_data(driver, (By.ID, 'tab_cargo'))
    for row in table_data[1:]:
        if servidor['Função'] in row[1] and servidor['CBO'] in row[2]:
            return True

    return False


def alocar_setor(driver: webdriver, servidor: dict):
    """Aloca o setor para o servidor no sistema SGG."""
    
    # Busca o servidor
    send_keys(driver, (By.NAME, "busca_padrao"), servidor['CPF'])
    click(driver, (By.ID, "id_busca"))

    # Checa se apareceu múltiplas opções
    if len(driver.find_elements(By.ID, "table_busca")) > 0:
        element = driver.find_element(By.XPATH, f"//*[contains(text(),'V{servidor['Código RH']}')]")
        actions = ActionChains(driver)
        actions.double_click(element).perform()

    # Adiciona observação nos servidores sem setor
    if servidor.get("Observação"):
        # send_keys(driver, (By.NAME, "observacoes_adicionais"), servidor["Observação"])
        # click(driver, (By.XPATH, "//*[text()='Editar Cadastro']"))
        return

    # Navega para a página
    click(driver, (By.XPATH, "//*[text()='Transferir']"))
    
    # Aguarda o setor aparecer
    while not driver.find_elements(By.CLASS_NAME, "trTabelaListagemTroca"):

        # Abre os setores
        click(driver, (By.NAME, "setor"))
        time.sleep(1)

    # Corrige o setor administrativo com espaço extra
    if servidor['Setor a ser alocado'] == 'SETOR 01- ADMINISTRATIVO':
        servidor['Setor a ser alocado'] = 'SETOR 01-  ADMINISTRATIVO'   

    # Verifica se o setor atual é o mesmo que o setor a ser alocado 
    if servidor['Setor a ser alocado'] in driver.find_element(By.ID, "span_cargo_atual").text:
        servidor['Resultado'] = "Sucesso. Servidor já se encontra no setor correto."
        return

    # Verifica se o setor foi encontrado e clica
    if remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, f"//*[text()='{servidor['Setor a ser alocado']}']"):
        click(driver, (By.XPATH, f"//*[text()='{servidor['Setor a ser alocado']}']"))
    else:
        click(driver, (By.XPATH, "//*[text()='» Próximos resultados']"))
        click(driver, (By.XPATH, f"//*[text()='{servidor['Setor a ser alocado']}']"))

    # # Verifica se o cargo já existe no setor
    # click(driver, (By.XPATH, "//*[text()='Acessar']"))

    # # Muda para o frame do modal
    # switch_to_frame(driver, (By.XPATH, "//*[contains(@id, 'ext-gen')]/iframe"))
    # time.sleep(1)

    # if len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, f"//*[text()='{servidor['CBO']}']")) == 0 \
    # or len(remove_implicit_wait_for(driver, driver.find_elements, By.XPATH, f"//*[text()='{servidor['Cargo']}']")) == 0:

    #     # Checa se o cargo apareceu na tabela
    #     encontrado = False
    #     while not encontrado:

    #         # Verifica se o cargo já existe na tabela
    #         table_data = get_table_data(driver, (By.ID, 'tab_cargo'))
    #         for row in table_data[1:]:
    #             if 'ADICIONAR CARGOS/PESSOAS' in row[0]: # Remove o cargo genérico, se existir
    #                 click(driver, (By.XPATH, "//*[contains(text(),'ADICIONAR CARGOS/PESSOAS')]/../td[4]/input[3]"))
    #             elif servidor['Cargo'] in row[0] and servidor['Função'] in row[1] and servidor['CBO'] in row[2]:
    #                 encontrado = True
    #                 break
            
    #         if encontrado:
    #             break

    #         # Envia o CBO do cargo
    #         send_keys(driver, (By.ID, "cargo_add"), servidor['CBO'])
    #         reload_checker = driver.find_elements(By.XPATH, '//*[@id="aux_auto_completa_cargo_add[]_0"]/div')
    #         if reload_checker:
    #             while True:

    #                 # Checa se o cargo apareceu na tabela
    #                 trs = driver.find_elements(By.XPATH, "//tr[@class='trTabelaListagemTroca' or @class='trTabelaListagem']")
    #                 for tr in trs:
    #                     if servidor['Cargo'] in tr.text and servidor['CBO'] in tr.text and servidor['Função'] in tr.text:
    #                         tr.click()
    #                         encontrado = True
    #                         break

    #                 if encontrado:
    #                     break

    #                 # Muda de página se não encontrou o cargo
    #                 click(driver, (By.XPATH, "//*[text()='» Próximos resultados']"), retries=1, exception=False, verbose=False)
    #                 WebDriverWait(driver, 3).until(EC.staleness_of(reload_checker[0]))
    #                 time.sleep(1)   

    #     # Salva as alterações
    #     click(driver, (By.ID, "id_adiciona_salvar"))

    # # Retorna para o frame principal
    # driver.switch_to.default_content()
    # switch_to_frame(driver, (By.NAME, "iframemeio"))

    # # Fecha o modal
    # click(driver, (By.CLASS_NAME, "x-tool-close"))

    # Seleciona o cargo
    send_keys(driver, (By.NAME, "cargo"), servidor['Cargo'])
    trs = driver.find_elements(By.XPATH, "//tr[@class='trTabelaListagemTroca' or @class='trTabelaListagem']")
    encontrado = False
    for tr in trs:

        # Verifica pelo label de diferenciação de cargo
        if '\n' not in tr.text:
            continue

        # Verifica pelo cargo, CBO e função
        if servidor['Cargo'] in tr.text and servidor['CBO'] in tr.text and servidor['Função'] in tr.text:
            tr.click()
            encontrado = True
            break

    # Caso não encontre pela diferenciação, tenta apenas pelo cargo
    if not encontrado:
        for tr in trs:

            # Verifica pelo label de diferenciação de cargo
            if '\n' not in tr.text:
                continue

            # Verifica apenas pelo cargo
            if servidor['Cargo'] in tr.text:
                tr.click()
                encontrado = True
                break

    # Desmarca a mudança de risco
    click(driver, (By.XPATH, '//*[@id="mudanca_de_risco"]'))

    # Salva as alterações
    click(driver, (By.XPATH, "//*[text()='Enviar Cadastro']"))

    # Busca a mensagem de sucesso
    time.sleep(1)
    while driver.find_element(By.ID, "espaco_mensagens").text == "":
        time.sleep(1)
    servidor["Resultado"] = driver.find_element(By.ID, "espaco_mensagens").text


def navegar_para_a_lista_de_setores_sgg(driver: webdriver, codigo_estabelecimento: str):
    """Navega para a lista de setores no sistema SGG."""

    # Navega para a página
    driver.switch_to.default_content()
    click(driver, (By.XPATH, "//*[text()='Empresas']"))
    switch_to_frame(driver, (By.NAME, "iframemeio"))
    click(driver, (By.XPATH, "//*[contains(text(),'Setor')]"))
    click(driver, (By.XPATH, "//*[text()='Pesquisar']"))
    while not driver.find_elements(By.XPATH, "//*[@value='empresa']"):
        time.sleep(1)
        click(driver, (By.XPATH, "//*[text()='Pesquisar']"))

    # Filtra pelo estabelecimento
    while True:
        try:
            inputEmpresa = driver.find_element(By.XPATH, "//*[@value='empresa']")
            if not inputEmpresa.is_selected():
                inputEmpresa.click()
            send_keys(driver, (By.ID, "empresa"), codigo_estabelecimento)
            break
        except UnexpectedAlertPresentException as e:
            try:
                driver.switch_to.alert.accept()
            except:
                pass
            time.sleep(1)
            continue

    # Pesquisa
    click(driver, (By.ID, "botao_pesquisar"))


def inserir_diferenciacao(driver: webdriver, diferenciacao: dict):
    """Insere uma diferenciação no sistema SGG."""

    try:

        navegar_para_a_lista_de_setores_sgg(driver, diferenciacao["codigo_estabelecimento"])

        # Acessa o setor
        try:
            driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, f"//*[contains(text(),'{diferenciacao['setor']}')]/..").find_elements(By.TAG_NAME, "a")[1])
        except:
            if diferenciacao['setor'] == 'SETOR 01- ADMINISTRATIVO':
                driver.execute_script("arguments[0].click();", driver.find_element(By.XPATH, f"//*[contains(text(),'SETOR 01-  ADMINISTRATIVO')]/..").find_element(By.TAG_NAME, "a"))
            else:
                raise
            
        # Verifica pelo cargo genérico 'ADICIONAR CARGOS/PESSOAS'
        if len(driver.find_elements(By.XPATH, "//*[contains(text(),'ADICIONAR CARGOS/PESSOAS')]")) > 0:
            click(driver, (By.XPATH, "//*[contains(text(),'ADICIONAR CARGOS/PESSOAS')]/../td[4]/input[3]"))
            time.sleep(1)

        # Abre o modal para adicionar o novo cargo
        click(driver, (By.XPATH, "//*[@data-title='Cadastrar novo cargo']"))
        switch_to_frame(driver, (By.XPATH, "//*[contains(@id, 'ext-gen')]/iframe"))

        # Adiciona o novo cargo
        reload_checker = driver.find_element(By.NAME, "descricao_das_atividades")
        send_keys(driver, (By.NAME, "cargo"), diferenciacao["cargo"], retries=1)
        send_keys(driver, (By.NAME, "CBO"), diferenciacao["cbo"])
        click(driver, (By.ID, "check_atividade"))
        send_keys(driver, (By.NAME, "atividade"), diferenciacao["subtitulo"])
        time.sleep(2)
        descricao = diferenciacao["descricao"].replace('\r', '')
        while reload_checker.get_attribute("value") != descricao:
            send_keys(driver, (By.NAME, "descricao_das_atividades"), descricao)
            time.sleep(1)
        click(driver, (By.XPATH, "//*[@data-title='Salvar']"))

        # Retorna para o frame principal
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "iframemeio"))

        # Fecha o modal
        click(driver, (By.CLASS_NAME, "x-tool-close"))

        # Verifica se o cargo foi adicionado na tabela de cargos
        if len(driver.find_element(By.ID, "tab_cargo").find_elements(By.XPATH, f"//*[text()='{diferenciacao['cargo']}']")) == 0:

            # Envia o CBO do cargo
            encontrado = False
            send_keys(driver, (By.ID, "cargo_add"), diferenciacao['cbo'])
            reload_checker = driver.find_elements(By.XPATH, '//*[@id="aux_auto_completa_cargo_add[]_0"]/div')
            if reload_checker:
                while True:

                    # Checa se o cargo apareceu na tabela
                    trs = driver.find_elements(By.XPATH, "//tr[@class='trTabelaListagemTroca' or @class='trTabelaListagem']")
                    for tr in trs:
                        if diferenciacao['cargo'].lower() in tr.text.lower() and diferenciacao['cbo'].lower() in tr.text.lower() and diferenciacao['subtitulo'].lower() in tr.text.lower():
                            tr.click()
                            encontrado = True
                            break

                    if encontrado:
                        break

                    # Muda de página se não encontrou o cargo
                    click(driver, (By.XPATH, "//*[text()='» Próximos resultados']"), retries=1, exception=False, verbose=False)
                    WebDriverWait(driver, 3).until(EC.staleness_of(reload_checker[0]))
                    time.sleep(1) 

        # Salva as alterações
        click(driver, (By.XPATH, "//*[text()='Editar Cadastro']"))

        # Busca a mensagem de sucesso
        while driver.find_element(By.ID, "espaco_mensagens").text == "":
            time.sleep(1)
        return driver.find_element(By.ID, "espaco_mensagens").text
    
    except Exception as e:
        return str(e)