# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import os
import logging
from datetime import datetime, date
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

import pandas as pd
from pathlib import Path
from pypdf import PdfReader
from app.utils.selenium_utils import iniciar_chrome, click, send_keys, click_on_invisible_element, find, select_option, alert_is_present
from app.scripts.grad_tce.bot_cadastro import acessar_sistema, buscar_municipio_disciplina, buscar_candidato
from selenium.common.exceptions import NoSuchElementException
from selenium import webdriver
from selenium.webdriver.common.by import By

from app.config.config import create_context

def pdf_esta_corrompido(caminho_pdf):
    try:
        reader = PdfReader(caminho_pdf)
        # força a leitura das páginas
        _ = len(reader.pages)
        return False  # PDF OK
    except Exception as e:
        print(f"Erro ao ler o PDF: {e}")
        return True  # PDF corrompido

def incluir_anexos(driver, arquivos):
    """
    Faz a inserção dos arquivos no site
    """
    try:

        # Clica em anexo
        click(driver, (By.XPATH, "//*[contains(@name, 'btnAnexo')]"))
        time.sleep(2)

        for arquivo in arquivos:
            # Busca a tabela de anexos
            tabela_documentos = find(driver, (By.XPATH, "//*[contains(@id, 'grdAnexos')]"))

            if not arquivo.split("\\")[-1].lower() in tabela_documentos.text.lower():
                send_keys(driver, (By.XPATH, "//*[contains(@id, 'FileUplArquivo'    )]"), arquivo, check_value=False)
                
                click(driver, (By.XPATH, "//*[contains(@id, 'btnImportar')]"))
                time.sleep(2)

        click(driver, (By.XPATH, "//*[contains(@id, 'Button1')]"))
        time.sleep(2)

    except Exception as e:

        # Retorna para a página de cadastro
        click(driver, (By.XPATH, "//*[contains(@id, 'Button1')]"))

        raise Exception("Não foi possivel inserir o/os anexos do candidato.")

