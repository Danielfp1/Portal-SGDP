# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

import sys, os
import time
import json
import unicodedata
import requests
import base64
from datetime import datetime
from pathlib import Path
from PyPDF2 import PdfMerger
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais
import pandas as pd
from selenium.common.exceptions import StaleElementReferenceException
from openpyxl import load_workbook
from time import sleep
from decimal import Decimal, ROUND_HALF_UP
from app.utils.selenium_utils import click, send_keys, switch_to_frame, select_option, find, switch_to_window
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select,WebDriverWait
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from app.utils.exceptions import ErroAoGerarDareLiquido, ErroGarantirReceitaAberta,ErroRenomearPDF,ErroPreencherContribuinte, ErroGerarDaresEconomia

# # =================================================================================================================================================================
# # FUNÇÕES GERAIS
# # =================================================================================================================================================================

# PASTAS CRIADAS NA PASTA Z
# Z:\SPF\GOF\download_dares
# Z:\SPF\GOF\Dares Folha


# Variaveis globais

PASTA_DOWNLOAD= Path(r"Z:\SPF\GOF\download_dares")
PASTA_BASE_DARE= Path(r"Z:\SPF\GOF\Dares Folha")


# Função que garante RECEITA ABERTA no site da Economia
def garantir_receita_aberta(driver, timeout=20):
    
    wait= WebDriverWait(driver, timeout)

    try:
        driver.switch_to.default_content()

        for _ in range(5):
           
            try:
                aba= wait.until(EC.element_to_be_clickable((By.ID, "frmEmissao:apReceitaEstadual:tabTributos")))
                if aba.get_attribute("aria-expanded") == "true":
                   break
                aba.click()
                sleep(1)
            
            except StaleElementReferenceException:
                sleep(1)     

        for _ in range(5):
            
            try:
                raiz= wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="frmEmissao:apReceitaEstadual:treeReceita_node_0"]/div')))
                if raiz.get_attribute("aria-expanded") == "true":
                    break
                raiz.click()
                sleep(1)
            
            except StaleElementReferenceException:
                sleep(1)    

    except ErroGarantirReceitaAberta as e:
        print(f"Erro: {e}")

#  Verifica se o DRIVER esta na tela de empenho 
def tela_empenho_aberta(driver):
    
    try:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))

        driver.find_element(By.NAME, "exercicio")
        driver.find_element(By.NAME, "txtOrgao")
        driver.find_element(By.NAME, "seqDot")
        driver.find_element(By.NAME, "seqEmp")

        return True
    except Exception:
        driver.switch_to.default_content()
        return False


# Voltar para tela menu SIOF
def volta_efetuar_guia(driver):
        
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "menu"))

    click(driver, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)
    click(driver, (By.XPATH, '//*[text()="Efetuar Guia/Anulação OP/Estornos"]'))

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))


# Função para voltar para tela contribuinte
def abrir_tela_contribuinte(driver):
    driver.get("https://arr.economia.go.gov.br/arr-www/view/entradaContribuinte.jsf")
    click(driver,(By.ID, 'frmEntradaContribuinte:entradaContribuinte2:10:botaoEmissaoDARE'))
    switch_to_window(driver, -1)
    click(driver,(By.XPATH, '//*[text()="Não Inscrito no Cadastro de Contribuintes do Estado de Goiás"]'))
    click(driver,(By.ID, "frmEmissao:apContribuinte:radioCPFCNPJ:0"))

def remover_acento(texto: str):
    # Converte o valor para string e separa as letras dos "ACENTOS"
    texto_normal= unicodedata.normalize('NFD', str(texto))
    texto_alterado=""

    for caractere in texto_normal:
        # Concatena todos caracteres que não forem "ACENTOS" (~ ´ ^ `)
        if unicodedata.category(caractere) != 'Mn':
            texto_alterado += caractere
    return texto_alterado

"""
    função para verificar se o valor do dare a ser gerado é valido
    valor != '0'
    valor != '-'
    valor != 'NaN'
"""
def valor_dare_valido(valor):
    
    # Caso o valor for 'NaN
    if(pd.isna(valor)):
        return False
    
    # Caso o valor estiver '-'
    if(str(valor).strip()=="-"):
        return False
    
    # Se o valor for maior que 0 quer dizer que pode ser gerado o dare então retorna o valor
    try:
        return float(valor)>0
    except(TypeError, ValueError):
        return False

