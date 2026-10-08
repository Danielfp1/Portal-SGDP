# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import pandas as pd
import os
from time import sleep
from pathlib import Path
# Imports de terceiros 
from flask import flash, redirect, request, url_for, render_template, session, jsonify
from selenium.webdriver.common.by import By

# Imports locais
 
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, iniciar_firefox ,click, send_keys, switch_to_frame, select_option, find, switch_to_window, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.utils.exceptions import ErroAoGerarDareLiquido, ErroGerarDaresEconomia, ErroLiquidarEmpenho
from app.utils.expresso_utils import realizar_login_with_credentials
from app.scripts.gerof.dare import criar_pasta_processo, gerar_dare_liquido, valor_dare_valido, preencher_contribuinte, gerar_dares_eco, unir_pdfs, volta_efetuar_guia, enviar_dare_sei
from app.scripts.gerof.liquidar_folha import liquidar_empenhos_folha
from app.scripts.gerof.liquidar import liquidar_empenhos 
<<<<<<< HEAD
<<<<<<< HEAD
<<<<<<< HEAD
# from app.scripts.gerof.enviar_documentos_sei import buscar_rascunhos_processos, baixar_rascunho, enviar_rascunho_sei
=======
from app.scripts.gerof.enviar_documentos_sei import buscar_rascunhos_processos, baixar_rascunho, enviar_rascunho_sei
>>>>>>> 737ad522 (feat (sistema_financas atualização liquidar))
=======
>>>>>>> eaab0b20 ((Sistema Financeiro) fix atualização dares e mudanças do sistema financeiro)
=======
from app.scripts.gerof.dare_geral import preencher_contribuinte_dare, gerar_dare, PASTA_BASE_DARE
<<<<<<< HEAD
>>>>>>> b9d1cea9 (feat (Sistema de Finanças) implementação Dare Geral)
=======
from app.scripts.gerof.gerar_rascunho_folha import gerar_rascunho_folha
>>>>>>> 049730e8 (feat (Sistema Financeiro) atualizações do sistema)
################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

PASTA_CONTROLE_LIQUIDAR_FOLHA= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar Folha")
PASTA_CONTROLE_LIQUIDAR= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar")
PASTA_CONTROLE_LIQUIDAR_FILAS= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar\Filas Liquidar")
#============================================
# SERVICE GERAR DARE (FOLHA)
#============================================

def buscar_registros(arquivo, query, status, competencia, tabela):
   try:
        registros=[]
        df_todos= pd.read_excel(arquivo, tabela)
        df_todos.columns= df_todos.columns.str.strip()

        if status != "Todos":
            df_todos= df_todos[df_todos["Status"]==status]
        
        if query:
            df_todos=  df_todos[(df_todos["SERVIDOR"].str.contains(query ,case=False, na=False)) | (df_todos["PROCESSO"].astype(str).str.contains(query ,case=False, na=False)) | (df_todos["CPF"].str.contains(query ,case=False, na=False))]
        
        if competencia:
            pass
            # df_todos= df_todos[df_todos["Status"]==status]
        
        for index, row in df_todos.iterrows():
            registro = row.to_dict()
            # +2 pra corrigir a linha certa 
            registro["id"] = index + 2

            registros.append(registro)


        return registros   

   except Exception as e:
        raise Exception(f"Erro ao ler a planilha: {str(e)}")

