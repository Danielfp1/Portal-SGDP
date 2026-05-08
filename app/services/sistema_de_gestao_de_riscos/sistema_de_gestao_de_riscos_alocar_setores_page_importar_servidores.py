# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import time
import logging
from datetime import date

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


def importar_funcoes_servidores_service(servidores: list, setores: list) -> list:
    """Importa as funções dos servidores do MDL."""

    # Chama a API para buscar as funções
    response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/importar_funcoes_servidores", json={"servidores": servidores, "setores": setores}, timeout=300)
    data = response.json()

    # Verifica se houve erro
    if data["status"] != "success":
        raise Exception(data["message"])
    
    # Consulta se algum servidor está aposentado
    data["data"] = consultar_aposentadoria(data["data"])
    # Retorna 
    return data["data"]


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
    click(driver, (By.XPATH, "//*[@id='pesquisar_botao']"))

    # Realiza as mudanças
    for mudanca in mudancas:

        try:

            # Realiza a alocação
            alocar_setor(driver, mudanca)
            
        except Exception as e:

            # Manda a mensagem via socket
            logging.error(f"Erro ao alocar setor para o servidor {mudanca}: {str(e)}")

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
        
        while True:
        
            # Insere a diferenciação no SGG
            resposta_do_sistema = inserir_diferenciacao(driver, diferenciacao)
            
            # Verifica por erro
            if "no such element: Unable to locate element" in resposta_do_sistema.lower():
                continue
            
            if "unexpected alert open" in resposta_do_sistema.lower():
                continue
            
            if not "sucesso" in resposta_do_sistema.lower():
                raise Exception(f"Erro ao inserir diferenciação do cargo {diferenciacao['cargo']} no setor {diferenciacao['setor']}: {resposta_do_sistema}")
            
            # Insere a diferenciação no banco
            response = requests_session.post(os.getenv("API_BASE_URL") + "/api/crud/DiferenciacaoEstabelecimento", json={"cargo": diferenciacao["cargo"], "setor": diferenciacao["setor"], "estabelecimento": codigo_estabelecimento, "cbo": diferenciacao["cbo"]}, timeout=600)
            json = response.json()
            break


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


def importar_servidores_sgg(codigo_estabelecimento: int) -> dict:
    """
    Busca todos os servidores da empresa requisitada.

    Args:
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os servidores.

    Returns:
        dict: Resultado da operação com status e mensagem se erro; ou dados se sucesso.
    """
    codigo_estabelecimento = codigo_estabelecimento

    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/buscar_servidores_empresa',
                                json={
                                    'id_empresa': codigo_estabelecimento,
                                    'jsonify': True
                                }, timeout=300)
    response = response.json()

    # Verifica se houve erro
    if response["status"] != "success":
        raise Exception(response["message"])
    
    # Retorna 
    return response["data"]


def importar_setores_sgg(codigo_estabelecimento: int) -> dict:
    """
    Busca todos os setores da empresa requisitada.

    Args:
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os servidores.

    Returns:
        dict: Resultado da operação com status e mensagem se erro; ou dados se sucesso.
    """
    codigo_estabelecimento = codigo_estabelecimento

    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/buscar_setores_empresa',
                                json={
                                    'id_empresa': codigo_estabelecimento,
                                    'jsonify': True
                                }, timeout=300)
    response = response.json()

    # Verifica se houve erro
    if response["status"] != "success":
        raise Exception(response["message"])
    
    # Retorna 
    return response["data"]



def buscar_cargos_empresa_sgg(codigo_estabelecimento: int) -> list:
    """
        Busca todos os cargos da empresa requisitada.

    Args:
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os cargos.

    Returns:
        list: Lista de cargos da empresa requisitada. Exemplo: [{"id_cargo": 1, "cargo": "AUXILIAR ADMINISTRATIVO", "codigo_rh": "4110-05"}, {...}, [...]]
    """
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/buscar_cargos_empresa',
                                json={
                                    "jsonify": True,
                                    "id_empresa": codigo_estabelecimento
                                }, timeout=300)
    json = response.json()
    # Verifica se houve erro
    if json["status"] != "success":
        raise Exception(json["message"])
    cargos = json["data"]

    return cargos


def diferenciar_cargos(mudancas: list, codigo_estabelecimento: int):
    # Chama a API para diferenciar os cargos, retornando a lista de cargos extra, com a descrição das atividades
    _response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_gestao_de_riscos/diferenciar_cargos",
                                json={
                                    "mudancas": mudancas,
                                    "codigo_estabelecimento": codigo_estabelecimento
                                }, timeout=300)
    json = _response.json()
    # Verifica se houve erro
    if json["status"] != "success":
        raise Exception(json["message"])
    diferenciacoes = json["data"]

    return diferenciacoes