def formatar_valor_dare(valor):
    valor= Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{float(valor):,.2f}".replace(",","X").replace(".",",").replace("X",".")

def formatar_moeda_br(valor):
    return f"{float(valor):,.2f}".replace(",","X").replace(".", ",").replace("X",".")

def clicar_xpath_js(driver, xpath, tentativas=5):
    for _ in range(tentativas):
        try:
            opcao=WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcao)
            driver.execute_script("arguments[0].click();", opcao)
            return
        except Exception:
            sleep(1)
    raise Exception(f"Não foi possível clicar no xpath: {xpath}")

def atualizar_status(caminho_planilha, linha_excel, status):
    
    planilha= load_workbook(caminho_planilha)
    linha_alterada=planilha['BASE']

    linha_alterada[f"D{linha_excel}"]= status
    planilha.save(caminho_planilha)
    planilha.close()


# Preenche a tela contribuinte 1 vez por linha do Excel (SITE ECONOMIA)
def preencher_contribuinte(driver, servidor):
    
    try:

        abrir_tela_contribuinte(driver)
        sleep(1)
        # Preencher CNPJ
        click(driver,(By.NAME, "frmEmissao:apContribuinte:txtNumeroCPFCNPJ"))
        campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:txtNumeroCPFCNPJ")
        # trata o CNPJ
        cnpj= str(servidor["CNPJ"]).replace(".","").replace("/","").replace("-","").strip() # Deixa apenas os números do CNPJ
        if cnpj.endswith(".0"):
            cnpj= cnpj[-2]
        cnpj= cnpj.zfill(14)
        campo.click()
        campo.send_keys(Keys.CONTROL, "A")
        campo.send_keys(Keys.BACKSPACE)
        for digito in cnpj:
            campo.send_keys(digito)

        # Preencher razão social    
        click(driver, (By.ID, "frmEmissao:apContribuinte:txtNomeRazaoSocial"))
        send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtNomeRazaoSocial"), servidor['CESSIONÁRIO'])

        # Preencher CEP
        campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:txtCEP")
        campo.click()
        campo.send_keys(Keys.CONTROL, "A")
        campo.send_keys(Keys.BACKSPACE)
        for digito in servidor['CEP']:
            campo.send_keys(digito)

        # Preencher Logradouro
        send_keys(driver,(By.ID, "frmEmissao:apContribuinte:txtLogradouro"), servidor["LOGRADOURO"], check_value=False)

        # Preencher Número
        send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtNumero"), servidor["NÚMERO"], check_value=False)

        # Preencher Complemento
        send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtComplemento"), servidor["COMPLEMENTO"], check_value=False)    

        # Preencher Bairro
        send_keys(driver, (By.ID, "frmEmissao:apContribuinte:txtBairro"), servidor["BAIRRO"], check_value=False) 

        # Preencher Estado
        nome_estado= remover_acento(servidor["ESTADO"]).upper()
        click(driver,(By.NAME, "frmEmissao:apContribuinte:txtEstado_editableInput"), delay=0.5)
        xpath_estado=f"//li[contains(@class,'ui-selectonemenu-item') and normalize-space(.)='{nome_estado}']"
        opcao_estado= WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath_estado)))
        driver.execute_script("arguments[0].click();", opcao_estado)

        # Preencher Municipio
        cidade_original= " ".join(str(servidor["CIDADE"]).split())
        cidade= remover_acento(cidade_original).upper()
        sleep(1)
        locator_municipio= (By.ID, "frmEmissao:apContribuinte:acpMunicipio_input")
        # Tratamento para Municipio de CABO FRIO
        if cidade== "CABO FRIO":
            for tentativa in range(10):
                try:
                    campo= WebDriverWait(driver, 20, ignored_exceptions=(StaleElementReferenceException)).until(EC.element_to_be_clickable(locator_municipio))
                    campo.click()
                    campo.send_keys(Keys.CONTROL, "A")
                    campo.send_keys(Keys.BACKSPACE)
                    campo.send_keys("CABO")
                    time.sleep(1)

                    campo= WebDriverWait(driver, 20, ignored_exceptions=(StaleElementReferenceException)).until(EC.element_to_be_clickable(locator_municipio))
                    campo.send_keys(Keys.ARROW_DOWN)
                    time.sleep(0.3)
                    campo.send_keys(Keys.ENTER)
                    break
                except StaleElementReferenceException:
                    print(f"Tentando selecionar o municipio de 'Cabo Frio' {tentativa + 1}/10")
                    time.sleep(1)
            else:
                 raise Exception(f"Nao foi possivel preencher o municipio: {cidade}")
        else:
            campo= driver.find_element(By.ID, "frmEmissao:apContribuinte:acpMunicipio_input")
            campo.clear()
            campo.send_keys(remover_acento(servidor["CIDADE"]))
            sleep(1)
            campo.send_keys(Keys.ENTER)

        click(driver, (By.ID, "frmEmissao:btnContinueBaixo"), delay=5)     

        # garante que está na última janela aberta
        driver.switch_to.window(driver.window_handles[-1])

        # garante que está fora de qualquer frame
        driver.switch_to.default_content()
    
    except ErroPreencherContribuinte as e:
        print(f"Erro: {e}")
        



