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
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import get_table_data, send_keys, click, clear, click_on_invisible_element, select_option, remove_implicit_wait_for


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def realizar_login(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema MDL (Modulação) usando as credenciais fornecidas.

    Args:
        driver (webdriver): Instância do WebDriver.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: True se o login foi realizado com sucesso, False caso contrário.

    Raises:
        Exception: Se ocorrer um erro ao realizar o login.
    """
    
    # Acessa a página de login
    driver.get("https://modulacao.educacao.go.gov.br")

    # Envia o usuário
    clear(driver, (By.ID, "txtLogin"))
    send_keys(driver, (By.ID, "txtLogin"), os.getenv("usuario_Modulacao"))

    # Envia a senha
    clear(driver, (By.ID, "txtSenha"))
    send_keys(driver, (By.ID, "txtSenha"), os.getenv("senha_Modulacao"))

    # Clica no botão de login
    driver.find_element(By.ID, 'btnLogon').click()

    # Verifica se o login foi realizado com sucesso. A modulação não mostra indicador de usuário/senha inválidos
    try:
        driver.find_element(By.XPATH, '//*[text()="Consultar Modulação Servidor"]')
        return True
    
    # Se não encontrou o elemento, o login falhou
    except:
        driver.quit()

        # Envia mensagem de erro para o frontend de acordo com a flag socket
        if socket:
            socketio.emit('login_error', {'sistema': 'Modulacao', 'message': 'Tempo de espera excedido.'})

        # Se o login falhou, lança exceção
        if exception:
            raise Exception("Erro ao realizar login no sistema Expresso.")
        
        
        # Retorna False se o login falhou
        return False
    

def consultar_modulacao_servidor(driver: webdriver, cpf: str, vinculo: str) -> None:
    """
    Consulta a modulação de um servidor no sistema MDL (Modulação) usando o CPF fornecido.
    """

    # Navega para a página de consulta
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))

    while True:

        try:

            # Consulta o vínculo
            reload_checker = driver.find_element(By.ID, "cphFuncionalidade_gdvLotacao")
            break

        except NoSuchElementException:

            # Verifica se houve erro na consulta
            if driver.find_element(By.XPATH, '//*[text()="500 Internal Server Error"]'):
                driver.get("https://modulacao.educacao.go.gov.br")
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))
                continue

            # Se não foi erro de servidor, lança a exceção
            raise

    send_keys(driver, (By.ID, "cphFuncionalidade_txtServidor_TxtCodigo"), cpf)
    click(driver, (By.XPATH,"//*[text()='Secretaria de Estado da Educação']")) # Clica na lupa para tirar foco do CPF e pesquisar
    select_option(driver, (By.NAME, "ctl00$cphFuncionalidade$ddlVinculo"), option_value=vinculo)
    click(driver, (By.ID, "cphFuncionalidade_btnListar"))
    time.sleep(2)
    WebDriverWait(driver, 10).until(EC.staleness_of(reload_checker))

    # Coleta os dados da página
    data = {}

    while True:
        try:

            # Busca os cargos
            cargo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvCargo"))
            for row in cargo[1:]:

                # Verifica se há cargos
                if row[0] == 'Nenhum cargo encontrado.':
                    data["cargo"] = None
                    continue

                # Adiciona os dados do cargo
                data["cargo"] = {
                    "vinculo": row[0],
                    "cargo": row[1],
                    "data_inicio": row[2],
                    "data_fim": row[3]
                }
                break
            break

        except NoSuchElementException:

            try:

                # Verifica se houve erro de servidor
                if driver.find_elements(By.XPATH, r"//*[contains(text(),'Server Error')]"):

                    # Navega para a página de consulta
                    driver.get("https://modulacao.educacao.go.gov.br/ConsultarModulacaoServidor.aspx")
                    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))

                    # Consulta o vínculo
                    reload_checker = driver.find_element(By.ID, "cphFuncionalidade_gdvLotacao")
                    send_keys(driver, (By.ID, "cphFuncionalidade_txtServidor_TxtCodigo"), cpf)
                    click(driver, (By.XPATH,"//*[text()='Secretaria de Estado da Educação']")) # Clica na lupa para tirar foco do CPF e pesquisar
                    select_option(driver, (By.NAME, "ctl00$cphFuncionalidade$ddlVinculo"), option_value=vinculo)
                    click(driver, (By.ID, "cphFuncionalidade_btnListar"))
                    time.sleep(2)
                    WebDriverWait(driver, 10).until(EC.staleness_of(reload_checker))
                    continue

            except:
                pass

            # Se não foi erro de servidor, lança a exceção
            raise

    # Verifica as ocorrências
    ocorrencias = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvAfastamentos"))
    data["ocorrencias"] = []
    for row in ocorrencias[1:]:

        # Verifica se não há afastamentos
        if row[0] == "Nenhum afastamento encontrado.":
            data["ocorrencias"] = None
            break

        # Adiciona os dados da ocorrência
        data["ocorrencias"].append({
            "origem": row[0],
            "vinculo": row[1],
            "ocorrencia": row[2],
            "inicio": row[3],
            "fim": row[4],
        })

    # Busca a lotação
    lotacoes = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvLotacao"))
    data["lotacoes"] = []
    for row in lotacoes[1:]:
        
        # Verifica se a lotação está vazia
        if row[0] == "Nenhuma modulação encontrada.":
            data["lotacoes"] = None
            break

        # Adiciona os dados da lotação
        lotacao = {
            "unidade": row[1],
            "inep": row[2],
            "tipo_unidade": row[3],
            "tipo_lotacao": row[4],
            "porte_tipo": row[5],
            "data_inicial": row[6],
            "data_final": row[7],
            "data_modulacao": row[8]
        }
        data["lotacoes"].append(lotacao)
        
    # Busca as funções administrativas
    data["funcoes_adm_mag"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterio")) > 0:
        funcoes_adm = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterio"))
        for row in funcoes_adm[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "ch_semanal": row[3],
                "turno": row[4],
                "tipo_ch": row[5],
                "data_inicial": row[6],
                "data_final": row[7],
                "data_modulacao": row[11]
            }
            data["funcoes_adm_mag"].append(funcao)

    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterioRegencia")) > 0:
        funcoes_adm = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterioRegencia"))
        for row in funcoes_adm[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "curso": row[3],
                "serie": row[4],
                "turma": row[5],
                "caracteristica": row[6],
                "turno": row[7],
                "ch_semanal": row[8],
                "tipo_ch": row[9],
                "data_inicial": row[10],
                "data_final": row[11],
                "data_modulacao": row[12]
            }
            data["funcoes_adm_mag"].append(funcao)

    # Busca as funções de regência
    data["funcoes_regencia"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModRegencia")) > 0:
        funcoes_regencia = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModRegencia"))
        for row in funcoes_regencia[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "curso": row[2],
                "serie": row[3],
                "turma": row[4],
                "tipo_turma": row[5],
                "turno": row[6],
                "unidade": row[7],
                "disciplina": row[8],
                "ch": row[9],
                "tipo_ch": row[10],
                "substituicao": row[11],
                "data_inicial": row[12],
                "data_final": row[13],
                "data_modulacao": row[14]
            }
            data["funcoes_regencia"].append(funcao)

    # Busca os reagrupamentos
    data["funcoes_reagrupamento"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvReagrupamento")) > 0:
        funcoes_reagrupamento = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvReagrupamento"))
        for row in funcoes_reagrupamento[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "disciplina": row[3],
                "curso": row[4],
                "serie": row[5],
                "turma": row[6],
                "turno": row[7],
                "semestre": row[8],
                "ch": row[9],
                "tipo_ch": row[10],
                "substituicao": row[11],
                "data_inicial": row[12],
                "data_final": row[13],
                "data_modulacao": row[14]
            }
            data["funcoes_reagrupamento"].append(funcao)

    # Busca as funções de programas
    data["funcoes_programas"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvComplemento")) > 0:
        funcoes_programas = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComplemento"))
        for row in funcoes_programas[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "projeto": row[2],
                "unidade": row[3],
                "ch_semanal": row[4],
                "tipo_ch": row[5],
                "substituicao": row[6],
                "data_inicial": row[7],
                "data_final": row[8],
                "data_modulacao": row[9]
            }
            data["funcoes_programas"].append(funcao)

    # Busca o resumo da modulação
    resumo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvResumoModulacao"))
    data["resumo"] = []
    for row in resumo[1:]:
        
        # Linhas de resumo
        if row[0] == '\xa0':
            continue

        if row[0] == 'Nenhum resumo disponível.':
            data["resumo"] = None
            continue

        # Adiciona os dados do resumo
        data["resumo"].append({
            "modulacao": row[0],
            "tipo": row[1],
            "integral": row[2],
            "parcial": row[3],
            "total": row[4],
            "observacao": None,
        })

    # Busca o comparativo com o RHNet
    comparativo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComparativo"))
    if comparativo[2][0] == 'Nenhum comparativo encontrado.':
        data["comparativo"] = None
    else:
        data["comparativo"] = {
            "RHNET": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            },
            "MDL": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            }
        }

    # Busca o comparativo com o RHNet
    comparativo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComparativo"))
    if comparativo[2][0] == 'Nenhum comparativo encontrado.':
        data["comparativo"] = None
    else:
        data["comparativo"] = {
            "RHNET": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            },
            "MDL": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            }
        }

    # Retorna os dados
    return data