# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================
import sys, os
from datetime import datetime, date
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) 
import pandas as pd
from pathlib import Path

from time import sleep
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from app.utils.selenium_utils import click, send_keys, select_option, WebDriverWait
from selenium.common.exceptions import TimeoutException
from app.utils.exceptions import ErroLiquidarEmpenho

# # =================================================================================================================================================================
# # FUNÇÕES GERAIS
# # =================================================================================================================================================================

PASTA_CONTROLE= Path(r"Z:\SPF\GOF\Automações Gerof\Controle Liquidar Folha")
PASTA_CONTROLE.mkdir(parents=True, exist_ok=True)


def formatar_moeda_br(valor):
    return f"{float(valor):,.2f}".replace(",","X").replace(".", ",").replace("X",".")

def preencher_valor(driver, natureza, valor):
    
    try:
        encontrar_natureza= driver.find_element(By.XPATH, f"//tr[td[contains(normalize-space(), '{natureza}')]]")
        campo= encontrar_natureza.find_element(By.XPATH, ".//input[starts-with(@name, 'valorDocLiq')]")

        campo.click()
        campo.clear()
        campo.send_keys(str(valor))
    
    except Exception as erro:
        print(f"Erro ao encontrar natureza: {natureza} - {erro}")


def selecionar_documento(driver, doc):
    
    tipos_doc= {

        "Nota Fiscal": 1,
        "Recibo": 2,
        "Folha de Pagamento - Líquido": 3,
        "Folha de Pagamento - Desconto": 4,
        "Fatura": 5,
        "Fundo Rotativo": 6,
        "Outros": 9,
    }

    opcao= tipos_doc.get(doc)
    
    if not opcao:
        raise ErroLiquidarEmpenho(f"Tipo de documento inválido: {doc}")
    
    select_option(driver, (By.NAME, "tipoDocumento"), option_value=opcao)


def liquidar_empenhos_folha(driver, empenho):

       
    click(driver, (By.ID, "txtOrgao"))
    send_keys(driver, (By.ID, "txtOrgao"),"2401")

    click(driver, (By.XPATH, '/html/body/form/center/table/tbody/tr[3]/td[2]/input'))
    send_keys(driver, (By.XPATH,'/html/body/form/center/table/tbody/tr[3]/td[2]/input'), int(empenho['Sequencial']), check_value=False)

    click(driver, (By.ID, "txtSequencialGrupo"))
    send_keys(driver, (By.ID, "txtSequencialGrupo"), int(empenho['Empenho']), check_value=False)

    click(driver, (By.NAME, "botao1"))
        
    try: 

        alert= WebDriverWait(driver, 3).until(EC.alert_is_present())
        texto= alert.text.strip()
        alert.accept()

        if "O empenho não tem saldo a liquidar." in texto:
            raise ErroLiquidarEmpenho(texto)
        
    except TimeoutException:
        print("Nenhum alertta encontrado")

    # Selecionar o tipo de docmunto
    selecionar_documento(driver, empenho["TipoDoc"])

    click(driver, (By.NAME, "numeroDocumento"))

    natureza= empenho["Natureza"].split(".")
    num_doc= empenho["DocLiquidação"] + " " + natureza[3] + "." + natureza[4]
    send_keys(driver, (By.NAME, "numeroDocumento"), num_doc)

    # Separa a data de hoje
    data_hoje = datetime.today().strftime("%d/%m/%Y").split("/")
    
    # Data Documento
    click(driver, (By.NAME, "diaDocumento"))
    send_keys(driver, (By.NAME, "diaDocumento"), data_hoje[0])
    send_keys(driver, (By.NAME, "mesDocumento"), data_hoje[1])
    send_keys(driver, (By.NAME, "anoDocumento"), data_hoje[2])

    # Data Referência
    click(driver, (By.NAME, "diaReferencia"))
    send_keys(driver, (By.NAME, "diaReferencia"), data_hoje[0])
    send_keys(driver, (By.NAME, "mesReferencia"), data_hoje[1])
    send_keys(driver, (By.NAME, "anoReferencia"), data_hoje[2])

    # Data do Atesto
    click(driver, (By.NAME, "txtDiaAtesto"))
    send_keys(driver, (By.NAME, "txtDiaAtesto"), data_hoje[0])
    send_keys(driver, (By.NAME, "txtMesAtesto"), data_hoje[1])
    send_keys(driver, (By.NAME, "txtAnoAtesto"), data_hoje[2])

    if empenho['TipoDoc'] == "Nota Fiscal":
        
        click(driver, (By.ID, "serie"))
        send_keys(driver, (By.ID, "serie"), "999999999")

        click(driver, (By.ID, "modelo"))
        send_keys(driver, (By.ID, "modelo"), "99999")
        ultimo_dia= date.today().replace(month=12, day=31).strftime("%d/%m/%Y").split("/")
        click(driver, (By.NAME, "diaValidade"))
        send_keys(driver, (By.NAME, "diaValidade"), ultimo_dia[0])
        send_keys(driver, (By.NAME, "mesValidade"), ultimo_dia[1])
        send_keys(driver, (By.NAME, "anoValidade"), ultimo_dia[2])

    click(driver, (By.NAME, "textHistorico"))
    send_keys(driver, (By.NAME, "textHistorico"), empenho['Histórico'])

    preencher_valor(driver, empenho["Natureza"], formatar_moeda_br(empenho["Soma de SomaARRED"]))

    click(driver, (By.NAME, "botao3"))

    try: 

        alert= WebDriverWait(driver, 3).until(EC.alert_is_present())
        texto= alert.text.strip()
        alert.accept()
        click(driver, (By.NAME, "botao5"))

        # Caso encontre o alerta guarda o erro e vai para o proximo empenho
        if not texto.startswith("Liquidação efetuada com sucesso na"):
            raise ErroLiquidarEmpenho(texto)
    
    except TimeoutException:
        print("Nenhum alerta encontrado")

    click(driver,(By.NAME, "botao8"))

        
#liquidar_empenhos()