###########################
## Fuções para os PDF's
###########################

"""
Cria a a estrutura das pastas
 DARES/
 └── processo/
     └── competencia/
"""
def criar_pasta_processo(processo, data):
    
    # Transforma o processo em String
    processo= str(processo).strip()
    data= pd.to_datetime(data)

    # Transforma a data para 01-2026
    mes_ano= data.strftime("%m-%Y")
    
    pasta_destino= PASTA_BASE_DARE/processo/mes_ano

    pasta_destino.mkdir(parents=True, exist_ok=True)

    return pasta_destino

# Renomear PDF
def renomear_pdf(pdf_novo, nome_novo, pasta_destino):
    try:
        novo_caminho= pasta_destino / nome_novo
        pdf_novo.rename(novo_caminho)
        return novo_caminho
    except ErroRenomearPDF as e:
          print(f"Erro: {e}")

# Unir os PDF's
def unir_pdfs(pasta_destino, competencia):
    pasta_destino= Path(pasta_destino)
    competencia= pd.to_datetime(competencia).strftime("%m-%Y")

    # Lista dos PDF's que serão juntados
    arquivos=[
        pasta_destino / "DARE_LIQUIDO.pdf",
        pasta_destino / "VALOR_TOTAL_PREV.pdf",
        pasta_destino / "VALOR_TOTAL_13º.pdf",
        pasta_destino / "VALOR_Total_Outros.pdf",
    ]

    # Caso não existir nenhum arquivo para Unificar
    if not any(arquivo.exists() for arquivo in arquivos):
        raise FileNotFoundError("Nenhum PDF encontrado para unificação")
    
    # Alterar o nome do PDF unificado
    nome_pdf_unificado= f"Documento de Arrecadação de Receitas Estaduais - DARE - {competencia}.pdf"
    caminho_saida= pasta_destino / nome_pdf_unificado

    merger= PdfMerger()
    for arquivo in arquivos:
        if arquivo.exists():
            merger.append(str(arquivo))

    merger.write(str(caminho_saida))
    merger.close()

    return caminho_saida

# Espera até um PDF novo ser baixado e retorna o caminho dele
def esperar_pdf(pdf_anterior, timeout=60):
    inicio= time.time()

    while time.time() - inicio < timeout:
        pdf_novo=set(PASTA_DOWNLOAD.glob("*.pdf"))
        novos= list(pdf_novo - pdf_anterior)
        baixando= list(PASTA_DOWNLOAD.glob("*.crdownload")) + list(PASTA_DOWNLOAD.glob("*.part"))

        if novos and not baixando:
            return max(novos, key=lambda p: p.stat().st_ctime)
        sleep(1)
    raise TimeoutError("PDF não encontrado")

# # =================================================================================================================================================================
# # DARES
# # =================================================================================================================================================================


