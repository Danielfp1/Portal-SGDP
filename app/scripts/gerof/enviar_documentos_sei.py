
# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================
import sys, os
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) 
import base64
import pandas as pd
from pathlib import Path
import requests

from time import sleep
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from app.utils.selenium_utils import click, send_keys, select_option, WebDriverWait, iniciar_chrome, switch_to_frame
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.sei_API_utils import requisicao_incluir_anexo
# from app.config.requests import requests_session

def salvar_rascunho_pdf(driver, caminho):

    caminho_pdf= Path(caminho)
    caminho_pdf.parent.mkdir(parents= True, exist_ok=True)

    aba_original= driver.current_window_handle

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Pegar o HTML do frame principal
    html_tela= driver.execute_script("return document.documentElement.outerHTML;")
    url_base= driver.execute_script("return document.baseURI;")

    # sai do frame antes de trocar de aba
    driver.switch_to.default_content()

    # troca a aba
    driver.switch_to.new_window("tab")

    try:
        driver.get("about:blank")

        # coloca o conteuodo do frame na nova aba
        driver.execute_script("""
            document.open();
            document.write(arguments[0]);
            document.close();    
        """, html_tela)

        # adiciona a URL base 
        driver.execute_script("""
            let base= document.querySelector("base");

            if(!base){
                base= document.createElement("base");
                document.head.prepend(base);
            }

            base.href= arguments[0]
        """, url_base)

        # Ajusta a tela para baixar o PDF
        driver.execute_script("""
            const estilo= document.createElement("style");

            estilo.innerHTML= `
                @page{
                    size: A4 portrait;
                    margin: 10mm;
                }

                html,
                body{
                    width: 100% !important;
                    height: auto !important;
                    margin: 0 !important;
                    padding: 0 !important;
                    overflow: visible !important;
                }

                input[type="button"],
                input[type="submit"],
                button{
                    display: none !important;
                }
                table{
                    max-width: 100% !important;
                }
            `;
            document.head.appendChild(estilo);
        """)

        driver.execute_script("""
            document.querySelectorAll('input, button').forEach(elemento => {
                const texto = elemento.value || elemento.textContent;

                if (texto && texto.trim().toLowerCase() === "voltar") {
                    elemento.remove();
                }
            });
        """)

        # Aguarda a aba carregar
        WebDriverWait(driver, 15).until(lambda navegador: navegador.execute_script("return document.readyState") == "complete")

        # Gera o PDF
        resultado= driver.execute_cdp_cmd(
            "Page.printToPDF",
            {
                "printBackground": True,
                "displayHeaderFooter": False,
                "landscape": False,
                "paperWidth": 8.27,
                "paperHeight": 11.69,
                "marginTop": 0.3,
                "marginBottom": 0.3,
                "marginLeft": 0.3,
                "marginRight": 0.3,
                "scale": 0.9
            }
        )

        pdf_bytes= base64.b64decode(resultado["data"])
        with open(caminho_pdf, "wb") as arquivo:
            arquivo.write(pdf_bytes)

        print(f"PDF salvo em: {caminho_pdf}")

    finally:    
        driver.close()
        driver.switch_to.window(aba_original)
        driver.switch_to.default_content()                    


#####################################
# FUNÇÕES GERAIS 
#####################################

def buscar_rascunhos_processos(driver, processo):

    # Lista para armazenar os rascunhos encontrados
    rascunhos= []

    # XPath da tabela de resultados e das linhas da tabela
    xpath_tabela= '//form[@name="Navegacao"]//table'
    xpath_linhas=(
        f'//form[@name="Navegacao"]'
        f'//table'
        f'//tr[td[normalize-space(.)="{processo}"]]'
    )

    # Aguarda a tabela de resultado existir
    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.XPATH, xpath_tabela)))

    # FORMA DE RESOLVER O PROBLEMA QUE ENCONTREI
    WebDriverWait(driver, 20).until(lambda navegador: len(navegador.find_elements(By.XPATH, '//form[@name="Navegacao"]//table//tr')) > 1)

    # Busca as linhas diretamente no driver do navegador
    linhas_processo= driver.find_elements(By.XPATH, xpath_linhas)
    print(f"LINHAS ENCONTRADAS PARA PROCESSO {processo}:", len(linhas_processo))

    for linha in linhas_processo:
        colunas= linha.find_elements(By.TAG_NAME, "td")

        if len(colunas) < 8:
            continue

        num_rascunho = colunas[4].text.strip()
        beneficiario = colunas[5].text.strip()
        num_processo = colunas[6].text.strip()
        valor = colunas[7].text.strip()

        rascunhos.append({
            "Processo": num_processo,
            "Beneficiario": beneficiario,
            "Rascunho": num_rascunho,
            "Valor": valor,
            "Baixado": False
        })

    return rascunhos      


