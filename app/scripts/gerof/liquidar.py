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

def formatar_moeda_br(valor):
    return f"{float(valor):,.2f}".replace(",","X").replace(".", ",").replace("X",".")

# Função para selecionar o documento de acordo com a linha da planilha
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


def liquidar_empenhos(driver, empenho):


    click(driver, (By.ID, "txtExercicio"))
    send_keys(driver, (By.ID, "txtExercicio"), int(empenho["Exercício"]), check_value=False)

    click(driver, (By.ID, "txtOrgao"))
    send_keys(driver, (By.ID, "txtOrgao"),"2401")

    click(driver, (By.XPATH, '/html/body/form/center/table/tbody/tr[3]/td[2]/input'))
    send_keys(driver, (By.XPATH,'/html/body/form/center/table/tbody/tr[3]/td[2]/input'), int(empenho['Sequencial']), check_value=False)

    click(driver, (By.ID, "txtSequencialGrupo"))
    send_keys(driver, (By.ID, "txtSequencialGrupo"), int(empenho['Empenho']), check_value=False)

    click(driver, (By.NAME, "botao1"))

    sigmate= str(empenho.get("SIGMATE", "")).strip().lower()

    if sigmate == "sim":
        nota_fiscal= str(empenho["DocLiquidação"]).strip()
        linha= driver.find_element(By.XPATH, f"//tr[td[normalize-space()='{nota_fiscal}']]")
        opcao= linha.find_element(By.XPATH, ".//input[@type='radio']")
        opcao.click()

        click(driver, (By.NAME,"botao3"))

    # Verifica se deu alguma alerta de SALDO    
    try: 

        alert= WebDriverWait(driver, 3).until(EC.alert_is_present())
        texto= alert.text.strip()
        alert.accept()
        # Caso encontre o alerta guarda o erro e vai para o proximo empenho
        if "O empenho não tem saldo a liquidar." in texto:
            raise ErroLiquidarEmpenho(texto)
        
    except TimeoutException:
        print("Nenhum alerta encontrado")

    data_hoje = datetime.today().strftime("%d/%m/%Y").split("/")
    # Selecionar o tipo de docmunto
    if sigmate != "sim":
        selecionar_documento(driver, str(empenho["TipoDOC"]).strip())

        click(driver, (By.NAME, "numeroDocumento"))

        send_keys(driver, (By.NAME, "numeroDocumento"), str(empenho["DocLiquidação"]).strip())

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

    # Nota Fiscal ele possue campos especificos para preencher
    if empenho['TipoDOC'] == "Nota Fiscal" or sigmate == "sim":
        
        click(driver, (By.ID, "serie"))
        send_keys(driver, (By.ID, "serie"), "999999999")

        click(driver, (By.ID, "modelo"))
        send_keys(driver, (By.ID, "modelo"), "99999")

        # Pegar o ultimo dia do ano
        if empenho['TipoDOC'] == "Nota Fiscal" and sigmate != "sim":
            ultimo_dia= date.today().replace(month=12, day=31).strftime("%d/%m/%Y").split("/")
            click(driver, (By.NAME, "diaValidade"))
            send_keys(driver, (By.NAME, "diaValidade"), ultimo_dia[0])
            send_keys(driver, (By.NAME, "mesValidade"), ultimo_dia[1])
            send_keys(driver, (By.NAME, "anoValidade"), ultimo_dia[2])


    # Verifica o TRIBUTO
    if empenho["Tributos"].lower() == "não":
        click(driver, (By.ID, "rdTributoN"))
    else:
        click(driver, (By.ID, "rdTributoS"))

    click(driver, (By.NAME, "textHistorico"))
    send_keys(driver, (By.NAME, "textHistorico"), empenho['Histórico'])

    campo_valor = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH,"//input[starts-with(@id, 'valorDocLiq') and starts-with(@name, 'valorDocLiq')]")))
    valor = formatar_moeda_br(empenho["Valor"])

    campo_valor.click()
    campo_valor.clear()
    campo_valor.send_keys(valor)

    sleep(1)
    click(driver, (By.NAME, "botao3"))

    # Captura a fila
    campo_fila = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH,"//input[starts-with(@id, 'idFilaOrdemCronologica')]/preceding-sibling::td[1]")))
    fila= campo_fila.text.strip()
    print(f"Fila encontrada: {fila}")

    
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

    sleep(2)
    click(driver,(By.NAME, "botao8"))
<<<<<<< HEAD
    return fila


=======
    return fila
>>>>>>> 049730e8 (feat (Sistema Financeiro) atualizações do sistema)
