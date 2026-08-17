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
from pypdf import PdfReader, PdfWriter
from app.utils.selenium_utils import iniciar_chrome, click, send_keys, click_on_invisible_element, find, select_option, alert_is_present
from app.utils.sei_utils import realizar_login_with_credentials, buscar_processo, trocar_unidade, verificar_por_aviso, salvar_documento_pdf, abrir_arvore
from selenium.common.exceptions import NoSuchElementException
from selenium import webdriver
from selenium.webdriver.common.by import By


from app.config.config import create_context

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():
        processos_pular=[202600005002539, 202500005043117, 202600005001062, 202600005001058]

        logging.info(f"Iniciando a leitura do arquivo excel.")
      
        # Define o caminho do arquivo que será percorrido e inicia um df
        # arquivo = r"Z:\SUPGDP\SISTEMA_SGDP\GRAD\CADASTRO\LISTA4_TURMA1\CONTROLE_CADASTRO_POSSE.xlsx"
        arquivo = r"Z:\SUPGDP\SISTEMA_SGDP\GRAD\CADASTRO\SEGUNDA_REMESSA\CONTROLE_CADASTRO_POSSE.xlsx"
        df_servidores = pd.read_excel(arquivo, "SEGUNDA REMESSA")

        # FLitra o DF pelos servidores que já estão pronto para ser cadastrados
        df_servidores = df_servidores[ df_servidores['cadastro'].str.contains('sucesso')]
        # df_servidores = df_servidores[(df_servidores['PRONTO'] == 'Sim' ) & (~df_servidores['PROCESSO'].str.contains("-", na=False)) & (df_servidores['STATUS CADASTRO'].str.contains("lancei manualmente e coloquei dossie", na=False))]

        logging.info(f"Iniciando o navegador.")

        # Inicia o driver
        driver = iniciar_chrome(headless=False)

        driver.maximize_window()

        realizar_login_with_credentials(driver, "06343161171", "1072697ass")

        verificar_por_aviso(driver)

        trocar_unidade(driver, "SEDUC/GEMOS-10994")

        for index, row in df_servidores.iterrows():
            # Verifica se já possui anexo baixado
            nome_cpf = rf"{row['NOME CANDIDATO']}_{row['CPF FORMATADO']}.pdf"
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\DOCUMENTOS_CONCURSO_2022\Lista 4\{row['TURMA']}"
            pasta = Path(caminho)

            arquivo = Path(f"{caminho}\{nome_cpf}")
            if arquivo.exists():
                continue
            
            if not pasta.exists():
                pasta.mkdir()
            
            if(row['PROCESSO'] in processos_pular):
                continue

            buscar_processo(driver, str(row['PROCESSO']))

            logging.info("Salvando os pdfs")
            salvar_documento_pdf(driver, "Termo de Posse", rf"C:\Users\06343161171\Downloads\documentos_grad\posse_{nome_cpf}")
            salvar_documento_pdf(driver, "Termo de Efetivo Exercício Professor", rf"C:\Users\06343161171\Downloads\documentos_grad\efetivo_{nome_cpf}")

            logging.info("Mesclando os pdfs em um único arquivo")
            writer = PdfWriter()
            arquivos = [rf"C:\Users\06343161171\Downloads\documentos_grad\posse_{nome_cpf}", rf"C:\Users\06343161171\Downloads\documentos_grad\efetivo_{nome_cpf}"]
            for pdf in arquivos:
                reader = PdfReader(pdf)
                for page in reader.pages:
                    writer.add_page(page)

            with open(rf"{caminho}/{nome_cpf}", "wb") as f:
                writer.write(f)

            logging.info("Pdf salvo com sucesso!")