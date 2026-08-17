# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para lançar os empenhos planilhados pela GEROF no SIOFI."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import time

# Imports de terceiros
from selenium.webdriver.common.by import By
from flask import session
import pandas as pd
from babel.numbers import format_currency

# Imports locais
from app.utils.file_utils import select_file
from app.utils.selenium_utils import *
from app.utils.expresso_utils import *

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def buscar_empenhos(sequencial: str):
    """
    Busca o saldo de determinado sequencial.
    """

    # Seleciona o arquivo de fechamento dos empenhos
    filepath = select_file()
    if not filepath:
        raise Exception("Nenhum arquivo selecionado.")

    # Inicia o driver do Chrome e realiza o login no SIOFI
    driver = iniciar_chrome()
    driver.maximize_window()
    realizar_login(driver)
    
    click(driver, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
    click(driver, (By.XPATH, '//*[text()="Ex.Orçamento"]'),delay=30)
    click(driver, (By.XPATH, '//*[text()="Consulta Elemento SubElemento"]'))

    # Navega para a página de consultas do SIOFI
    switch_to_frame(driver, (By.NAME, "principal"))
    send_keys(driver, (By.NAME, "txtCodigoOrgao"), "2401")
    click(driver, (By.XPATH, '//*[@value="Consultar"]'))

    # Extrai os dados de cada sequencial
    click(driver, (By.NAME, sequencial))
    time.sleep(1)
    data = get_table_data(driver, (By.XPATH, "/html/body/form/center/table[2]"))
    
    # Organiza a formatação dos dados
    data = data[1:]
    df_siofi = pd.DataFrame(data, columns=['Codigo Nat. Despesa',	'Elemento',	'SubElemento',	'Valor',	'Saldo Empenhado',	'Saldo a Empenhar'], dtype=str)

    # Carrega a planilha de fechamento dos empenhos
    df_fechamento = pd.read_excel(filepath, sheet_name="MigraçãoElemento", skiprows=2, dtype=str)
    df_fechamento = df_fechamento[df_fechamento['SequencialSUP'] == str(sequencial)] # Filtra pelo sequencial

    # Busca o total da planilha de fechamento
    df_siofi = pd.merge(df_siofi, df_fechamento[['CódNat', 'Soma de SomaARRED']], how='left', left_on='Codigo Nat. Despesa', right_on='CódNat')

    # Formata os valores
    df_siofi["Valor"] = df_siofi["Valor"].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).astype(float).round(2)
    df_siofi["Saldo Empenhado"] = df_siofi["Saldo Empenhado"].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).astype(float).round(2)
    df_siofi["Saldo a Empenhar"] = df_siofi["Saldo a Empenhar"].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).astype(float).round(2)
    df_siofi['Soma de SomaARRED'] = df_siofi['Soma de SomaARRED'].fillna(0).round(2)
    df_siofi['Valor Disponível'] = df_siofi["Saldo a Empenhar"].apply(lambda x: format_currency(x, currency="BRL", locale="pt_BR"))
    df_siofi['Valor Necessário'] = df_siofi["Soma de SomaARRED"].apply(lambda x: format_currency(x, currency="BRL", locale="pt_BR"))

    # Exporta para uma planilha
    download_dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    try:
        df_siofi.to_excel(os.path.join(download_dir, "saldo_empenhos.xlsx"), index=False)
    except:
        os.makedirs(download_dir)
        df_siofi.to_excel(os.path.join(download_dir, "saldo_empenhos.xlsx"), index=False)

    # Retorna os dados
    return df_siofi


