# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import re

# Imports de terceiros

# Imports locais
from app.utils.selenium_utils import *
from app.utils.sei_utils import *
from app.utils.formatacoes_utils import formatar_cpf

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def consultar_sei(query: str) -> None:
    """
    Executa as consultas no Sistema Eletrônico de Informações (SEI).
    """

    # Inicia o navegador e realiza o login
    driver = iniciar_chrome()
    realizar_login(driver)
    verificar_por_aviso(driver)
    
    # Realiza consultas em várias unidades
    resultados = []
    # for unidade in ["SEDUC/SEAD-CORSET-20563"]:#["SEDUC/CORREG-15831", "SEDUC/CORSET-16095", "SEDUC/SEAD-CORSET-20563", "SEDUC/SIND1-20564", "SEDUC/SIND2-20565", "SEDUC/PAD1-20566", "SEDUC/PAD2-20567", "SEDUC/PAD3-20568"]:
    for unidade in ["SEDUC/CORREG-15831", "SEDUC/CORSET-16095", "SEDUC/SEAD-CORSET-20563", "SEDUC/SIND1-20564", "SEDUC/SIND2-20565", "SEDUC/PAD1-20566", "SEDUC/PAD2-20567", "SEDUC/PAD3-20568"]:

        # Realiza a consulta
        click(driver, (By.XPATH, '//*[@title="Pesquisa Rápida"]'))
        send_keys(driver, (By.NAME, 'q'), f'"{query}"')
        send_keys(driver, (By.NAME, 'txtUnidade'), unidade, check_value=False)
        while not driver.find_elements(By.ID, 'divInfraAjaxtxtUnidade'):
            time.sleep(0.5)
        click(driver, (By.ID, 'divInfraAjaxtxtUnidade'))
        click(driver, (By.ID, 'sbmPesquisar'))
        
        # Coleta os resultados da consulta
        registros_unidade = []
        while driver.find_elements(By.CLASS_NAME, 'pesquisaResultado'):

            # Coleta os resultados da página
            registros_page = extrair_dados_pagina_pesquisa(driver)
            registros_unidade.extend(registros_page)
            
            # Verifica se há mais páginas de resultados
            if not driver.find_elements(By.XPATH, '//*[text()="Próxima"]'):
                break
            
            click(driver, (By.XPATH, '//*[text()="Próxima"]'))
        
        # Verifica se abriu o processo diretamente
        if not registros_unidade and driver.find_elements(By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'):
            
            # Extrai os dados do processo aberto diretamente
            registro_page = extrair_dados_pagina_processo(driver)
            registros_unidade.extend(registro_page)
                        
        # Organiza os resultados em HTML
        html, numero_resultados = gerar_html(registros_unidade)
        
        # Adiciona ao resultado final
        resultados.append({"unidade": unidade, "html": html, "numero_resultados": numero_resultados })

    return resultados

def extrair_dados_pagina_processo(driver):
    """Extrai os dados de um processo aberto diretamente. Ocorre quando um único resultado é retornado."""
    
    # Muda para o frame do conteúdo para extrair informações
    switch_to_frame(driver, (By.ID, 'ifrArvore'))
    processo_element = driver.find_element(By.XPATH, '/html/body/div[1]/div/a[2]/span')
    processo = processo_element.text
    processo_id = re.search(r'\d+', processo_element.get_attribute("id")).group()

    # Pega o nome e ID do documento aberto
    documento_element = driver.find_element(By.CLASS_NAME, 'infraArvoreNoSelecionado')
    nome_documento = documento_element.text
    numero_documento = re.search(r'\((\d+)\)', documento_element.text).group(1)
    documento_id = re.search(r'\d+', documento_element.get_attribute("id")).group()
    
    # Retorna para o frame padrão
    driver.switch_to.default_content()
    
    # Cria um registro manualmente
    registro_page = {
        "processo": {
            "numero": processo,
            "id": processo_id,
            "link": f"http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento={processo_id}"
        },
        "documento": {
            "nome": nome_documento,
            "numero": numero_documento,
            "id": documento_id,
            "link": f"http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento={processo_id}&id_documento={documento_id}"
        }
    }
    
    # Retorna o registro
    return [registro_page]


def extrair_dados_pagina_pesquisa(driver):
        
    # Buscar a tabela de resultados
    tabela = driver.find_element(By.CLASS_NAME, 'pesquisaResultado')
        
    # Encontrar todos os registros (cada registro tem 3 linhas: título, snippet, metadados)
    registros = []
    linhas_titulo = tabela.find_elements(By.CLASS_NAME, "pesquisaTituloRegistro")
    for i in range(0, len(linhas_titulo)):
        
        # Pega o número do processo
        processo_element = linhas_titulo[i].find_elements(By.CLASS_NAME, "protocoloNormal")[0]
        processo = processo_element.text
        processo_id = re.search(r'\d+', processo_element.get_attribute("href")).group()

        # Pega o número do documento
        documento_element = linhas_titulo[i].find_element(By.XPATH, ".//*[contains(@class, 'pesquisaTituloDireita')]/a")
        nome_documento = linhas_titulo[i].find_elements(By.CLASS_NAME, "protocoloNormal")[1].text
        numero_documento = documento_element.text
        documento_id = re.search(r'\d+', documento_element.get_attribute("href")).group()
        
        # Cria um registro manualmente
        registro = {
            "processo": {
                "numero": processo,
                "id": processo_id,
                "link": f"http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento={processo_id}"
            },
            "documento": {
                "nome": nome_documento,
                "numero": numero_documento,
                "id": documento_id,
                "link": f"http://sei.go.gov.br/sei/controlador.php?acao=procedimento_trabalhar&id_procedimento={processo_id}&id_documento={documento_id}"
            }
        }
        
        # Adiciona o registro à lista
        registros.append(registro)
        
    return registros


def gerar_html(registros):
    """Gerar HTML com estilo semelhante à página original"""
    
    if len(registros) == 0:
        return "<p>Nenhum registro encontrado.</p>", 0
    
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resultados da Pesquisa</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        
        .pesquisaResultado {{
            width: 100%;
            border-collapse: collapse;
            background-color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        .pesquisaTituloRegistro {{
            background-color: #f0f0f0;
            border-top: 1px solid #ddd;
            border-bottom: 1px solid #ddd;
        }}
        
        .pesquisaTituloEsquerda {{
            padding: 8px;
            text-align: left;
            vertical-align: middle;
        }}
        
        .pesquisaTituloDireita {{
            padding: 8px;
            text-align: right;
            vertical-align: middle;
        }}
        
        .pesquisaSnippet {{
            padding: 8px;
            background-color: white;
            border-bottom: 1px solid #eee;
        }}
        
        .pesquisaMetatag {{
            padding: 8px;
            background-color: #f9f9f9;
            border-bottom: 1px solid #ddd;
        }}
        
        .arvore {{
            vertical-align: middle;
            margin-right: 5px;
        }}
        
        .protocoloNormal {{
            color: #0066cc;
            text-decoration: none;
        }}
        
        .protocoloNormal:hover {{
            text-decoration: underline;
        }}
        
        .ancoraSigla {{
            color: #0066cc;
            text-decoration: none;
        }}
        
        .ancoraSigla:hover {{
            text-decoration: underline;
        }}
        
        b {{
            font-weight: bold;
        }}
        
        td {{
            font-size: 14px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        h1 {{
            color: #333;
            margin-bottom: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <table border="0" class="pesquisaResultado">
            <tbody>"""
    for registro in registros:
        html += f"""
                        <tr class="pesquisaTituloRegistro">
                            <td colspan="2" class="pesquisaTituloEsquerda">
                                <a href="https://sei.go.gov.br/sei/svg/arvore.svg?25" target="_blank" class="arvore">
                                    <img border="0" src="https://sei.go.gov.br/sei/svg/arvore.svg?25" alt="" title="" class="arvore">
                                </a>
                                <span>{registro['documento']['nome']} {registro['processo']['numero']}</span>
                            </td>
                            <td class="pesquisaTituloDireita">
                                <a target="_blank" class="protocoloNormal" href="{registro['documento']['link']}" title="">
                                    {registro['documento']['numero']}
                                </a>
                            </td>
                        </tr>
                """
    html += f"""
                    </tbody>
                </table>
            </div>
        </body>
        </html>"""
    
    return html, len(registros)