# Gerar DARE para Valor Liquido
def gerar_dare_liquido(driver, data_vencimento_liquido, servidor, pasta_destino):
    
    try:
        
        if not tela_empenho_aberta(driver):
            
            driver.switch_to.default_content()
            click(driver, (By.XPATH, '//*[text()="Sistema de Programação e Execução Orçamentária e Financeira"]'))
            sleep(10)

            # Ir para ORDEM DE PAGAMENTO
            click(driver, (By.XPATH, '//*[text()="Ex.Financeira"]'), delay=2)
            click(driver, (By.XPATH, '//*[text()="Efetuar Guia/Anulação OP/Estornos"]'))

            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "principal"))
        else:
            driver.switch_to.default_content()
            switch_to_frame(driver, (By.NAME, "principal"))

        # Divide o EMPENHO e preenche os devidos campos
        emp_guia = str(servidor.get("EMPGuia", "")).strip()
        dados_empenho = emp_guia.split(".")
        send_keys(driver, (By.NAME, "exercicio"), dados_empenho[0])
        send_keys(driver, (By.NAME, "txtOrgao"), dados_empenho[1])
        send_keys(driver, (By.NAME, "seqDot"), dados_empenho[2])
        send_keys(driver, (By.NAME, "seqEmp"), dados_empenho[3])
        
        select_option(driver, (By.NAME, "optTipoDocCodg"), option_value=2)
        
        click(driver, (By.ID, "btn1"))

        click(driver, (By.XPATH, f"//u[text()='{dados_empenho[4][-3:]}']"))

        select_option(driver, (By.NAME, "ckbDevolucao"), option_value="true")

        click(driver, (By.NAME, "browserBeneficiario"))

        driver.switch_to.window(driver.window_handles[-1])

        click(driver, (By.XPATH, "//input[@value='2']"))

        send_keys(driver, (By.NAME, "cpfCNPJ"), servidor['CNPJ'])
        # send_keys(driver, (By.NAME, "nomePessoa"), servidor['SERVIDOR'])
        
        click(driver, (By.XPATH, "//input[@value='Continuar']"))

        click(driver, (By.NAME, "selRegistro"))

        click(driver, (By.XPATH, "//input[@value='Continuar']"))

        driver.switch_to.window(driver.window_handles[0])
        switch_to_frame(driver, (By.NAME, "principal"))

        click(driver, (By.NAME, "txtHistorico"))
        
        # aguarda o campo do endereço aparecer
        WebDriverWait(driver, 20).until(lambda d: len(Select(d.find_element(By.NAME, "codEndereco")).options)>= 2)
        select_endereco = Select(driver.find_element(By.NAME, "codEndereco"))
        select_endereco.select_by_index(1)
        
        send_keys(driver, (By.NAME, "txtDataVencimento"), data_vencimento_liquido)

        select_option(driver, (By.NAME, "codigoReceitaDetalhe"), option_value="409")
        
        # Buscar o valor liquido e marca
        valor_liquido= formatar_moeda_br(str(servidor["TOTAL_LIQUIDO"]))
        
        campo= driver.find_element(By.XPATH,f'//input[@data-valor="{valor_liquido}"]')
        campo.click()

        campo= driver.find_element(By.NAME, "txtValorOperacao_0")
        campo.click()
        campo.send_keys(Keys.CONTROL, "A")
        campo.send_keys(Keys.BACKSPACE)
        
        campo.send_keys(valor_liquido)

        click(driver, (By.NAME, "txtHistorico"))
        send_keys(driver, (By.NAME, "txtHistorico"), servidor['Histórico'])

        pdf_anterior = set(PASTA_DOWNLOAD.glob("*.pdf"))

        click(driver, (By.XPATH, "//input[@value='Continuar']"))
        sleep(2)
        click(driver, (By.ID, "btn"))
        
        try:
            pdf_novo= esperar_pdf(pdf_anterior)
            renomear_pdf(pdf_novo, "DARE_LIQUIDO.pdf", pasta_destino)

        finally:
            driver.switch_to.default_content()
            driver.switch_to.frame("principal")
            click(driver, (By.XPATH, "//input[@value='Voltar']"))

    except Exception as e:
        raise ErroAoGerarDareLiquido(f"Erro ao gerar DARE Liquido do processo {servidor['PROCESSO']}: {e}")