def gerar_dare_financeiro (data_vencimento_dares, data_vencimento_liquido, processos):
    
    driver_liq= None
    driver_eco= None
    
    try:
        # Driver Liquido recebe o navegador FIREFOX e faz login 
        driver_liq = iniciar_firefox(download_path=r"Z:\SPF\GOF\download_dares")
        driver_liq.maximize_window()
        realizar_login_with_credentials(driver_liq, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        # Driver Economia recebe navegador crhome para gerar 
        driver_eco= iniciar_chrome(download_path=r"Z:\SPF\GOF\download_dares")
        driver_eco.maximize_window()

        # Remove os processos com STATUS == Enviado

        processos_pendentes=[
            servidor for servidor in processos
            if str(servidor.get("Status", "")).strip().upper() != "ENVIADO"
        ]


        for servidor in processos_pendentes:

            try:
                pasta_destino= criar_pasta_processo(servidor["PROCESSO"], servidor["MÊS"])

                if valor_dare_valido(servidor.get("TOTAL_LIQUIDO")):
                    if not(pasta_destino / "DARE_LIQUIDO.pdf").exists():
                        gerar_dare_liquido(driver_liq, data_vencimento_liquido, servidor, pasta_destino) 

                # Preencher tela contribuinte para os demais dares no site da Economia
                
                preencher_contribuinte(driver_eco, servidor)
                
                if valor_dare_valido(servidor.get("TOTAL_PREV")):
                    if not(pasta_destino / "VALOR_TOTAL_PREV.pdf").exists():
                        gerar_dares_eco(driver_eco,data_vencimento_dares, "TOTAL_PREV", servidor["TOTAL_PREV"], servidor, pasta_destino)

                if valor_dare_valido(servidor.get("TOTAL_13º")):
                    if not(pasta_destino / "VALOR_TOTAL_13º.pdf").exists():
                        gerar_dares_eco(driver_eco,data_vencimento_dares, "TOTAL_13º", servidor["TOTAL_13º"], servidor, pasta_destino)

                if valor_dare_valido(servidor.get("Total_Outros")):
                    if not(pasta_destino / "VALOR_Total_Outros.pdf").exists():
                        gerar_dares_eco(driver_eco ,data_vencimento_dares, "Total_Outros", servidor["Total_Outros"], servidor, pasta_destino)        

                # Unir PDF's para os demais gerados dessa linha
                pdf_final= unir_pdfs(pasta_destino, servidor["MÊS"])
                competencia= pd.to_datetime(servidor["MÊS"]).strftime("%m-%Y")
                resultado= enviar_dare_sei(servidor["PROCESSO"], pdf_final, competencia)

                print("RETORNO SEI:", resultado)

                if resultado["status"] == "success":
                    print(
                        f"Processo {servidor['PROCESSO']} "f"-> Enviado")

                else:

                    servidor["Status"] = "Erro"
                    print("ERRO SEI: {resultado['message']}")

                    continue

                print(f"Processo {servidor['PROCESSO']} -> Enviado")

            except ErroAoGerarDareLiquido as erro:
                servidor["Status"] = "Erro"
                print(f"Erro no DARE líquido do processo {servidor['PROCESSO']}: {erro}")

                volta_efetuar_guia(driver_liq)            

                continue

            except ErroGerarDaresEconomia as erro:
                servidor["Status"] = "Erro"
                print(f"Erro no DARE economia do processo {servidor['PROCESSO']}: {erro}")

                continue
                
            except Exception as erro:
                servidor["Status"] = "Erro"
                print(f"Erro no processo {servidor['PROCESSO']}: {erro}")    

        return {
            "message": f"Automação finalizada para {len(processos_pendentes)} processo(s).",
            "status": "success",
            "processos": processos_pendentes
        }

    except Exception as erro:
        return {
            "message": f"Erro ao gerar DAREs: {erro}",
            "status": "error",
            "processos": processos
        }

    finally:
        if driver_liq:
            driver_liq.quit()

        if driver_eco:
            driver_eco.quit()        

#===========================================
# SERVICE LIQUIDAR (FOLHA)
#===========================================

def liquidar_folha_service (empenhos):
    
    erros_liquidacao= []
    driver_liquidar_folha= None

    try:
        
        driver_liquidar_folha= iniciar_chrome()
        driver_liquidar_folha.maximize_window()
        realizar_login_with_credentials(driver_liquidar_folha, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        driver_liquidar_folha.switch_to.default_content()
        click(driver_liquidar_folha, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        sleep(20)

        click(driver_liquidar_folha, (By.XPATH, '//*[text()="Liq.Despesa"]'), delay=2)
        click(driver_liquidar_folha, (By.XPATH, '//*[text()="Liquidar Despesa"]'))

        driver_liquidar_folha.switch_to.default_content()
        switch_to_frame(driver_liquidar_folha, (By.NAME, "principal"))

        empenhos_pendentes=[
            empenho for empenho in empenhos
            if str(empenho.get("Situação", "")).strip().lower() != "ok"
        ]

        for empenho in empenhos_pendentes:
            try:

                liquidar_empenhos_folha(driver_liquidar_folha, empenho)

            except ErroLiquidarEmpenho as erro:
                erros_liquidacao.append({
                    "Sequencial": empenho["Sequencial"],
                    "Empenho": empenho["Empenho"],
                    "Soma ARRED": empenho["Soma de SomaARRED"],
                    "Tipo Documento": empenho["TipoDoc"],
                    "Erro": str(erro)
                })
                continue
        
        # Se existir erros, ele adicina transforma o DF de erros em um Excel 
        if erros_liquidacao:

            PASTA_CONTROLE_LIQUIDAR_FOLHA.mkdir(parents=True, exist_ok=True)

            df= pd.DataFrame(erros_liquidacao)
            nome= f"Empenhos com erros {datetime.now():%Y-%m-%d %H-%M-%S}.xlsx"
            df.to_excel(PASTA_CONTROLE_LIQUIDAR_FOLHA / nome, index=False)

    finally:
        if driver_liquidar_folha:
            driver_liquidar_folha.quit()

#===========================================    
# SERVICE LIQUIDAR (GERAL)
#===========================================
def liquidar_empenhos_service(empenhos):

    filas_liquidar=[]
    erros_liquidar= []
    driver_liquidar= None

    try:
        driver_liquidar= iniciar_chrome()
        driver_liquidar.maximize_window()
        
        realizar_login_with_credentials(driver_liquidar, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        driver_liquidar.switch_to.default_content()
        click(driver_liquidar, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        sleep(20)

        click(driver_liquidar, (By.XPATH, '//*[text()="Liq.Despesa"]'), delay=2)
        click(driver_liquidar, (By.XPATH, '//*[text()="Liquidar Despesa"]'))

        driver_liquidar.switch_to.default_content()
        switch_to_frame(driver_liquidar, (By.NAME, "principal"))

        empenhos_liquidar=[
            empenho for empenho in empenhos
            if str(empenho.get("Situação", "")).strip().lower() != "ok"
        ]

        print("\n===== SERVICE =====")
        print(f"Quantidade recebida: {len(empenhos)}")
        print(f"Quantidade para liquidar: {len(empenhos_liquidar)}")

        for indice, empenho in enumerate(empenhos_liquidar, start=1):
            print(
                f"\n>>> INICIANDO {indice}/{len(empenhos_liquidar)}"
                f"| Empenho: {empenho.get('Empenho')}"
            )

            try:

                fila= liquidar_empenhos(driver_liquidar, empenho)
                
                filas_liquidar.append({
                    "Exercicio": empenho["Exercício"],
                    "Sequencial": empenho["Sequencial"],
                    "Empenho": empenho["Empenho"],
                    "Valor": empenho["Valor"],
                    "Documento": empenho["DocLiquidação"],
                    "Fila": fila
                })


                print(
                    f">>> FINALIZADO {indice}/{len(empenhos_liquidar)} "
                    f"| Empenho: {empenho.get('Empenho')}"
                )

            except ErroLiquidarEmpenho as erro:
                print(f">>> ERRO: {erro}")

                erros_liquidar.append({
                    "Exercicio": empenho["Exercício"],
                    "Sequencial": empenho["Sequencial"],
                    "Empenho": empenho["Empenho"],
                    "Valor": empenho["Valor"],
                    "Tipo Documento": empenho["TipoDOC"],
                    "Erro": str(erro)
                })
                continue

            except Exception as erro:
                print(
                    f"\nERRO INESPERADO NO EMPENHO "
                    f"{empenho.get('Empenho')}"
                    f"{type(erro).__name__}: {erro}" 
                )

                erros_liquidar.append({
                    "Exercicio": empenho["Exercício"],
                    "Sequencial": empenho["Sequencial"],
                    "Empenho": empenho["Empenho"],
                    "Valor": empenho["Valor"],
                    "Tipo Documento": empenho["TipoDOC"],
                    "Erro": f"{type(erro).__name__}: {erro}"
                })
                
                continue

        if erros_liquidar:
            PASTA_CONTROLE_LIQUIDAR.mkdir(parents=True, exist_ok=True)
            df= pd.DataFrame(erros_liquidar)
            nome= f"Empenhos com erros {datetime.now():%Y-%m-%d %H-%M-%S}.xlsx"

            df.to_excel(
                PASTA_CONTROLE_LIQUIDAR / nome,
                index=False
            )

        # Cria a planilha para as filas 
        if filas_liquidar:
            PASTA_CONTROLE_LIQUIDAR_FILAS.mkdir(parents=True, exist_ok=True)
            df_filas= pd.DataFrame(filas_liquidar)
            analista = str(empenhos_liquidar[0].get("Analista", "")).strip()
            nome_filas=(f"Filas Liquidacoes {analista} {datetime.now():%Y-%m-%d %H-%M-%S}.xlsx")
            df_filas.to_excel(PASTA_CONTROLE_LIQUIDAR_FILAS / nome_filas, index=False)

    finally:   
        if driver_liquidar:
            driver_liquidar.quit()

#============================================
# SERVICE GERAR DARE (GERAL)
#============================================
def gerar_dare_service(data_vencimento, processos):

    driver_dare= None

    try:
        driver_dare= iniciar_chrome(download_path=r"Z:\SPF\GOF\Automações Gerof\Controle Dares\Download Dares")
        driver_dare.maximize_window()
        driver_dare.get("https://arr.economia.go.gov.br/arr-www/view/entradaContribuinte.jsf")

        click(driver_dare, (By.ID, "frmEntradaContribuinte:entradaContribuinte2:10:botaoEmissaoDARE"))
        switch_to_window(driver_dare, -1)
        click(driver_dare, (By.XPATH, '//*[text()="Não Inscrito no Cadastro de Contribuintes do Estado de Goiás"]'))
        click(driver_dare, (By.ID, "frmEmissao:apContribuinte:radioCPFCNPJ:0"))

        processos_pendentes= [
            processo
            for processo in processos
            if str(processo.get("Status", "")).strip().upper() != "ENVIADO"
        ]

        cont= 0
        for processo in processos_pendentes:
            try:
                pasta_destino= PASTA_BASE_DARE
                if cont == 0:
                    preencher_contribuinte_dare(driver_dare, processo)
                    cont= 1

                caminho_dare= (pasta_destino / f"Dare_INSS_{processo["PROCESSO"]}.pdf")
                if not caminho_dare.exists():
                    gerar_dare(driver_dare, data_vencimento, processo["Valor"], processo, pasta_destino)

                processo["Status"]= "Enviado"

            except ErroGerarDaresEconomia as erro:
                processo["Status"]= "Erro"
                continue
        return{
            "message": "Geraação dos DAREs concluída.",
            "status": "success",
            "processos": processos
        }
    except Exception as erro:
        return{
            "message": f"Erro ao gerar DAREs: {erro}",
            "status": "error",
            "processos": processos
        }

    finally:
        if driver_dare:
            driver_dare.quit()


#=================================================
# SERVICE GERAR ORDEM DE PAGAMENTO FOLHA
#=================================================
def gerar_rascunho_folha_service(rascunhos):

    driver_rascunho= None

    try:
        driver_rascunho= iniciar_chrome()
        driver_rascunho.maximize_window()
        realizar_login_with_credentials(driver_rascunho, "matheuslemes", "matheus25")

        driver_rascunho.switch_to.default_content()
        click(driver_rascunho, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        sleep(20)

        click(driver_rascunho, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)
        click(driver_rascunho, (By.XPATH, '//*[text()="Efetuar Ordem de Pagamento"]'))

        rascunhos_pendentes=[
            rascunho for rascunho in rascunhos
            if str(rascunho.get("Situação", "")).strip().lower() != "ok"
        ]

        for rascunho in rascunhos_pendentes:
            try:
                gerar_rascunho_folha(driver_rascunho, rascunho)

            except Exception as erro:
                print(f"Erro ao gerar Rascunho: {erro}")

    finally:
        if driver_rascunho:
            driver_rascunho.quit()