def diferenciar_cargos_sgg(setores_lookup: dict, mudancas: list, codigo_estabelecimento: int) -> dict:
    """
        Cria a diferenciação (novos cargos) no sistema do SGG para os cargos enviados; cargos com mesmo nome e função, mas setores diferentes. Caso o cargo já exista, apenas retorna a diferenciação existente (a descrição das atividades do cargo, baseado no setor em que é alocado).

    Args:
        setores_lookup (dict): Dicionário para lookup dos setores, onde a chave é o nome do setor e o valor é o id do setor. Exemplo: {"SETOR ADMINISTRATIVO": 1, "SETOR PEDAGÓGICO": 2, [...]}
        mudancas (list): Lista de mudanças para diferenciar os cargos. Necessário possuir o "setor_a_ser_alocado", "cargo", "cbo", "id_setor", "funcao", "id_cargo" para cada mudança. Exemplo: [{"setor_a_ser_alocado": "SETOR ADMINISTRATIVO", "cargo": "AUXILIAR ADMINISTRATIVO", "cbo": "4110-05", "id_setor": 1, "funcao": "AUXILIAR ADMINISTRATIVO", "id_cargo": 1}, {...}, [...]]
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os cargos.

    Returns:
        dict: Dicionário com as diferenciações existentes, onde a chave é o id do cargo e o valor é a descrição das atividades. Exemplo: {1: "Descrição das atividades do cargo 1", 2: "...", [...]}
    """
    diferenciacoes = diferenciar_cargos(mudancas, codigo_estabelecimento)

    # cargos = {
        # cargo["id_cargo"]: cargo["codigo_rh"]
        # for cargo in buscar_cargos_empresa_sgg(codigo_estabelecimento)
    # }

    # Adiciona os cargos extra no sistema, com a descrição das atividades
    diferenciacoes_existentes = dict()
    for diferenciacao in diferenciacoes:
        # diferenciacao["codigo_rh"] = cargos[diferenciacao["id_cargo"]]
        diferenciacao["id_setor"] = setores_lookup[diferenciacao["setor"]]
        # Chamar a API para adicionar cada diferenciação("Funções" diferentes em um único "Setor") no seu setor apropriado. Funções refere-se ao "Cargo" no sistema SGG.
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/diferenciar_cargo_ByCargo',
                                    json={
                                        "diferenciacao": diferenciacao
                                    }, timeout=300)
        response = response.json()
        # Verifica se houve erro
        if response["status"] != "success":
            raise Exception(response["message"]) 
        # Checa se, ao tentar incluir, o cargo já existia no sistema do SGG (Já cadastrado com o mesmo CBO, Função, Cargo).
        # if response["data"] == "D3006":
            # Caso o cargo não passe pela diferenciação editar o cargo (diferenciacao) no setor correspondente? Ao invés de criar um novo cargo no setor.

            # Não é possível fazer a edição (ideal e correto), devido a API solicitar o código rhnet como mandatório para a edição de cargos; que é opcional tanto no website quanto na documentação. Caso envie o código rhnet irá duplicar o cargo, criando um novo, ao invés de editar o existente.
            # Então deve ser decidido entre duplicar o cargo ou deixá-lo sem a descrição na aba de cargos no sistema do SGG. Por hora, a decisão foi de deixá-lo sem a descrição, para evitar a duplicação de cargos.

            # diferenciacoes_existentes[diferenciacao["id_cargo"]] = diferenciacao["descricao"]
            # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/alterar_cargo_ByCargo',
                                        # json={
                                            # "jsonify": True,
                                            # "id_empresa": codigo_estabelecimento,
                                            # "mudancas": diferenciacao
                                        # }, timeout=300)
            # response = response.json()
            # # Verifica se houve erro
            # if response["status"] != "success":
                # raise Exception(response["message"]) 
        # ========================================================================================================================================
        # DESCOMENTAR PARA PRODUÇÃO
        # ========================================================================================================================================
        # Checa se deve adicionar no banco, ou se a diferenciação já estava inserida.
        if "inserido_banco" not in diferenciacao:
            # Insere a diferenciação no banco
            response = requests_session.post(os.getenv("API_BASE_URL") + "/api/crud/DiferenciacaoEstabelecimento", json={"cargo": diferenciacao["cargo"], "setor": diferenciacao["setor"], "estabelecimento": codigo_estabelecimento, "cbo": diferenciacao["cbo"]}, timeout=600)
            json = response.json()
            if json["status"] != "success":
                raise Exception(json["message"])
        # ========================================================================================================================================
    diferenciacoes = {
        cargo["id_cargo"]: cargo["descricao"]
        for cargo in diferenciacoes
    }
    return diferenciacoes


