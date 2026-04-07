import time

from selenium import webdriver
from selenium.webdriver.common.by import By

from ....utils.selenium_utils import iniciar_chrome, click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input
from ....utils.expresso_utils import realizar_login_portal_antigo


def buscar_tipadas_banco():
    # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_fcs/finalizar_atualizacao_base')
    pass


def atualizar_tipadas():
    driver = iniciar_nav()

    # Vai para a página da tabela de FCs e GRATs
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Função Comissionada / Gratificação"]'))
    time.sleep(0.25)

    # Busca a lista de FCs e GRATs na tabela
    fcs_sem_var, fcs_com_var = buscar_fcs_grat(driver)

    # Buscar os detalhes de cada FCs e GRATs
    fcs_sem_var_detalhadas = detalhar_fcs_sem_var(driver, fcs_sem_var)
    fcs_com_var_detalhadas = detalhar_fcs_com_var(driver, fcs_com_var) 


def iniciar_nav():
    driver = iniciar_chrome()

    realizar_login_portal_antigo(driver)
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
    return driver


def buscar_fcs_grat(driver: webdriver) -> list:
    """
    Extrai os códigos das FCs e GRATs, separando-as em quais possuem variáveis e quais não possuem variáveis. As FCs e GRATs que são diferenciadas por porte são consideradas como NÂO possuindo variação.

    Args:
        driver (WebDriver): Instância do WebDriver.

    Returns:
        list[str]: Duas listas de códigos de FCs e GRATs. lista_01 = fcs_sem_var; lista_02 = fcs_com_var.
    """
    # Lista dos simbolos de FCs e GRATs que não são utilizadas.
    NAO_UTILIZADAS = ("FCE", "FCEPI - 2A", "FCEPI - 2B", "FCEPI - 2C", "FCEPI - 3A", "FCEPI - 3B", "FCEPI - 3C", "FCEPI - 1A", "FCEPI - 1B", "FCEPI - 1C", "FCEPI", "FCEPI - 1A", "FCEPI - 1B", "FCEPI - 1C", "FCEPI 2A", "FCEPI 2B", "FCEPI 2C", "ART", "AUX. LOCOMOCAO - SEDUC/PM")

    click(driver, (By.XPATH, "//*[text()=\"Status\"]"))
    fcs_grat = get_table_data(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"))

    fcs_sem_var = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and (fcs[5] != "Inativo") and (fcs[3] not in NAO_UTILIZADAS) and ("SECAF" not in fcs[3]) and ("EGE" not in fcs[3])
    ]
    fcs_com_var = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and (fcs[5] != "Inativo") and (fcs[3] not in NAO_UTILIZADAS) and (("SECAF" in fcs[3]) or ("EGE" in fcs[3]))
    ]
    return fcs_sem_var, fcs_com_var

 