def gerar_dares_eco (driver, data_vencimento, tipo_dare, valor, servidor, pasta_destino):

    try:
        # Guardar a janela principal
        janela_principal= driver.current_window_handle
        
        # Manter a receita aberta
        garantir_receita_aberta(driver)
        sleep(2)

        driver.switch_to.default_content()
        
        if tipo_dare == "TOTAL_PREV":

            clicar_xpath_js(driver,'//span[contains(text(),"413 - RESTITUIÇÃO")]')
            clicar_xpath_js(driver, '//span[contains(text(),"413 - RESTITUIÇÃO")]/ancestor::li[1]//*[contains(text(),"40 - Instantâneo")]')

        if tipo_dare == "TOTAL_13º":
            
            clicar_xpath_js(driver, '//span[contains(text(),"1210 - IMPOSTO DE RENDA")]')
            clicar_xpath_js(driver, '//span[contains(text(),"404 - IRRF")]')
            clicar_xpath_js(driver, '//span[contains(text(),"404 - IRRF")]/ancestor::li[1]//span[contains(text(),"40 - Instantâneo")]') 

        if tipo_dare == "Total_Outros":
            
            clicar_xpath_js(driver, '//span[contains(text(),"1589 - RESTITUIÇÃO")]')
            clicar_xpath_js(driver, '//span[contains(text(),"625 - RESTITUIÇÃO")]')
            clicar_xpath_js(driver, '//span[contains(text(),"625 - RESTITUIÇÃO")]/ancestor::li[1]//span[contains(text(),"40 - Instantâneo")]')

        click(driver, (By.XPATH, '//*[text()="Continue"]'),delay=2)

        # Caso for daro 13º ou Outros preenche esse campo
        if tipo_dare == "TOTAL_13º" or tipo_dare == "Total_Outros":
            send_keys(driver,(By.ID, "frmEmissao:acInfoDocumento:txtNumeroDocumentoOrigem"),str(servidor["PROCESSO"]))

        # Preencher a data
        click(driver, (By.NAME, "frmEmissao:acInfoDocumento:cbMes_editableInput"),delay=0.5)
        data= servidor['MÊS']
        mes= f"{data.month:02d}"
        ano= str(data.year)

        meses_extenso={
            "01": "Janeiro", "02": "Fevereiro", "03": "Março",
            "04": "Abril", "05": "Maio", "06": "Junho",
            "07": "Julho", "08": "Agosto", "09": "Setembro",
            "10": "Outubro", "11": "Novembro", "12": "Dezembro"
        }
        mes_texto=meses_extenso[mes]

        click(driver, (By.NAME, "frmEmissao:acInfoDocumento:cbMes_editableInput"), delay=0.5)
        xpath_mes = f"//li[contains(@class, 'ui-selectonemenu-item') and normalize-space(.)='{mes_texto}']"

        opcao_mes = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, xpath_mes)))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", opcao_mes)
        driver.execute_script("arguments[0].click();", opcao_mes)

        # Preencher ANO
        send_keys(driver, (By.NAME, "frmEmissao:acInfoDocumento:txtAno_editableInput"),ano)
        
        # Preencher datas (data vencimento e data pagamento)
        data_ven= find(driver, (By.ID, "frmEmissao:acInfoDocumento:cdDataVencimento_input"))
        driver.execute_script("arguments[0].removeAttribute('readonly')",data_ven)
        data_ven.send_keys(data_vencimento)

        data_ven= find(driver, (By.ID, "frmEmissao:acInfoDocumento:cdDataPagamento_input"))
        driver.execute_script("arguments[0].removeAttribute('readonly')",data_ven)
        data_ven.send_keys(data_vencimento)


        # Preencher o valor e o Hisórico 
        
        send_keys(driver,(By.ID, "frmEmissao:acInfoDocumento:txtValorOriginal"), formatar_valor_dare(valor), check_value=False)

        if tipo_dare == "TOTAL_PREV":
            send_keys(driver,(By.ID, "frmEmissao:acInfoDocumento:txtInformacoesComplementares"),servidor["HistóricoINSS"], check_value=False)

        if tipo_dare == "TOTAL_13º":
            send_keys(driver,(By.ID, "frmEmissao:acInfoDocumento:txtInformacoesComplementares"),servidor["HistóricoIRRF"], check_value=False)

        if tipo_dare == "Total_Outros":
            send_keys(driver,(By.ID, "frmEmissao:acInfoDocumento:txtInformacoesComplementares"),servidor["HistóricoOutros"], check_value=False)
        
        # Baixar o PDF
        janela_antes=set(driver.window_handles) # Guarda todas as janelas abertas
        click(driver,(By.ID, "frmEmissao:btnGerarBaixo")) 
        WebDriverWait(driver, 10).until(lambda d: len(set(d.window_handles)-janela_antes) > 0) # Espera surgir a Janela nova
        janela_pdf=list(set(driver.window_handles)- janela_antes)[0] # Descobre qual janela foi aberta
        driver.switch_to.window(janela_pdf) # Muda pra janela do PDF
        
        driver.switch_to.frame(driver.find_element(By.TAG_NAME, "iframe"))

        pdf_anterior=set(PASTA_DOWNLOAD.glob("*.pdf")) # Guarda os PDFs existente 

        click(driver, (By.ID,"open-button")) # baixa realmente o PDF
        sleep(5)

        # Renomear o PDF
        try:
            pdf_novo= esperar_pdf(pdf_anterior) # Pega o último pdf baixado
            renomear_pdf(pdf_novo, f'VALOR_{tipo_dare}.pdf', pasta_destino) # Renomeia o PDF
            
        finally:
            driver.switch_to.default_content() # Volta pro HTML principal
            for janela in driver.window_handles: # Fecha todas janelas que abriram para baixar o PDF 
                if janela != janela_principal:  # So não fecha a principal
                    driver.switch_to.window(janela)
                    driver.close()
            driver.switch_to.window(janela_principal)

        # Clica para gerar o dare novamente para ir para o próximo
        click(driver, (By.XPATH, '//*[text()="Novo DARE"]'),delay=2)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH,'//*[contains(text(),"Selecione a Apuração da Receita")]')))
        
    except Exception as e:
        raise ErroGerarDaresEconomia(f"Erro ao gerar DARE {tipo_dare} do processo {servidor['PROCESSO']}: {e}")