def calcular_migracoes():
    """
    Calcula as transferências necessárias.
    """

    # Carrega os dados buscados no SIOFI
    dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    df_original = pd.read_excel(os.path.join(dir, "saldo_empenhos.xlsx"), sheet_name="Sheet1")
    df = df_original.copy()

    # Verifica se tem fundos suficientes
    df['Diferenca'] = (df['Saldo a Empenhar'] - df['Soma de SomaARRED']).round(2)
    df['Diferenca'] = abs(df['Diferenca'])
    total = df['Diferenca'].sum()
    if total < 0 :
        raise Exception("Saldo insuficiente.")

    # Calcula os déficits
    df_deficit = df[df['Soma de SomaARRED'] > df['Saldo a Empenhar']].index
    df_folga = df[df['Soma de SomaARRED'] < df['Saldo a Empenhar']].index
    transferencias = []
    for i in df_deficit:
        for j in df_folga:

            # Verifica se ainda é necessário mais saldo
            if df.at[i, "Diferenca"] == 0:
                break

            # Verifica se ainda tem saldo
            if df.at[j, "Diferenca"] <= 0:
                continue

            # Calcula quanto é possível e necessário transferir
            necessario = df.at[i, "Diferenca"]
            folga = df.at[j, "Diferenca"]
            valor_a_ser_transferido = min(necessario, folga).round(2)

            # Verifica se há valor a ser transferido
            if valor_a_ser_transferido == 0:
                continue

            # Realiza as alterações
            df.loc[i, "Diferenca"] -= valor_a_ser_transferido
            df.loc[j, "Diferenca"] -= valor_a_ser_transferido
            df.loc[i, "Saldo a Empenhar"] += valor_a_ser_transferido
            df.loc[j, "Saldo a Empenhar"] -= valor_a_ser_transferido
            transferencias.append({"de": df.at[j, "Codigo Nat. Despesa"], "para": df.at[i, "Codigo Nat. Despesa"], "valor": valor_a_ser_transferido, "valor_formatado": format_currency(valor_a_ser_transferido, currency="BRL", locale="pt_BR")})
    
    # Exporta as transferências para Excel
    download_dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    df_transferencias = pd.DataFrame(transferencias)
    df_transferencias.to_excel(os.path.join(download_dir, "transferencias.xlsx"), index=False)

    return df_original, df_transferencias


def realizar_transferencia(driver, sequencial, de, para, valor):
    """
    Navega para a página de migração do SIOFI.
    """

    # Navega para a página de migração
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Migrar Saldo Entre Elemento SubElemento"]'))
    send_keys(driver, (By.NAME, "txtCodigoOrgaoOrigem"), "2401")
    click(driver, (By.XPATH, '//*[@value="Incluir"]'))

    # seleciona o input na linha do sequencial
    trs = driver.find_element(By.XPATH, "/html/body/form/center/table[2]").find_elements(By.TAG_NAME, "tr")
    for tr in trs:
        tds = tr.find_elements(By.TAG_NAME, "td")
        if len(tds) > 0 and tds[0].text == sequencial:
            tr.find_element(By.TAG_NAME, "input").click()
            break

    # Realiza as transferências
    tbody = driver.find_element(By.XPATH, "/html/body/form/center/table[3]/tbody")
    trs = tbody.find_elements(By.TAG_NAME, "tr")
    for tr in trs:
        tds = tr.find_elements(By.TAG_NAME, "td")
        if len(tds) > 0 and tds[1].text == de:
            send_keys(driver, (By.ID, "txtJustificativa"), 'Migração de saldo.', check_value=False)
            click(driver, (By.XPATH, f'//*[text()="{de}"]/../td/input[@type="radio"]'))
            send_keys(driver, (By.XPATH, f'//*[text()="{de}"]/../td[6]/input'), "{:.2f}".format(valor), check_value=False)
            send_keys(driver, (By.XPATH, f'//*[text()="{de}"]/../td[7]/input'), para)
            click(driver, (By.XPATH, '//*[@value="Continuar"]'))
            click(driver, (By.XPATH, '//*[@value="Confirmar"]'))
            
            # Verifica se a migração foi realizada com sucesso
            if not find(driver, (By.XPATH, '//*[text()="Migração realizada com sucesso."]')):
                raise Exception("Erro ao migrar o saldo.")
            
            # Finaliza a transferência
            return


def migrar_empenhos(sequencial: str):
    """
    Migra as transferências calculadas.
    """

    # Formata o sequencial para string com 3 dígitos
    sequencial = str(sequencial).zfill(3)

    # Carrega os dados buscados no SIOFI
    dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    df = pd.read_excel(os.path.join(dir, "transferencias.xlsx"), sheet_name="Sheet1", dtype=str)
    df['valor'] = df['valor'].astype(float).round(2)

    # Inicia o driver do Chrome e realiza o login no Expresso
    driver = iniciar_chrome()
    driver.maximize_window()
    realizar_login_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))
    
    # Navega para a página de migrações do SIOFI
    click(driver, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
    click(driver, (By.XPATH, '//*[text()="Ex.Orçamento"]'),delay=30)
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Migrar Saldo Entre Elemento SubElemento"]'))

    # Realiza as transferências
    for index, row in df.iterrows():
        realizar_transferencia(driver, sequencial, row['de'], row['para'], row['valor'])