# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import time
import logging

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from sqlalchemy import text

# Imports locais
from app.config.requests import requests_session
from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear
from app.utils.log_utils import registrar_log
from app.config.db import db
from app.utils.mdl_utils import realizar_login, consultar_modulacao_servidor
from app.config.socketio import socketio
from app.utils.sgg_utils import extrair_dados_tabela_funcionarios_sgg, login_sgg, acessar_primeiro_servidor_e_extrair_setores, alocar_setor, inserir_diferenciacao, navegar_para_a_lista_de_funcionarios_sgg

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

driver = None
sessao_sgg = False
sessao_mdl = False

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def importar_servidores_service(codigo_estabelecimento: str) -> list: 
    """Importa os servidores do sistema SGG."""

    global driver
    global sessao_sgg

    # Inicia o driver se ele não estiver iniciado
    if not sessao_sgg:
        driver = iniciar_chrome()
        login_sgg(driver)
        sessao_sgg = True
    else:
        try:
            driver.get("https://app.sgg.net.br/index.php")
        except:
            driver = iniciar_chrome()
            login_sgg(driver)

    # Extrai os dados da tabela de funcionários
    servidores = extrair_dados_tabela_funcionarios_sgg(driver, codigo_estabelecimento)

    return servidores

def importar_setores_service(codigo_estabelecimento: str) -> list:
    """Importa os setores do sistema SGG."""

    global driver
    global sessao_sgg

    # Inicia o driver se ele não estiver iniciado
    if not sessao_sgg:
        driver = iniciar_chrome()
        login_sgg(driver)
        sessao_sgg = True

    # Extrai os dados da tabela de funcionários
    setores = acessar_primeiro_servidor_e_extrair_setores(driver, codigo_estabelecimento)

    return setores


def importar_funcoes_servidores_service(servidores: list) -> list:
    """Importa as funções dos servidores do MDL."""

    # Chama a API para buscar as funções
    response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/importar_funcoes_servidores", json={"servidores": servidores}, timeout=300)
    data = response.json()

    # Verifica se houve erro
    if data["status"] != "success":
        raise Exception(data["message"])
    
    # Retorna 
    return data["data"]

    # global driver
    # global sessao_mdl

    # for servidor in servidores:

    #     # Busca as funções do servidor
    #     funcoes = db.session.execute(text(f"""
    #         SELECT
    #             STRING_AGG(funcoes_distintas.descricao, ', ') WITHIN GROUP (ORDER BY funcoes_distintas.descricao) AS funcoes
    #         FROM (
    #             SELECT DISTINCT
    #                 f.descricao
    #             FROM SGDP_MODULACOES m
    #             JOIN SGDP_VINCULOS v ON v.id = m.vinculo_id
    #             JOIN SGDP_FUNCOES f ON f.id = m.funcao_id
    #             WHERE 
    #                 v.vinculo = {servidor["Código RH"]}
    #                 AND m.data_retirada IS NULL
    #                 AND f.descricao <> 'COMPLEMENTO DE REDUÇÃO DE CARGA HORÁRIA AUTORIZADO'
    #         ) AS funcoes_distintas
    #     """)).fetchone()

    #     # # Verifica os casos que não possuem funções
    #     # if funcoes is None:

    #     #     # Verifica se o MDL já está aberto
    #     #     if not sessao_mdl:
    #     #         sessao_mdl = True
    #     #         realizar_login(driver)
    #     #     else:
    #     #         driver.get("https://modulacao.educacao.go.gov.br")
            
    #     #     # Consulta o servidor no MDL
    #     #     data = consultar_modulacao_servidor(driver, servidor["CPF"], servidor["Código RH"])

    #     #     # Verifica por aposentadoria
    #     #     if data["ocorrencias"]:
    #     #         ocorrencia = next((ocorrencia for ocorrencia in data["ocorrencias"] if "Aposentadoria" in ocorrencia["ocorrencia"]), None)
    #     #         servidor["Observação"] = f"{ocorrencia['ocorrencia']} em {ocorrencia['inicio']}" if ocorrencia else "Não modulado."

    #     # Adiciona a chave "Funções" ao servidor
    #     servidor["Funções"] = funcoes[0] if funcoes else "Não modulado"

    # # Ordena os servidores pela função
    # servidores.sort(key=lambda x: (x["Funções"] is None, x["Funções"]))

    # return servidores


