import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from ....utils.selenium_utils import iniciar_chrome, click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input
from ....utils.rhnet_utils import acessar_rhnet 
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

    # Busca a lista de FCs e GRATs na tabela
    fcs_sem_var, fcs_com_var = buscar_fcs_grat(driver)

    # Buscar os detalhes de cada FCs
    detalhar_fcs_sem_var(driver, fcs_sem_var)



def iniciar_nav():
    driver = iniciar_chrome()

    realizar_login_portal_antigo(driver)
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
    return driver



def buscar_fcs_grat(driver: webdriver):
    click(driver, (By.XPATH, "//*[text()=\"Status\"]"))
    fcs_grat = get_table_data(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"))

    fcs_sem_var = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and ("SECAF" not in fcs[3]) and ("EGE" not in fcs[3])
    ]
    fcs_com_var = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and (("SECAF" in fcs[3]) or ("EGE" in fcs[3]))
    ]
    return fcs_sem_var, fcs_com_var


 
def detalhar_fcs_sem_var(driver: webdriver, fcs_sem_var: dict):
    fcs_detalhadas = list()

    for fcs in fcs_sem_var:
        send_keys(driver, (By.NAME, "filtroGridRh"), fcs)
        click(driver, (By.NAME, "selRegistro"))
        click(driver, (By.XPATH, "/html/body/form/center/input"))

        # Busca o valor da fc
        # =============================================================================================
        janela_original = driver.current_window_handle
        click(driver, (By.LINK_TEXT, "Manutenção de Valores FC"))
        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()

        # Obtem todos os dados da tabela de valores
        time.sleep(0.25)
        tables = driver.find_elements(By.TAG_NAME, "table")
        valor = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
        driver.close()

        # Retorna
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        if len(valor) > 2:
            print(f"Possui variáveis. FC/GRAT: {fcs}")
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="Função Comissionada / Gratificação"]'))
            continue
        # =============================================================================================

        # Busca a qt. vagas da fc
        # =============================================================================================
        janela_original = driver.current_window_handle
        click(driver, (By.LINK_TEXT, "Manutenção de Vagas FC"))
        # Muda para o outro contexto
        for _ in driver.window_handles:
            if _ != janela_original:
                driver.switch_to.window(_)
                break
        driver.switch_to.default_content()
        janela_qt_vagas = driver.current_window_handle
        click(driver, (By.NAME, "consOrgao"))
        # Muda para a janela de seleção de Orgão
        for _ in driver.window_handles:
            if _ != janela_original and _ != janela_qt_vagas:
                driver.switch_to.window(_)
                break
        send_keys(driver, (By.NAME, "filtroGridRh"), "309")
        click(driver, (By.NAME, "selRegistro"))
        click(driver, (By.NAME, "OK"))
        # Retorna para a janela de visualização de vagas
        driver.switch_to.window(janela_qt_vagas)
        driver.switch_to.default_content()
        click(driver, (By.ID, "Pesquisar"))

        # Obtem todos os dados da tabela de vagas
        time.sleep(0.5)
        tables = driver.find_elements(By.TAG_NAME, "table")
        vagas = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
        driver.close()

        # Retorna
        del janela_qt_vagas
        driver.switch_to.window(janela_original)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        # =============================================================================================

        # =============================================================================================
        descricao = get_input(driver, (By.NAME, "txtDescricao"))
        simbolo = get_input(driver, (By.NAME, "txtSimbolo"))
        vagas = vagas[1][7]
        valor = valor[1][3]
        valor_somado = float((valor.replace(".", "")).replace(",",".")) * int(vagas)
        detalhes = {
            "descricao": descricao,
            "simbolo": simbolo,
            "cod_fc": fcs,
            "qtde_vagas": vagas,
            "valor_total": valor,
            "valor_somado": valor_somado 
        }
        print(detalhes)

        fcs_detalhadas.append(detalhes)
        time.sleep(0.25)
        click_on_invisible_element(driver, (By.XPATH, '//*[text()="Função Comissionada / Gratificação"]'))
    print("Fim.")




# send_keys(driver, (By.NAME, "filtroGridRH"), tipada["cod_fc"])
# Nota: Identificar se a tipada possuí variação/porte na checagem do fixo, se possuir ajustar de acordo.
# A lista das tipadas virão com todas as tipadas (incluíndo as com variações)