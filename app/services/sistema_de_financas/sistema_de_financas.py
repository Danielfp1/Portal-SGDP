# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import pandas as pd
import os
import re
from time import sleep
from pathlib import Path
# Imports de terceiros 
from flask import flash, redirect, request, url_for, render_template, session, jsonify
from decimal import Decimal, ROUND_HALF_UP
from selenium.webdriver.common.by import By
from collections import Counter

# Imports locais
 
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, iniciar_firefox ,click, send_keys, switch_to_frame, select_option, find, switch_to_window, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from app.utils.exceptions import ErroAoGerarDareLiquido, ErroGerarDaresEconomia, ErroLiquidarEmpenho
from app.utils.expresso_utils import realizar_login_with_credentials
from app.scripts.gerof.dare import criar_pasta_processo, gerar_dare_liquido, valor_dare_valido, preencher_contribuinte, gerar_dares_eco, unir_pdfs, volta_efetuar_guia
from app.scripts.gerof.liquidar_folha import liquidar_empenhos_folha
from app.scripts.gerof.liquidar import liquidar_empenhos 
from app.scripts.gerof.dare_geral import preencher_contribuinte_dare, gerar_dare, PASTA_BASE_DARE
from app.scripts.gerof.gerar_rascunho_folha import gerar_rascunho_folha, esperar_tela_siafic
from app.scripts.gerof.verificar_cmdf import verificar_cmdf
from app.scripts.gerof.migrar_saldo import consultar_saldos_sequencial, acessar_consulta_empenhos, preparar_transferencia, acessar_migracao_saldo, confirmar_transferencia
from app.utils.sei_API_utils import requisicao_incluir_anexo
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
                response= requisicao_incluir_anexo("05733", "R", servidor["PROCESSO"], "1100", f"DARE - {competencia}.pdf", f"DARE - {competencia}", pdf_final)
                response= response.json()
                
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
        esperar_tela_siafic(driver_liquidar)

        click(driver_liquidar, (By.XPATH, '//*[text()="Liq.Despesa"]'), delay=2)
        click(driver_liquidar, (By.XPATH, '//*[text()="Liquidar Despesa"]'))

        driver_liquidar.switch_to.default_content()
        switch_to_frame(driver_liquidar, (By.NAME, "principal"))

        empenhos_liquidar=[
            empenho for empenho in empenhos
            if str(empenho.get("Situação", "")).strip().lower() != "ok"
        ]

        for indice, empenho in enumerate(empenhos_liquidar, start=1):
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
        driver_rascunho= iniciar_firefox()
        driver_rascunho.maximize_window()
        realizar_login_with_credentials(driver_rascunho, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        rascunhos_pendentes=[
            rascunho for rascunho in rascunhos
            if str(rascunho.get("Situação", "")).strip().lower() != "ok"
        ]

        driver_rascunho.switch_to.default_content()
        click(driver_rascunho, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        esperar_tela_siafic(driver_rascunho)

        click(driver_rascunho, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)
        click(driver_rascunho, (By.XPATH, '//*[text()="Efetuar Ordem de Pagamento"]'))
        
        for rascunho in rascunhos_pendentes:

            try:
                resultado= gerar_rascunho_folha(driver_rascunho, rascunho)

                if resultado == "pular":
                    continue

                if resultado == "erro_navegacao":
                    break

            except Exception as erro:
                raise(f"Erro ao gerar Rascunho: {erro}")

    finally:
        if driver_rascunho:
            driver_rascunho.quit()


#=================================================
# SERVICE VERIFICAR CMDFs
#=================================================
def verificar_cmdf_service(data_consulta= None):

    driver_cmdf= None
    resultados_cmdf= []
    if data_consulta is None:
        data_consulta= datetime.now().strftime("%d/%m/%Y")
    
    try:
        driver_cmdf= iniciar_chrome()
        driver_cmdf.maximize_window()

        realizar_login_with_credentials(driver_cmdf, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))

        driver_cmdf.switch_to.default_content()
        click(driver_cmdf, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        esperar_tela_siafic(driver_cmdf)

        click(driver_cmdf, (By.XPATH, '//*[text()="CMDF"]'), delay=2)
        click(driver_cmdf, (By.XPATH, '//*[text()="Consultas"]'), delay=2)
        click(driver_cmdf, (By.XPATH, '//*[text()="Consultar Solicitações de Pagamento"]'), delay=2)
        click(driver_cmdf, (By.XPATH, '//*[text()="Por Órgão/Mês"]'), delay=2)

        driver_cmdf.switch_to.default_content()
        switch_to_frame(driver_cmdf, (By.NAME, "principal"))
        sleep(0.2)

        send_keys(driver_cmdf, (By.NAME, "txtOrgao"), "2401")
        select_option(driver_cmdf, (By.NAME, "selSituacao"), option_value= 6)
        click(driver_cmdf, (By.XPATH, "//input[@value='Consultar']"))
        
        linhas= driver_cmdf.find_elements(By.XPATH, "//table//tr[td]")
        
        cmdfs_hoje= []

        #  guarda somente as cmdfs a serem utilizadas
        for linha in linhas:
            colunas= linha.find_elements(By.TAG_NAME, "td")
            dados=[
                coluna.text.strip()
                for coluna in colunas
            ]

            # filtra pela data de hoje
            if data_consulta in dados:
                solicitacao= colunas[0].text.strip()
                cmdfs_hoje.append(solicitacao)
                print(dados)

        print(f"\n===== CMDFs DE {data_consulta} =====")
        for cmdf in cmdfs_hoje:
            print(cmdf)


        # busca as CMDFs
        for cmdf in cmdfs_hoje:
            
            try:
                resultado= verificar_cmdf(driver_cmdf, cmdf, data_consulta, "2401")
                resultados_cmdf.append(resultado)

            except Exception as e:
                print(f"Erro ao verificar CMDF {cmdf}: {e}")
                partes_cmdf = cmdf.split(".")    
                
                resultados_cmdf.append({
                    
                    # dados HTML
                    "CMDF": cmdf,
                    "Código Fonte": "",
                    "Fonte Identificada": "",
                    "Status": "ERRO",
                    "Problemas": str(e),

                    # dados EXCEL 
                    "Data": data_consulta,
                    "Exercício": partes_cmdf[0],
                    "Nº da CMDF": partes_cmdf[-1],
                    "Unidade": "2401",
                    "Tipo": "",
                    "Fila": "",
                    "Valor": None,
                    "Despesa": "",
                    "Propag": ""
                })


        return resultados_cmdf

    finally:
        if driver_cmdf:
            driver_cmdf.quit()

#=================================================
# SERVICE MIGRAR EMPENHOS
#=================================================
def importar_empenhos_service(arquivo):
    # lê a planilha
    df= pd.read_excel(arquivo, "MigraçãoElemento", skiprows= 2, dtype=str)
    df.columns= df.columns.str.strip()

    # mantém as colunas necessarias e remove as linhas vazias
    df= df[["SequencialSUP", "CódNat", "Soma de SomaARRED"]].copy()
    df= df.dropna(how="all")

    # valida os codigos
    if not(df["SequencialSUP"].str.fullmatch(r"\d+", na=False) & df["CódNat"].str.fullmatch(r"\d+", na=False)).all():
        raise ValueError("Sequencial ou natureza inválidos.")

    # padroniza o sequencial com 3 digitos
    df["SequencialSUP"]= df["SequencialSUP"].str.zfill(3)

    # converte os valores para centavos
    df["ValorCentavos"]= df["Soma de SomaARRED"].apply(lambda valor: int((Decimal(valor) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))

    # agrupa os registros com mesmo sequencial e natureza
    df= df.groupby(["SequencialSUP", "CódNat"], as_index=False)["ValorCentavos"].sum()
    sequenciais= []

    # percorre cada sequencial
    for sequencial, grupo in df.groupby("SequencialSUP"):
        
        naturezas= []
        # percorre as naturezas daquele sequencial
        for _, row in grupo.iterrows():
            naturezas.append({
                "natureza": row["CódNat"],
                "valor_necessario_centavos": int(row["ValorCentavos"])
            })
    
        sequenciais.append({
            "sequencial": sequencial,
            "quantidade_naturezas": len(naturezas),
            "valor_total_centavos": int(grupo["ValorCentavos"].sum()),
            "naturezas": naturezas,
            "status": "Pendente"
        })


    

    return sequenciais


def consultar_empenhos_service(sequenciais):
    driver_empenhos= None
    resultados= []

    try:
        driver_empenhos= iniciar_firefox()
        driver_empenhos.maximize_window()

        realizar_login_with_credentials(driver_empenhos, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))
        driver_empenhos.switch_to.default_content()
        click(driver_empenhos, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
        esperar_tela_siafic(driver_empenhos)

        driver_empenhos.switch_to.default_content()
        click(driver_empenhos, (By.XPATH, '//*[text()="Ex.Orçamento"]'), delay=2)
        click(driver_empenhos, (By.XPATH, '//*[text()="Consulta Elemento SubElemento"]'))

        driver_empenhos.switch_to.default_content()
        switch_to_frame(driver_empenhos, (By.NAME, "principal"))

        # percorre os sequenciais selecionados
        for indice, item in enumerate(sequenciais):
            sequencial= item["sequencial"]
            try:

                if indice > 0:
                    acessar_consulta_empenhos(driver_empenhos)
                    
                df_siofi= consultar_saldos_sequencial(driver_empenhos, sequencial)
                df_comparado= comparar_saldos_sequenciais(item, df_siofi)

                # calcula as migrações necessarias
                calculo= calcular_migracoes_sequencial(df_comparado, sequencial)

                # organiza os dados compradaos para retornar ao HTML
                naturezas_comparadas= []

                for _, row in df_comparado.iterrows():
                    naturezas_comparadas.append({
                        "natureza": row["Codigo Nat. Despesa"],

                        "valor_necessario_centavos": int(row["NecessarioCentavos"]),

                        "saldo_disponivel_centavos": (
                            int(row["SaldoCentavos"])
                            if pd.notna(row["SaldoCentavos"])
                            else None
                        ),

                        "diferenca_centavos": (
                            int(row["Diferenca"])
                            if pd.notna(row["Diferenca"])
                            else None
                        ),

                        "situacao": row["Situacao"]
                    })


                resultados.append({
                    "sequencial": sequencial,
                    "status": "Consultado",
                    "situacao": calculo["situacao"],
                    "naturezas": naturezas_comparadas,
                    "migracoes": calculo["migracoes"]
                })

            except Exception as erro:
                resultados.append({
                    "sequencial": sequencial,
                    "status": "Erro",
                    "erro": str(erro)
                })

    finally:
        if driver_empenhos is not None:
            driver_empenhos.quit()

    return resultados

def converter_saldo_centavos(valor):
    # converte o formato monetário do SIOFI
    valor= str(valor).strip()
    valor= valor.replace(".", "").replace(",",".")

    # converte para centavos
    return int((Decimal(valor) * 100).quantize(Decimal("1"),rounding=ROUND_HALF_UP))


def comparar_saldos_sequenciais(item, df_siofi):
    
    # identifica o sequencial
    sequencial= str(item["sequencial"])

    df_siofi= df_siofi.copy()
    
    if df_siofi.empty:
        raise ValueError("Nenhuma natureza retornada peço SIOFI.")

    # cria o DataFrame com as naturezas importadas da planilha
    df_fechamento= pd.DataFrame(item["naturezas"])

    # padroniza os códigos da natureza
    df_siofi["Codigo Nat. Despesa"]= (df_siofi["Codigo Nat. Despesa"].astype(str).str.strip())
    df_fechamento["natureza"]= (df_fechamento["natureza"].astype(str).str.strip())

    # converte os saldos disponíveis para centavos
    df_siofi["SaldoCentavos"]= (df_siofi["Saldo a Empenhar"].apply(converter_saldo_centavos).astype("Int64"))

    # renomeia as colunas da planilha
    df_fechamento = df_fechamento.rename(columns={"natureza": "Codigo Nat. Despesa", "valor_necessario_centavos": "NecessarioCentavos"})
    df_fechamento["NecessarioCentavos"]=(df_fechamento["NecessarioCentavos"].astype("Int64"))

    # preserva a ordem original das naturezas do SIOFI
    df_siofi["OrdemSiofi"] = range(len(df_siofi))

    df= pd.merge(df_siofi, df_fechamento, how="outer", on="Codigo Nat. Despesa", indicator=True, validate="one_to_one")
    df= df.sort_values("OrdemSiofi", na_position="last")
    df= df.drop(columns=["OrdemSiofi"]).reset_index(drop=True)

    # naturezas que existem somente no SIOFI
    # não possuem valor necessário nesta planilha
    df.loc[df["_merge"] == "left_only", "NecessarioCentavos"] = 0

    # Calcula a diferença
    df["Diferenca"] = df["SaldoCentavos"] - df["NecessarioCentavos"]

    # Define a situação das naturezas
    df["Situacao"] = "Saldo suficiente"

    df.loc[df["Diferenca"] > 0, "Situacao"] = "Saldo excedente"
    df.loc[df["Diferenca"] < 0, "Situacao"] = "Saldo insuficiente"

    # Identifica as naturezas não cadastradas no SIOFI
    df.loc[df["_merge"] == "right_only", "Situacao"] = "Não cadastrada"

    # Teste no terminal

    return df

def calcular_migracoes_sequencial(df_original, sequencial):

    # preserva os dados originais da consulta
    df= df_original.copy()
    transferencias= []

    # verifica se existem naturezas não cadastradas
    if(df["_merge"] == "right_only").any():
        return {"situacao": "Natureza não cadastrada", "migracoes": []}

    # verifica se existem valores ausentes ou inválidos
    if df[["SaldoCentavos", "NecessarioCentavos"]].isna().any().any():
        raise ValueError("Existem valores ausentes no sequencial.")

    if(df["NecessarioCentavos"] < 0).any():
        raise ValueError("Valor necessário negativo.")

    # calcula a diferença entre disponível e necessário
    df["Diferenca"]= (df["SaldoCentavos"] - df["NecessarioCentavos"])

    # verifica se o sequencial possui saldo total suficiente
    total= df["Diferenca"].sum()
    if total < 0:
        return {"situacao": "Saldo insuficiente", "migracoes": []}

    # indentifica as naturezas com déficit
    df_deficit= df[df["NecessarioCentavos"] > df["SaldoCentavos"]].index
    # identifica as naturezas com folga
    df_folga= df[df["NecessarioCentavos"] < df["SaldoCentavos"]].index

    # tata as naturezas

    df["Diferenca"] = abs(df["Diferenca"])

    for i in df_deficit:
        for j in df_folga:

            # se ainda precisa receber saldo
            if df.at[i, "Diferenca"] == 0:
                break
            # verifica se ainda existe saldo excedente
            if df.at[j, "Diferenca"] <= 0:
                continue

            necessario= df.at[i, "Diferenca"]
            folga= df.at[j, "Diferenca"]

            # tranfere o necessario respeitando o limite 
            valor_a_ser_transferido= min(necessario, folga)
            if valor_a_ser_transferido == 0:
                continue

            #a atualiza as diferenças e os saldos simulados
            df.loc[i, "Diferenca"] -= valor_a_ser_transferido
            df.loc[j, "Diferenca"] -= valor_a_ser_transferido

            df.loc[i, "SaldoCentavos"] += valor_a_ser_transferido
            df.loc[j, "SaldoCentavos"] -= valor_a_ser_transferido

            # registra a transferencia calculada
            transferencias.append({
                "sequencial": sequencial,
                "de": df.at[j, "Codigo Nat. Despesa"],
                "para": df.at[i, "Codigo Nat. Despesa"],
                "valor_centavos": int(valor_a_ser_transferido),
                "situacao": "Calculada"
            })

    if(df["SaldoCentavos"] < df["NecessarioCentavos"]).any():
        raise ValueError("Existem déficits não atendidos após o cálculo.")

    if df["SaldoCentavos"].sum() != df_original["SaldoCentavos"].sum():
            raise ValueError("O saldo total foi alterado durante o cálculo.")

    # define a situação geral do sequencial
    if transferencias:
        situacao= "Migração necessária"
    else:
        situacao= "Saldo suficiente"

    return{"situacao": situacao, "migracoes": transferencias}

def chave_migracao(migracao):

    return(str(migracao["sequencial"]), str(migracao["de"]), str(migracao["para"]), migracao["valor_centavos"])


def revalidar_migracoes(driver, item, migracoes):

    sequencial= item["sequencial"]

    # Consulta os saldos atuais
    df_siofi= consultar_saldos_sequencial(driver, sequencial)

    # Compara com a planilha original
    df_comparado= comparar_saldos_sequenciais(item, df_siofi)

    # Recalcula todas as migrações do sequencial
    resultado= calcular_migracoes_sequencial(df_comparado, sequencial)

    if resultado["situacao"] != "Migração necessária":
        raise ValueError(f"Sequencial {sequencial}: {resultado['situacao']}")

    migracoes_calculadas= resultado["migracoes"]

    # Compara as migrações aprovadas com as recalculadas
    plano_original= Counter(chave_migracao(m) for m in migracoes)
    plano_atual = Counter(chave_migracao(m) for m in migracoes_calculadas)

    if plano_original != plano_atual:
        raise ValueError(f"O plano do sequencial {sequencial} sofreu alterações. Realize uma nova consulta.")

    return migracoes_calculadas


def migrar_empenhos_service(migracoes, itens):

    driver_migracao = None
    resultados = []

    # Agrupa as migrações por sequencial
    migracoes_por_sequencial = {}

    for migracao in migracoes:

        sequencial = migracao["sequencial"]
        migracoes_por_sequencial.setdefault(sequencial, []).append(migracao)

    try:

        driver_migracao = iniciar_firefox()
        driver_migracao.maximize_window()

        realizar_login_with_credentials(driver_migracao, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))
        driver_migracao.switch_to.default_content()
        click(driver_migracao, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))

        esperar_tela_siafic(driver_migracao)

        # Primeiro acesso pelo SIAFIC
        driver_migracao.switch_to.default_content()

        click(driver_migracao, (By.XPATH, '//*[text()="Ex.Orçamento"]'), delay=2)

        click(driver_migracao, (By.XPATH, '//*[text()="Consulta Elemento SubElemento"]'))

        driver_migracao.switch_to.default_content()
        switch_to_frame(driver_migracao, (By.NAME, "principal"))

        # Percorre os sequenciais
        for indice, (sequencial, transferencias) in enumerate(migracoes_por_sequencial.items()):

            # Retorna à consulta para os próximos sequenciais

            if indice > 0:
                if not acessar_consulta_empenhos(driver_migracao):
                    raise RuntimeError("Não foi possível acessar a tela de consulta.")

            # Revalida todas as migrações daquele sequencial
            migracoes_validadas = revalidar_migracoes(driver_migracao, itens[sequencial], transferencias)

            # Percorre as migrações do sequencial
            for migracao in migracoes_validadas:

                if not acessar_migracao_saldo(driver_migracao):
                    raise RuntimeError("Não foi possível acessar a tela de migração.")

                preparar_transferencia(driver_migracao, migracao)

                
                confirmar_transferencia(driver_migracao)
                resultados.append({**migracao, "situacao": "Preparada para teste"})

        return {"status": "success", "message": f"{len(resultados)} migrações realizadas com sucesso.", "resultados": resultados}

    except Exception as erro:

        return{"status": "error", "message": str(erro), "resultados": resultados}

    finally:

        if driver_migracao is not None:
            driver_migracao.quit()