def detalhar_fcs_sem_var(driver: webdriver, fcs_sem_var: list) -> list:
    """
    Consulta os detalhes de cada FCs e GRATs passadas. Devem ser FCs e GRATs que não possuem variáveis, passadas uma lista de seus respectivos códigos. As FCs e GRATs que são diferenciadas por porte são consideradas como NÂO possuindo variação.

    Args:
        driver (WebDriver): Instância do WebDriver.
        fcs_sem_var (list[str]): Lista de codigos das FCs e GRATs a serem detalhadas.

    Returns:
        list[dict]: Lista das FCs e GRATs detalhadas. list = [{"simbolo": simbolo, "cod_fc": fcs, "qtde_vagas": vagas, "valor_total": valor, "valor_somado": valor_somado}, {...}]
    """
    # Lista de FCs e GRATs que possuem diferenciação por porte. Essas NÂO são consideradas como possuindo variação.
    FCS_COM_PORTE = ("240", "241", "242", "243", "244")
    fcs_detalhadas = list()

    # Os time.sleep são necessários para não dar overload do website do RHNET
    # Caso sejam removidos a página, eventualmente, não consegue acompanhar a velocidade do Selenium e falha o código
    for fcs in fcs_sem_var:
        # Filtra pelo cod da FCs e consulta
        time.sleep(0.25)
        send_keys(driver, (By.NAME, "filtroGridRh"), fcs)
        time.sleep(0.25)
        click(driver, (By.NAME, "selRegistro"))
        click(driver, (By.XPATH, "/html/body/form/center/input"))
        time.sleep(0.25)

        # =============================================================================================
        # Busca o valor da fc (Manutenção de Valores FC)
        # =============================================================================================
        janela_original = driver.current_window_handle
        click(driver, (By.LINK_TEXT, "Manutenção de Valores FC"))

        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()

        # Obtem todos os dados de todas as tabelas
        while not driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"):
            time.sleep(1)
        tables = driver.find_elements(By.TAG_NAME, "table")
        # Pega os dados apenas da quarta tabela (a que possui os valores)
        valor_table = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
        # Fecha a janela de "Manutenção de Valores FC"
        driver.close()

        # Retorna para a página de consulta
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        # Se a tabela de valores possuir mais de uma diferenciação e não são as classificadas por porte vai para a próxima FCs
        if len(valor_table) > 2 and fcs not in FCS_COM_PORTE:
            print(f"FCs/GRATs inesperada, com variáveis: {fcs}")
            click(driver, (By.XPATH, "/html/body/form/center/input[3]"))
            continue
        # =============================================================================================
        # Busca a qt. vagas da FCs (Manutenção de Vagas FC)
        # =============================================================================================
        janela_original = driver.current_window_handle
        click(driver, (By.LINK_TEXT, "Manutenção de Vagas FC"))
        time.sleep(0.5)

        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()
        janela_qt_vagas = driver.current_window_handle
        click(driver, (By.NAME, "consOrgao"))
        time.sleep(0.5)

        # Muda para a janela de seleção de Orgão
        for _ in driver.window_handles:
            if _ != janela_original and _ != janela_qt_vagas:
                driver.switch_to.window(_)
                break
        # Filtra pela SEDUC
        send_keys(driver, (By.NAME, "filtroGridRh"), "309")
        click(driver, (By.NAME, "selRegistro"))
        click(driver, (By.NAME, "OK"))

        # Retorna para a janela de visualização de vagas
        driver.switch_to.window(janela_qt_vagas)
        driver.switch_to.default_content()
        click(driver, (By.ID, "Pesquisar"))

        # Obtem todos os dados de todas as tabelas
        while not driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"):
            time.sleep(1)
        tables = driver.find_elements(By.TAG_NAME, "table")
        # Pega os dados apenas da quarta tabela (a que possui as vagas)
        vagas_table = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
        driver.close()

        # Retorna para a página de consulta
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        # =============================================================================================
        # =============================================================================================
        # Busca a descrição e código da FCs na página de consulta
        descricao = get_input(driver, (By.NAME, "txtDescricao"))
        simbolo = get_input(driver, (By.NAME, "txtSimbolo"))

        # Salva na lista de retorno
        i = 1
        while i < 4:
            vagas = vagas_table[i][7]
            valor = valor_table[i][3]
            valor_somado = float((valor.replace(".", "")).replace(",",".")) * int(vagas)
            fcs_detalhadas.append({
                "descricao": descricao,
                "simbolo": simbolo,
                "cod_fc": fcs,
                "qtde_vagas": vagas,
                "valor_total": valor,
                "valor_somado": valor_somado
            })
            # Continua o loop se for FCs que possuem diferenciação por porte
            if fcs not in FCS_COM_PORTE: break
            i = i + 1

        # Botão "OK" — retorna a página de FCs e GRATs gerais
        click(driver, (By.XPATH, "/html/body/form/center/input[3]"))
    return fcs_detalhadas


def detalhar_fcs_com_var(driver: webdriver, fcs_com_var: list) -> list:
    pass

# send_keys(driver, (By.NAME, "filtroGridRH"), tipada["cod_fc"])
# Nota: Identificar se a tipada possuí variação/porte na checagem do fixo, se possuir ajustar de acordo.
# A lista das tipadas virão com todas as tipadas (incluíndo as com variações)