def baixar_rascunho(driver, rascunho):

    # Pega o número do rascunho recebido
    num_rascunho= str(rascunho["Rascunho"]).strip()
    print(f"Baixando rascunho: {num_rascunho}")

    rascunho_encontrado= (
        f'//tr[td[normalize-space()={num_rascunho}]]'
        f'//input[@type="radio"]'
    )

    # Escolhe e abre o rascunho escolhido
    click(driver, (By.XPATH, rascunho_encontrado))
    click(driver, (By.XPATH, "//input[@value='Continuar']"))

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Gerar o PDF
    caminho_pdf= rf"Z:\SPF\GOF\Automações Gerof\ControleEnviarRascop\rascunhos baixados\{num_rascunho}.pdf"
    salvar_rascunho_pdf(driver, caminho_pdf)

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    click(driver, (By.XPATH, "//input[@value='Voltar']"))


def enviar_rascunho_sei(rascunho):

    # Pega o token da .env e cria o request session
    token= os.getenv("TOKEN_LEO")
    request_session= requests.Session()
    request_session.headers.update({
        "Content-Type": "application/json",
        "Authorization": token
    })

    # Códigos padrões
    idUnidade= "05733" # Id gerof SEI
    tipo= "R"
    idSerie= "12080" # Código rascunho de OP
    idProcedimento= "202600006080770"  # str(rascunho["Processo"]).strip()

    # Nomes
    nome_rascunho= str(rascunho["Rascunho"]).strip()
    nomeArvore= nome_rascunho
    nomeArquivo= f"{nome_rascunho}.pdf"

    caminhoArquivo= rf"Z:\SPF\GOF\Automações Gerof\ControleEnviarRascop\rascunhos baixados\{nome_rascunho}.pdf"

    print("PROCESSO:", idProcedimento)
    print("RASCUNHO:", nome_rascunho)
    print("ARQUIVO", caminhoArquivo)

    if not os.path.exists(caminhoArquivo):
        return{
            "status": "error",
            "rascunho": nome_rascunho,
            "message": f"Arquivo não encontrado: {caminhoArquivo}"
        }


    # Transforma o PDF encontrado para base
    with open(caminhoArquivo, "rb") as arquivo:
        file_content= arquivo.read()
        base64_string= base64.b64encode(file_content).decode("utf-8")


    # Json para enviar para a API
    payload= {

        "IdUnidade": idUnidade, 
        "Documento":{
            "Tipo": tipo,
            "IdProcedimento": idProcedimento,
            "IdSerie": idSerie,
            "NomeArvore": nomeArvore,
            "Data": datetime.now().strftime("%d/%m/%Y"),
            "Descricao": "Documento inserido via API",
            "NivelAcesso": 0,
            "IdHipoteseLegal": "",
            "Remetente":{
                "Nome": "PSGDP"
            },
            "NomeArquivo": nomeArquivo,
            "Conteudo": base64_string
        }
    }
    response= request_session.post("https://sgdp.educacao.go.gov.br/api/sei_api/incluir_documento", json=payload)

    # 200 cógido de sucesso da API
    # Caso a API retorne ERRO
    if response.status_code != 200:
        return{
            "status": "error",
            "rascunho": nome_rascunho,
            "processo": idProcedimento,
            "message": (f"Erro API SEI ({response.status_code}): {response.text}")
        }

    # Não retornou erro
    return{
        "status": "success",
        "rascunho": nome_rascunho,
        "processo": idProcedimento,
        "message": "Rascunho enviado com sucesso."
    }