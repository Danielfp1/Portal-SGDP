# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import pandas as pd
import os

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify

# Imports locais
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, iniciar_firefox ,click, send_keys, switch_to_frame, select_option, find
from app.utils.exceptions import ErroAoGerarDareLiquido, ErroGerarDaresEconomia
from app.utils.expresso_utils import realizar_login_with_credentials
from app.scripts.gerof.dare import criar_pasta_processo, gerar_dare_liquido, valor_dare_valido, preencher_contribuinte, gerar_dares_eco, unir_pdfs, volta_efetuar_guia

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_registros(arquivo, query, status, competencia):
   try:
        registros=[]
        df_todos= pd.read_excel(arquivo,"BASE")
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
                unir_pdfs(pasta_destino, servidor["MÊS"])
                
                # Atualizar o status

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
                
        