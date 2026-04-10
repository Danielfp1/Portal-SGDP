# Imports padrões
import os
import sys
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait, Select
from datetime import datetime

# Imports locais
from app.config.config import create_context
from app.utils.expresso_utils import realizar_login, realizar_login_with_credentials #Fazer o login
from app.utils.selenium_utils import iniciar_chrome, click, send_keys, clear, click_on_invisible_element, wait_for_staleness_or_timeout, get_table_data, alert_is_present, select_option


def lancar_gozo_suspensao_de_ferias():
    
    arquivo_excel = r"C:\Users\70382902157\Downloads\ferias_licencas_2025-10-09_09-58-36.xlsx"
    
    df_excel = pd.read_excel (arquivo_excel)
    
    df_excel['inicio_gozo_suspenso'] = pd.to_datetime(df_excel['inicio_gozo_suspenso'], errors='coerce')
    df_excel['fim_gozo_suspenso'] = pd.to_datetime(df_excel['fim_gozo_suspenso'], errors='coerce')
        
    with iniciar_chrome() as driver:
        
        # Realiza login no Expresso
        realizar_login_with_credentials (driver, username="06343161171", senha="1072697Ass")
        
        # Entra no RHNet
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))
        
        # Entra no frame principal
        driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
        
        # cpf_desejado = "343.154.541-68"

        # # Filtra só o CPF desejado
        # df_filtrado = df_excel[df_excel['cpf'] == cpf_desejado]
        
        for i, row in df_excel.iterrows():
        # for i, row in df_filtrado.iterrows():
            cpf = str(row['cpf'])
            vinculo = str(row['vinculo'])
            vinculo_cargo = str(row['vinculo_cargo'])
            data_inicio = pd.to_datetime(row['inicio_gozo_suspenso'])
            data_fim = pd.to_datetime(row['fim_gozo_suspenso'])
            
            # Quebramos a data em partes
            dia_inicio = data_inicio.day
            mes_inicio = data_inicio.month
            ano_inicio = data_inicio.year
            
            dia_fim = data_fim.day
            mes_fim = data_fim.month
            ano_fim = data_fim.year
        
        
            try:
                print(f"Processando CPF: {cpf} do vinculo: {vinculo}")
                
                # Abertura do menu
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Ocorrências Servidor"]'))
                
                # abertura
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Afastamento"]'))
                
                # Preenche o CPF do Servidor
                send_keys(driver, (By.NAME, "CPF"), cpf)
                
                # Guarda a Janela Atual
                janela_principal = driver.current_window_handle
                
                # Clica nos 3 pontos que leva a (Consulta Tipo de Ocorrência de Afastamento)
                click_on_invisible_element(driver,(By.NAME, "consultarTO"))
                
                # leva pra próxima página 
                driver.switch_to.window(driver.window_handles[-1])
                
                # Escreve o que precisamos na barra de pesquisa
                send_keys(driver,(By.NAME, "filtroGridRh"), "Gozo de Férias")
                
                # Clica no registro específico pelo name e value
                click_on_invisible_element(driver, (By.XPATH, '//input[@name=\'selRegistro\' and @value=\'1224\']'))
                
                # Clica em OK
                click_on_invisible_element(driver,(By.XPATH, '//input[@value="OK" ]'))
                print("Deu certo!")
                
                # Volta para a janela principal
                driver.switch_to.window(janela_principal)
                
                # Reentra no frame principal 
                # driver.switch_to.default_content()   # sai de qualquer frame antigo
                driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
                
                # Clica em Incluir
                click_on_invisible_element(driver,(By.NAME, "ok"))
            
                # seleciona o elemento pelo id
                select_element = driver.find_element(By.ID, "vinculo") # Guarda o Elemento que estamos pegando
                select = Select(select_element)     

                # seleciona pelo valor do Excel
                for option in select.options:       # temos uma lista 
                    if str(vinculo_cargo) in option.text:  # retorna todas as opções 
                        select.select_by_visible_text(option.text)   # é um metodo para selecionar na caixa box
                        break

                # Data de inicio do excel:
                send_keys(driver, (By.NAME, "dataInicioDia"), str(dia_inicio))
                send_keys(driver, (By.NAME, "dataInicioMes"), str(mes_inicio))
                send_keys(driver, (By.NAME, "dataInicioAno"), str(ano_inicio))
                        
                
                # Data de termino do excel:
                send_keys(driver, (By.NAME, "dataTerminoDia"), str(dia_fim))
                send_keys(driver, (By.NAME, "dataTerminoMes"), str(mes_fim))
                send_keys(driver, (By.NAME, "dataTerminoAno"), str(ano_fim))
                
                click_on_invisible_element(driver,(By.NAME, "consultarDL"))
                
                # leva pra próxima página 
                driver.switch_to.window(driver.window_handles[-1])
                
                # Diploma Legal
                click_on_invisible_element(driver,(By.XPATH, '//input[@name=\'selRegistro\' and @value=\'codg_2\']'))
                
                # Clica em OK
                click_on_invisible_element(driver,(By.CLASS_NAME, "botao"))      
                
                driver.switch_to.window(driver.window_handles[0])
                
                driver.switch_to.frame(driver.find_element(By.NAME, "principal"))
             
            # Verificação de erro:    
            except Exception as e:
                print(f"CPF {cpf} não encontrado ou inválido. Pulando para o próximo.")
                if 'status' not in df_excel.columns:
                    df_excel['status'] = ''
                df_excel.loc[i, 'status'] = 'CPF não encontrado'
                continue  # pula para o próximo CPF
            
            send_keys(driver,(By.NAME, "numDL"), "9802")
            
            # Histórico/Observação:
            send_keys(driver,(By.NAME, "historico"), "Férias que chocou com licença médica.")
            
            print(f"Registro lançado para CPF {cpf} - vínculo {vinculo}")
            
            if 'status' not in df_excel.columns:
                df_excel['status'] = ''  # cria a coluna se não existir
            df_excel.loc[i, 'status'] = 'OK'
            
    agora = datetime.now().strftime("%Y-%m-%d")
    arquivo_saida = arquivo_excel.replace('.xlsx', f'_atualizado_{agora}.xlsx')
    df_excel.to_excel(arquivo_saida, index=False)

    print(f"\n Planilha atualizada salva em: {arquivo_saida}")

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        lancar_gozo_suspensao_de_ferias()