def alocar_setores_service(mudancas: list) -> bool:
    """Aloca os setores dos servidores no sistema SGG."""

    global driver
    global sessao_sgg

    # Inicia o driver se ele não estiver iniciado
    if not sessao_sgg:
        driver = iniciar_chrome()
        login_sgg(driver)
        sessao_sgg = True
    else:
        driver.get("https://app.sgg.net.br/index.php")

    # Navega para a página
    driver.switch_to.default_content()
    click(driver, (By.XPATH, "//*[text()='Empresas']"))
    switch_to_frame(driver, (By.NAME, "iframemeio"))
    click(driver, (By.XPATH, "//*[contains(text(),'Funcionário')]"))
    click(driver, (By.XPATH, "//*[text()='Pesquisar']"))

    # Realiza as mudanças
    for mudanca in mudancas:

        try:

            # Realiza a alocação
            alocar_setor(driver, mudanca)

            # Manda a mensagem via socket
            if "sucesso" in mudanca["Resultado"].lower():
                socketio.emit('setor_alocado', {"status": "success", "mensagem": mudanca["Resultado"], "Código RH": mudanca["Código RH"]})
            else:
                socketio.emit('setor_alocado', {"status": "error", "mensagem": mudanca["Resultado"], "Código RH": mudanca["Código RH"]})

        except Exception as e:

            # Manda a mensagem via socket
            logging.error(f"Erro ao alocar setor para o servidor {mudanca}: {str(e)}")
            socketio.emit('setor_alocado', {"status": "error", "mensagem": str(e), "Código RH": mudanca})

    return mudancas


def diferenciar_cargos(mudancas: list, codigo_estabelecimento: str) -> None:
    """Diferencia os cargos dos servidores."""

    global driver
    global sessao_sgg

    # Chama a API para diferenciar os cargos
    response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/diferenciar_cargos", json={"mudancas": mudancas, "codigo_estabelecimento": codigo_estabelecimento}, timeout=600)
    json = response.json()

    # Verifica se houve erro
    if json["status"] != "success":
        raise Exception(json["message"])

    # Inicia o driver se ele não estiver iniciado
    if not sessao_sgg:
        driver = iniciar_chrome()
        login_sgg(driver)
        sessao_sgg = True
    else:
        driver.get("https://app.sgg.net.br/index.php")

    # Insere as novas diferenciações no banco
    diferenciacoes = json["data"]
    for diferenciacao in diferenciacoes:
        resposta_do_sistema = inserir_diferenciacao(driver, diferenciacao)
        if not "sucesso" in resposta_do_sistema.lower():
            raise Exception(f"Erro ao inserir diferenciação do cargo {diferenciacao['cargo']} no setor {diferenciacao['setor']}: {resposta_do_sistema}")
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/crud/DiferenciacaoEstabelecimento", json={"cargo": diferenciacao["cargo"], "setor": diferenciacao["setor"], "estabelecimento": codigo_estabelecimento, "cbo": diferenciacao["cbo"]}, timeout=600)
        json = response.json()


def limpar_setores_service(setores: list, codigo_estabelecimento) -> bool:
    """Limpa os setores dos servidores no sistema SGG."""

    global driver
    global sessao_sgg

    # Inicia o driver se ele não estiver iniciado
    if not sessao_sgg:
        driver = iniciar_chrome()
        login_sgg(driver)
        sessao_sgg = True
    else:
        driver.get("https://app.sgg.net.br/index.php")

    # Realiza as mudanças
    if setores:

        for setor in setores:

            # Filtra os servidores do estabelecimento e setor
            navegar_para_a_lista_de_funcionarios_sgg(driver, codigo_estabelecimento, setor['Setor'])

            # Limpa os setores dos servidores
            while driver.find_elements(By.XPATH, "//tr[@class='trTabelaListagemTroca' or @class='trTabelaListagem']"):
                click(driver, (By.ID, "btn_emitir0_0"))
                click(driver, (By.XPATH, "//td[text()='Profissiografia']"))
                click(driver, (By.XPATH, f"//input[@value='{setor['Setor']}']/../../../td[7]/input"))
                driver.switch_to.alert.accept()
                click(driver, (By.ID, "id_adiciona_salvar"))
                click(driver, (By.NAME, "pesquisar"))

            # Remove os cargos do setor
            click(driver, (By.XPATH, "//*[contains(text(),'Quadro Funcional')]"))
            tab = driver.find_element(By.XPATH, f"//*[contains(text(),'{setor['Setor']}')]/../../table[2]")
            while tab.find_elements(By.TAG_NAME, "tr")[1:]:
                click(driver, (By.XPATH, f"//*[contains(text(),'{setor['Setor']}')]/../../table[2]/tbody/tr[2]/td[5]/input"))
            click(driver, (By.XPATH, "//*[text()='Salvar']"))

            # Busca a mensagem de sucesso
            time.sleep(1)
            while driver.find_element(By.ID, "espaco_mensagens").text == "":
                time.sleep(1)
            resultado = driver.find_element(By.ID, "espaco_mensagens").text

            # Verifica se houve erro
            if "sucesso" not in resultado.lower():
                raise Exception(f"Erro ao limpar setor {setor['Setor']}: {resultado}")
            response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/limpar_diferenciacoes_setor", json={"setor": setor['Setor'], "codigo_estabelecimento": codigo_estabelecimento})
            json = response.json()
            if json["status"] != "success":
                raise Exception(json["message"])    

        return {"status": "success", "message": resultado}