def buscar_cargos_setor_sgg(codigo_estabelecimento: int, setores: list) -> dict:
    """
    Busca os cargos de cada setor enviado, da empresa requisitada.

    Args:
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os cargos.
        setores (list): Lista de setores para buscar os cargos.

    Returns:
        dict: Dicionário de setores com seus respectivos cargos. Exemplo:
        {
            "SETOR ADMINISTRATIVO": {
                "cargo1": {"id_cargo": 1, "descricao_atividades": "descricao1"},
                "cargo2": {"id_cargo": 2, "descricao_atividades": "descricao2"},
                [...]
            },
            "SETOR PEDAGÓGICO": {
                [...]
        }
    """
    cargos_setor = dict()
    for setor in setores:
        response = requests_session.post(f'{os.getenv("api_base_url")}/api/sgg_api/buscar_cargos_setor',
                                    json={
                                        "jsonify": True,
                                        "id_empresa": codigo_estabelecimento,
                                        "id_setor": setor["id_setor"]
                                    }, timeout=300)
        response = response.json()
        # Verifica se houve erro
        if response["status"] != "success":
            raise Exception(response["message"])
        # Lista dos setores com seus respectivos cargos
        # cargos_setor = {
        #   "SETOR ADMINISTRATIVO": [
        #       {"id_cargo": 1, "cargo": "cargo1", "descricao": "descricao1"},
        #       {cargo2},
        #       {cargo3}
        #   ],
        #   "SETOR PEDAGÓGICO": [cargo1, cargo2, cargo3],
        #   [...]
        # }
        cargos = {
            cargo["cargo"]: cargo
            for cargo in response["data"]
        }
        cargos_setor[setor["setor"]] = cargos
    return cargos_setor
 


def alocar_setores_service_sgg(codigo_estabelecimento: int, mudancas: list) -> dict:
    """
    Aloca os setores dos servidores.

    Args:
        codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os servidores.
        mudancas (list): Lista de servidores a alocar os setores.

    Returns:
        dict: Resultado da operação com status e mensagem se erro; ou dados se sucesso.
    """
    try:
        setores = importar_setores_sgg(codigo_estabelecimento) if codigo_estabelecimento else None
        setores_lookup = {
            setor["setor"]: setor["id_setor"]
            for setor in setores
        }

        diferenciacoes = diferenciar_cargos_sgg(setores_lookup, mudancas, codigo_estabelecimento)
        cargos_setor = buscar_cargos_setor_sgg(codigo_estabelecimento, setores) if codigo_estabelecimento else None

        for setor in setores:
            for mudanca in mudancas:
                if mudanca["setor_a_ser_alocado"] == setor["setor"]:
                    # Se o cargo existir no setor pega a descrição das atividades daquele cargo, daquele setor
                    if mudanca["cargo"] in cargos_setor[setor["setor"]]:
                        mudanca["id_cargo"] = cargos_setor[setor["setor"]][mudanca["cargo"]]["id_cargo"]
                        mudanca["descricao_atividades"] = cargos_setor[mudanca["setor_a_ser_alocado"]][mudanca["cargo"]]["descricao_atividades"]
                    # Se não existir pega a descrição das atividades pela diferenciação
                    else:
                        mudanca["descricao_atividades"] = diferenciacoes[mudanca["id_cargo"]]
                    mudanca["setor"] = setor["setor"]
                    mudanca["id_setor"] = setor["id_setor"]
                    mudanca["id_empresa"] = codigo_estabelecimento
                    mudanca["data_transferencia"] = str(date.today())

                    response = requests_session.post(f'{os.getenv("api_base_url")}/api/sgg_api/realizar_transferencia_servidor',
                                                json={
                                                    "jsonify": True,
                                                    "servidor": mudanca,
                                                    "codigo_estabelecimento": codigo_estabelecimento
                                                }, timeout=300)
                    response = response.json()
                    # Verifica se houve erro
                    if response["status"] != "success":
                        raise Exception(response["message"])
    except Exception as e:
        logging.error(f"Erro ao alocar setores: {str(e)}")
        raise
    else:
        return {"status": "success", "message": "Setores alocados com sucesso."}



def consultar_aposentadoria(servidores: list) -> list:
    """
        Consulta se algum servidor da lista está aposentado no banco de dados.

    Args:
        servidores (list): Lista de servidores para consultar a aposentadoria. Exemplo: [{"codigo_rh": "Vínculo", "cpf": "12345678900", "cargo": "Cargo1", "setor": "Setor1"}, {...}, [...]]

    Returns:
        list: Lista de servidores com a informação de aposentadoria no lugar da "Função". Exemplo: [{"codigo_rh": "Vínculo", "cpf": "12345678900", "funcao": "APOSENTADO", [...]}, {...}]
    """
    # Banco (API)
    response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_gestao_de_riscos/consultar_aposentadoria", json={"servidores": servidores}, timeout=300)
    data = response.json()

    # Verifica se houve erro
    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]