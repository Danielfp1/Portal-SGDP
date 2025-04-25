# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões


# Imports de terceiros
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.socketio import socketio
from app.utils.exceptions import ErroTirarPrintContracheque
from app.utils.selenium_utils import click, get_table_data, send_keys, clear, switch_to_frame, click_on_invisible_element, select_option, alert_is_present

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def acessar_rhnet(driver: webdriver.Chrome):
    """
    Acessa o sistema RHNet com uma instância do WebDriver já logada.
    """
    try:
        # Acessa a página do expresso
        driver.get("https://aplicacoes.expresso.go.gov.br/")

        # Entra no sistema RHNet
        click(driver, (By.XPATH, '//*[text()="RHNet"]'))
    
    except Exception as e:
        raise Exception(f"Erro ao acessar o RHNet: {str(e)}")

def consultar_ocorrencias(driver: webdriver.Chrome, cpf: str, vinculo: str = None) -> list:
    """
    Consulta as ocorrências de um funcionário no sistema RHNet.

    Args:
        driver (webdriver.Chrome): Instância do WebDriver.
        cpf (str): CPF do funcionário.
        vinculo (str, optional): Vínculo do funcionário. Se não informado, procura em todos os vínculos.

    Returns:
        list: Lista de ocorrências encontradas.
    """

    # Consulta o CPF
    click(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
    cpf_field = driver.find_element(By.NAME, "CPF")
    send_keys(driver, (By.NAME, "CPF"), cpf)
    click(driver, (By.NAME, 'Consultar'))
    WebDriverWait(driver, 10).until(EC.staleness_of(cpf_field))

    # Consulta o vínculo
    if vinculo:
        select_options = [option.text for option in driver.find_element(By.NAME, "codVinculo").find_elements(By.TAG_NAME, "option") if option.text]
        for i in reversed(range(len(select_options))):

            if not select_options[i]:
                continue

            cpf_field = driver.find_element(By.NAME, "CPF")
            send_keys(driver, (By.NAME, "codVinculo"), select_options[i])
            click(driver, (By.NAME, 'Consultar'))
            WebDriverWait(driver, 10).until(EC.staleness_of(cpf_field))

            if not EC.alert_is_present()(driver):
                break

    return driver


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
    Dados_da_Invalidacao: str = None
) -> list[dict]:
    """
    Busca ocorrências no RHNet com filtros avançados.
    
    Args:
        driver: Instância do WebDriver
        cpf: CPF a ser consultado
        vinculo: Vínculo a ser consultado
        valor: Texto para busca genérica (ignorado se usar qualquer arg de coluna ->)
    
        Identificador,
        Rubrica,
        Tipo_de_Ocorrencia,
        Grupo_de_Ocorrencia,
        Data_da_Transacao,
        Data_de_Inicio, 
        Data_de_Termino,
        Data_de_Invalidacao,
        Dados_da_Invalidacao
            -> Valor que será buscados na coluna com respectivo nome do argumento, se tiver vazio é ignorado
            (aceitam "!=valor" para encontrar as linhas com valores que são diferentes da busca)

    Returns:
        Lista de dicionários com os dados das ocorrências que atendem à busca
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
    
    try:
        # Primeiro verifica se o select existe e está visível
        select_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "codVinculo"))
        )
        
        if select_element.is_enabled():
            # JavaScript otimizado e com fallback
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
            # Passa o elemento como argumento para garantir o escopo correto
            success = driver.execute_script(script, select_element)
            
            if not success:
                print(f"Vínculo {vinculo} não encontrado nas opções")
                return False
            
            # Verificação adicional
            selected_value = driver.execute_script("return arguments[0].value;", select_element)
            if selected_value != str(vinculo):
                print("A seleção de vínculo não foi aplicada corretamente")
                return False
        else:
            print("Select desabilitado (único vínculo)")
            
    except Exception as e:
        print(f"Erro ao selecionar vínculo: {str(e)}")
        return False
    
    click(driver, (By.NAME, "Consultar"))
    
    # Pega os dados da tabela no formato lista de listas
    table_data = get_table_data(driver, (By.XPATH, '//div[@class="dataTables_scrollBody"]//tbody'))
    
    # Mapeia as colunas pra poder fazer a busca (nome -> índice)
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

    # Considera pra busca só os parâmetros fornecidos (que são não nulos)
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
    
    for linha in table_data:
        # Cria um dicionário com os valores das colunas
        linha_dict = {
            nome: linha[indice].strip()
            for nome, indice in COLUNAS.items()
        }

        if parametros_fornecidos:
            # Começa assumindo que corresponde, se ver que é diferente do valor buscado seta pra False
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
                
        #  Se não passar nenhuma coluna pra buscar, só busca os registros que contém o que foi passado como "valor" em qualquer lugar da tabela
        elif valor:
            if any(valor.strip() in celula.strip() for celula in linha[1:10]):
                linhas_correspondentes.append(linha_dict)
                
        else:
            raise ValueError("Nenhum critério de busca especificado")
    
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
    