def procurar_arquivo(texto_buscado: str, diretorio):
    """
    Procura o arquivo que contém o texto passado dentro de um diretório
    """

    achou = False

    # Percorre o diretorio buscando o arquivo 
    for arquivo_diretorio in diretorio.glob("*"):
        if texto_buscado in arquivo_diretorio.name:
            achou = True
            arquivo = str(arquivo_diretorio)
            break

    if not achou: # Salva a resposta 

        return None
    
    return arquivo

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():

        # Pega o resultado da automação e inicia um df
        arquivo_resultado = rf"Z:\SUPGDP\SISTEMA_SGDP\GRAD\ANEXOS\Segundo envio\automacao.xlsx"
        df_resultado = pd.read_excel(arquivo_resultado)
        
        # Filtra pelos registros que ainda precisam ser automatizados
        # df_resultado = df_resultado[df_resultado['cadastro'].isna() | df_resultado['cadastro'] == '' | ~df_resultado.str['cadastro'].str.contains('sucesso', case=False, na=False)]
        df_sucesso = df_resultado[df_resultado['anexo'].astype(str).str.contains('sucesso', case=False, na=False)]
        # df_erro = df_resultado[df_resultado['anexo'].str.contains('O termo de efetivo exercicio e posse não foi encontrado no diretório.', case=False, na=False)]

        # Define o caminho do arquivo que será percorrido e inicia um df
        arquivo = r"Z:\SUPGDP\SISTEMA_SGDP\GRAD\ANEXOS\Segundo envio\CONTROLE_CADASTRO_POSSE.xlsx"
        df_servidores = pd.read_excel(arquivo, "SEGUNDA REMESSA")

        # FLitra o DF pelos servidores que já estão pronto para ser cadastrados
        # df_servidores = df_servidores[(df_servidores['PRONTO'] == 'Sim') & (df_servidores['STATUS ANEXO'] == 'Candidato não encontrado no municipio e disciplina informado')]
        df_servidores = df_servidores[(df_servidores['PRONTO'] == 'Sim')]

        # Mantém todos o servidores que ainda não foram cadastrados
        df_a_anexar = df_servidores[~df_servidores['CPF'].isin(df_sucesso['cpf'])]
        # df_a_anexar = df_servidores[df_servidores['CPF'].isin(df_erro['cpf'])]

        if len(df_a_anexar) > 0:
            logging.info(f"Foram encontrados {len(df_a_anexar)} arquivos a serem anexados.")

            # Inicia o driver
            driver = iniciar_chrome(headless=False)
            
            # Acessa o sistema
            acessar_sistema(driver)

            # Acessa o registro de adimissões
            click(driver, (By.CSS_SELECTOR, '[title="Grad - Registro de Admissões"]'))
 
            # Clica em manter adimissão
            click_on_invisible_element(driver, (By.XPATH, '//a[text()="  Manter Admissão  "]'))

            # Acessa a opção do menu
            click(driver, (By.XPATH, "//input[@value='Pesquisar']"))

            # Acessa o edital que buscamos
            click(driver, (By.XPATH, "//tr[td[normalize-space()='7/2022']]/td[1]"))

            contador = 0
            logging.info(f"Iniciando o anexo dos dos documentos")

            for i, row in df_a_anexar.iterrows():
                arquivos = []
                contador += 1
                # Mensagem de feedback
                logging.info(f"Iniciando o anexo do servidor {contador}/{len(df_a_anexar)}")

                # Busca alguns valores9
                nome = row['NOME CANDIDATO']
                cpf = row['CPF']
                cpf_sem_ponto = str(row['CPF']).zfill(11)
                cpf_com_ponto = row['CPF FORMATADO']
                # cadastro = row['STATUS CADASTRO']
                
                logging.info(f"Iniciando o concursado {nome}")

                if not(df_resultado['cpf'] == cpf).any():
                    # Cria uma linha com para inserir os dados do servidor  
                    df_resultado.loc[len(df_resultado), ['cpf','anexo']] = [row['CPF'], "A inserir"]
            
                # Verifica se já foi feito o cadastro do dossie
                # if not cadastro == 'lancei manualmente e coloquei dossie':
                #     # Diretório onde os arquivos estão guardados
                #     diretorio = Path(rf"Z:\SUPGDP\SISTEMA_SGDP\GRAD\ANEXOS\LISTA4_TURMA1")

                #     arquivo = procurar_arquivo(cpf_sem_ponto, diretorio)

                #     if not arquivo: # Salva a resposta 
                #         arquivo = procurar_arquivo(cpf_com_ponto, diretorio)
                #         if not arquivo:
                #             df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = "O dossie não foi encontrado no diretório."
                #             df_resultado.to_excel(arquivo_resultado, index=False)
                #             continue

                #     # Verifica se o anexo está corrompido
                #     if pdf_esta_corrompido(arquivo):
                #         # Salva a resposta 
                #         df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = "O arquivo não está legivel."
                #         df_resultado.to_excel(arquivo_resultado, index=False)
                #         continue

                #     arquivos.append(arquivo)

                diretorio = Path(rf"Z:\SUPGDP\SISTEMA_SGDP\DOCUMENTOS_CONCURSO_2022\Lista 4\{row['TURMA']}")
                
                arquivo = procurar_arquivo(cpf_com_ponto, diretorio)

                if not arquivo:
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = "O termo de efetivo exercicio e posse não foi encontrado no diretório."
                    df_resultado.to_excel(arquivo_resultado, index=False)
                    continue
                
                arquivos.append(arquivo)

                try:
                    # Busca o cargo e municipio do candidato
                    cargo = str(row['Cargo Grad'])
                    # cargo = str(row['Cargo Grad']).replace('PROFESSOR DE ', "")

                    # Busca o municipio do candidato
                    municipio = str(row['Cidade Grad'])

                    # Seleciona a cidade e disciplina do candidato
                    buscar_municipio_disciplina(driver, municipio, cargo)

                    # Busca o candidato pelo nome
                    # buscar_candidato(driver, cpf_sem_ponto)
                    buscar_candidato(driver, nome)

                    # Inclui os anexos
                    incluir_anexos(driver, arquivos)

                    # Salva o cadastro
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnGravar')]"))
                    time.sleep(2)

                    # Verifica a presença de alerta
                    if not alert_is_present(driver):
                        raise Exception("Erro ao gravar dados do servidor")
                    
                    # Pega a resposta do cadastro
                    alert = driver.switch_to.alert
                    alert.dismiss()
                    
                    # Salva a resposta 
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = "Anexo salvos com sucesso!"

                    # Clica em "retornar"
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnRetornar')]"))

                    df_resultado.to_excel(arquivo_resultado, index=False)

                except NoSuchElementException as e:
                    # Aperta o botão de voltar quando necessário
                    if not "Não foi possivel encontrar localidade do servidor" in str(e):
                         # Clica em "retornar"
                        click(driver, (By.XPATH, "//*[contains(@name, 'btnRetornar')]"))

                    # Busca o servidor no arquivo e altera o log informando o erro
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = f"{str(e).split(";")[0].split(":")[1]}"

                    logging.info(str(e).split(";")[0].split(":")[1])

                    df_resultado.to_excel(arquivo_resultado, index=False)
                    continue

                except Exception as e:
                    # Busca o servidor no arquivo e altera o log informando o erro
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'anexo'] = f"{str(e)}"
                    
                    # Clica em "retornar"
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnRetornar')]"))

                    logging.info(str(e))

                    df_resultado.to_excel(arquivo_resultado, index=False)
                    continue