# ======================================================================================================================
# Imports
# ======================================================================================================================

# Imports padrão (Python)
import os
import sys
import sqlite3  # banco de dados SQLite


# Ajuste do sys.path para permitir imports locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports de terceiros
import pandas as pd
import time
from openpyxl import load_workbook
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.utils.selenium_utils import (iniciar_chrome, click, send_keys, click_on_invisible_element, find, select_option, alert_is_present)
from app.config.config import create_context
from app.scripts.grad_tce.bot_cadastro import acessar_sistema, buscar_municipio_disciplina

app = create_context()
with app.app_context():

    # le o excel
    arquivo = r"Z:\SUPGDP\SISTEMA_SGDP\GRAD\EFETIVO_EXERCICIO\LISTA4_TURMA1\RelacaoServidores_atualizado.xlsx"
    df_servidores = pd.read_excel(arquivo)
    
    resultado_automacao = r"Z:\SUPGDP\SISTEMA_SGDP\GRAD\EFETIVO_EXERCICIO\LISTA4_TURMA1\ResultadoAutomacao.xlsx"

    df_servidores = df_servidores[['Nome_Canidato', 'CPF', 'VINCULOS', 'CARGO GRAD', 'CIDADE GRAD', 'DATA_EFETIVO_EXERCICIO']]
    
    # Para guardar o resultado que será preenchido no resultado_automacao
    resultado = []

    for col in ['Nome_Canidato', 'CARGO GRAD', 'CIDADE GRAD', 'DATA_EFETIVO_EXERCICIO']:
        df_servidores[col] = df_servidores[col].astype(str).str.strip()

    # Corrige o vínculo (remove .0 do Excel)
    df_servidores['VINCULOS'] = (df_servidores['VINCULOS'].fillna(0).astype(int).astype(str).str.strip())

    # filtra os servidores que entraram em efetivo exercicio antes de fev
    df_servidores = df_servidores[df_servidores["DATA_EFETIVO_EXERCICIO"] < "2026-02-01"]
    
    # Inicia o driver
    driver = iniciar_chrome(headless=False)
    
    # Acessa o sistema
    acessar_sistema(driver)

    # Acessa o registro de adimissões
    click(driver, (By.CSS_SELECTOR, '[title="Grad - Registro de Admissões"]'))

    # Clica em manter adimissão
    click_on_invisible_element(driver, (By.XPATH, '//a[text()="  Manter Dados do Exercício  "]'))

    # Acessa a opção do menu
    click(driver, (By.XPATH, "//input[@value='Pesquisar']"))

    # Acessa o edital que buscamos
    click(driver, (By.XPATH, "//tr[td[normalize-space()='7/2022']]/td[1]"))
    
    # Separa todas as cidades e disciplinas que possuem servidores a atualizarem o cadastro
    df_municipio_disciplina =df_servidores.drop_duplicates(subset=["CARGO GRAD", "CIDADE GRAD"])
    
    # Percorre os municipios e diciplinas
    for i, linha in df_municipio_disciplina.iterrows():
        cidade = linha["CIDADE GRAD"]
        especialidade = linha["CARGO GRAD"]
        
        # Seleciona a diciplina e região
        buscar_municipio_disciplina(driver, linha["CIDADE GRAD"], linha["CARGO GRAD"])
        time.sleep(1)
        
        # Busca os servidores daquela diciplina e região
        df_filter_cidade_especialidade = df_servidores[(df_servidores["CIDADE GRAD"] == cidade) &(df_servidores["CARGO GRAD"] == especialidade)]
        
        # Percorre os servidores
        for index, row in df_filter_cidade_especialidade.iterrows():
            cpf_servidor = row["CPF"]
            nome_candidato = row["Nome_Canidato"]
            vinculo_candidato = row["VINCULOS"]
            data_exercicio_excel = row["DATA_EFETIVO_EXERCICIO"]
            cidade_candidato = row["CIDADE GRAD"]

            data_efetivo = pd.to_datetime(data_exercicio_excel, dayfirst=True, errors="coerce")
            
            # Dicionario - pegando as colunas da nova planilha que será preenchida e ja vendo as pendencias
            registro = {
                        "NOME SERVIDOR": nome_candidato,
                        "CPF": cpf_servidor if pd.notna(cpf_servidor) and cpf_servidor !="" else "cpf não encontrado",
                        "ESPECIALIDADE": especialidade if pd.notna(especialidade) and especialidade !="" else "especialidade não encontrada",
                        "VINCULO": vinculo_candidato if pd.notna(vinculo_candidato) and vinculo_candidato !="" else "vinculo não encontrado",
                        "CIDADE": cidade_candidato,
                        "STATUS": ""
                        }
        
            # Encontra o elemento da coluna cpf   
            elemento = find(driver, (), text=cpf_servidor.replace(".", "").replace("-", ""), exception=False, retries=4)
            
            if not elemento:
                registro["STATUS"] = "Servidor não encontrado no sistema"
                resultado.append(registro)
                continue

            # Da linha pai onde o elemento está
            elemento_linha = elemento.find_element(By.XPATH, ("./.."))
            
            # Verifica se já está com o vinculo inserido
            if vinculo_candidato in elemento_linha.text and data_efetivo.strftime("%d/%m/%Y") in elemento_linha.text:
                registro["STATUS"] = "Todos os registros alterados com sucesso"
                resultado.append(registro)
                continue 
        
            # Encontra o elemento e clica
            link = elemento_linha.find_element(By.TAG_NAME, "a")
            link.click()
            time.sleep(1)
        
            # Coloca a data de Exercício(usa função do utils)
            data_efetivo = data_efetivo.strftime("%d%m%Y")
            send_keys(driver,(By.XPATH, "//*[contains(@name, '$txtDataExercicio')]"), data_efetivo, check_value=False)
            time.sleep(1)
            
            # Insere o vinculo
            send_keys(driver,(By.XPATH, "//*[contains(@name, '$txtMatricula')]"), vinculo_candidato)
            
            # Grava os dados
            click(driver, (By.XPATH, "//*[contains(@name, '$btnGravarDados')]" ))
            time.sleep(2)
            
            # Pega a resposta do cadastro
            alert = driver.switch_to.alert
            resp = alert.text
            alert.dismiss()
            
            # Altera o status para a resposta do cadastro e acrescenta na lista 
            registro["STATUS"] = resp
            resultado.append(registro)

        # Retorna para a página de região e diciplina
        click(driver, (By.XPATH, "//*[@id='ctl00_ContentPlaceHolder1_btnRetornar']"))
        time.sleep(1)
        
    # fecha o navegador     
    driver.quit()  

    # Transforma a lista de resultados em DataFrame
    df_resultado = pd.DataFrame(resultado)

    # Define a ordem das colunas (opcional)
    colunas = ["NOME SERVIDOR", "CPF", "ESPECIALIDADE", "VINCULO", "CIDADE", "STATUS"]
    df_resultado = df_resultado[colunas]

    # Salva o resultado final no Excel
    df_resultado.to_excel(resultado_automacao, index=False)
    print(f"Planilha final salva em: {resultado_automacao}")
    
    
    
    