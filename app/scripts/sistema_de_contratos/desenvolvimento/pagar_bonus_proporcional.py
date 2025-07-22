# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para lançar a ocorrência de bônus proporcional para os contratos que serão rescindido no mês de julho 2025"""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from time import sleep
import pandas as pd
import xlwings as xw
from app.utils.selenium_utils import iniciar_firefox, click, click_on_invisible_element, switch_to_frame, alert_is_present, send_keys, select_option, remove_implicit_wait_for
from app.utils.expresso_utils import realizar_login
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.alert import Alert

# Imports locais
from app.config.config import create_context

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================
def pagina_inicial(driver):
    driver.switch_to.default_content()

    # Muda para o frame principal
    switch_to_frame(driver, (By.NAME, "principal"))
    
    # Navega até a página de consulta de cargos
    click_on_invisible_element(driver, (By.XPATH, '(//*[text()="Pagamento Especial"])'))

    # Seleciona o tipo de pagamento especial
    click(driver, (By.NAME, "browser1"))
    sleep(1)

    # Troca a janela para a recem aberta
    driver.switch_to.window(driver.window_handles[-1])

    # Seleciona a opção do bonus proporcional
    send_keys(driver, (By.XPATH, "/html/body/form/div/div[1]/input"), "Bônus por Resultado - SEDUC - Proporcional")
    click(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table/tbody/tr/td[1]/input"))
    click(driver, (By.XPATH, "/html/body/form/center/input"))

    # Troca a janela para a janela principal
    driver.switch_to.window(driver.window_handles[0])
    
    # Muda para o frame principal
    switch_to_frame(driver, (By.NAME, "principal"))

def lancar_ocorrencia(driver, cpf, vinculo, valor, cont):
    try:
        # Preenche o campo CPF
        send_keys(driver, (By.NAME, "CPF"), cpf, check_value=False)
        
        if cont == 0:
            # Clica em incluir
            click(driver, (By.NAME, "Consultar"))
        else:
            # Clica em incluir
            click(driver, (By.NAME, "Continuar"))

        # Seleciona o vinculo
        try:
            remove_implicit_wait_for(driver, select_option, driver, (By.NAME, "txtStatusVinculo"), option_value="N")
        except:
            select_option(driver, (By.NAME, "txtStatusVinculoAux"), option_value="N")
        select_option(driver, (By.NAME, "codVinculo"), option_value=vinculo)
        
        # Preenche os campos de data fim
        send_keys(driver, (By.NAME, "diaFimPagamento"), "31")
        send_keys(driver, (By.NAME, "mesFimPagamento"), "07")
        send_keys(driver, (By.NAME, "anoFimPagamento"), "2025")
        
        # Texto que será inserido no histórico
        historico = """Conforme Lei 23.068 de 11 de novembro de 2024, Autoriza o Chefe do Poder Executivo a instituir na Secretaria de Estado da Educação o Bônus por Resultado no ano de 2025.\n\nRegulamentado pelo Decreto 10.684 de 23 de abril de 2025, Art. 5º § 2º O pagamento a que se refere o art. 5º da Lei nº 23.068, de 2024, nos casos de rescisão contratual ou exoneração, será realizado no momento do acerto financeiro do servidor."""
        
        # Preeche o campo histórico
        send_keys(driver, (By.NAME, "historico"), historico)

        # Seleciona o diploma legal (Lei)
        driver.execute_script("chamaDiploma()")
        driver.switch_to.window(driver.window_handles[-1])
        click(driver, (By.XPATH, "/html/body/center/form/div/div[2]/div/div[2]/table/tbody/tr[1]/td[1]/input"))
        click(driver, (By.XPATH, "/html/body/center/form/input"))
        driver.switch_to.window(driver.window_handles[0])
        switch_to_frame(driver, (By.NAME, "principal"))

        # Preenche o número da lei 
        send_keys(driver, (By.NAME, "numDiplomaLegal"), "23.068", check_value=False)

        # Preenche os campos de data fim
        send_keys(driver, (By.NAME, "diaDL"), "11")
        send_keys(driver, (By.NAME, "mesDL"), "11")
        send_keys(driver, (By.NAME, "anoDL"), "2024")

        # Preenche o campo do valor
        campoValor = driver.find_element(By.NAME, "txtValorInformadoRubrica")
        campoValor.send_keys(valor)
        if not driver.find_element(By.NAME, "txtValorInformadoRubrica").get_attribute("value") == valor:
            raise Exception("Não está inserindo valor correto")

        sleep(2)

        # Tenta até clicar no OK
        while not alert_is_present(driver): 
            # Clica em INCLUIR
            click(driver, (By.ID, "buttonSim"))
            sleep(1)

        # Clica em aceitar o alerta que aparecer
        alert = Alert(driver)
        resposta = alert.text
        alert.accept()

        return resposta
    except Exception as e:
        pagina_inicial(driver)
        return f"Erro ao inserir ocorrência: {e}"

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        
        # Inicia o driver
        with iniciar_firefox() as driver:

            # Realiza o login
            realizar_login(driver)

            # Entra no RHNet
            click(driver, (By.XPATH ,'//*[text()="RHNet"]'))
            
            # Entra na pagina de lançamento e seleciona a ocorrência
            pagina_inicial(driver)

            # Abre a planilha
            wb = xw.Book(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Hudson\remessa04_bonus.xlsx")
            sheet = wb.sheets['Planilha1']

            # Itera sobre as linhas
            i = 1
            cont = 0
            while True:
                i += 1

                # Sai após o último CPF
                if not sheet.range(f'A{i}').value:
                    break

                # Ignora linhas já preenchidas
                if sheet.range(f'D{i}').value and "sucesso" in sheet.range(f'D{i}').value:
                    continue
                
                # Variavel que guarda o status da inclusão
                resposta = None

                try:
                        
                    # Define em variaveis os valroes que serão utilizados
                    
                    cpf = sheet.range(f'A{i}').value.replace("-", "").replace(".", "")
                    vinculo = str(int(sheet.range(f'B{i}').value))
                    valor = f"{sheet.range(f'C{i}').value:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')                    

                    # Inclui a ocorrência para o CPF
                    resposta = lancar_ocorrencia(driver, cpf, vinculo, valor, cont)
                    
                    # Atualiza na planilha o status do lançamento
                    sheet.range(f'D{i}').value=resposta
                    wb.save()
                    cont += 1

                except Exception as e:
                    print(f"Erro ao executar o servidor: {cpf}")

                    # Preenche na planilha o erro que ocorreu
                    sheet.range(f'D{i}').value=f"Erro ao inserir ocorrência: {e}"
                    wb.save()

                    # Volta para a página inicial
                    pagina_inicial(driver)


            print("Finalizooou")