def enviar_dare_sei(processo, pdf, competencia):
    """
        Envia o PDF final dos DAREs para um processo no SEI

        processo -> numero processo SEI
        pdf -> caminho completo do PDF que será enviado
    """
    # Token da API
    token= os.getenv("TOKEN_LEO")

    request_session= requests.Session()
    request_session.headers.update({
        "Content-Type": "application/json",
        "Authorization": token
    })

    # Informações padrões SEI
    idUnidade= "05733" # Cógido GEROF
    tipo= "R" # Documento recebido/externo
    idSerie= "1100" # Tipo DARE dentro do SEI

    # Processo
    # idProcedimento= "202600006080770"
    idProcedimento= str(processo)
    
    # PDF e caminnho
    caminhoArquivo= Path(pdf)
    nomeArquivo= f"DARE - {competencia}.pdf"
    nomeArvore= f"DARE - {competencia}"

    if not caminhoArquivo.exists():
        return{
            "status": "error",
            "processo": processo,
            "arquivo": str(caminhoArquivo),
            "message": f"Arquivo não encontrado: {caminhoArquivo}"
        }

 
    with open(caminhoArquivo, "rb") as arquivo:
        file_content= arquivo.read()
        base64_string= base64.b64encode(file_content).decode("utf-8")

    # Payload para enviar as informações via API
    payload={

        "IdUnidade": idUnidade,
        "Documento":{
            "Tipo": tipo,
            "IdProcedimento": idProcedimento,
            "IdSerie": idSerie,
            "NomeArvore": nomeArvore,
            "Data": datetime.now().strftime("%d/%m/%Y"),
            "Descricao": "DARE inserido automaticamente via API",
            "NivelAcesso": 0,
            "IdHipoteseLegal": "",
            "Remetente":{
                "Nome": "PSGDP"
            },
            "NomeArquivo": nomeArquivo,
            "Conteudo": base64_string
        }
    }

    # Enviar para API
    response= request_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

    if response.status_code != 200:
        return{
            "status": "error",
            "processo": processo, 
            "arquivo": nomeArquivo,
            "message":(
                f"Erro API SEI {response.status_code}: "
                f"{response.text}"
            )
        }

    return{
        "status": "success",
        "processo": processo,
        "arquivo": nomeArquivo,
        "message": "DARE enviado para o SEI com sucesso."
    }