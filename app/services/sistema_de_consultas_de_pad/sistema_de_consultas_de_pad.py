# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time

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
            registros_page = extrair_dados_selenium(driver)
            registros_unidade.extend(registros_page)
            
            # Verifica se há mais páginas de resultados
            if not driver.find_elements(By.XPATH, '//*[text()="Próxima"]'):
                break
            
            click(driver, (By.XPATH, '//*[text()="Próxima"]'))
        
        # Verifica se abriu o processo diretamente
        if not registros_unidade and driver.find_elements(By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'):
            switch_to_frame(driver, (By.ID, 'ifrConteudoVisualizacao'))
            switch_to_frame(driver, (By.ID, 'ifrVisualizacao'))
            registros_unidade = driver.page_source
            driver.switch_to.default_content()
                        
        # Organiza os resultados em HTML
        html, numero_resultados = gerar_html(registros_unidade)
        
        # Adiciona ao resultado final
        resultados.append({"unidade": unidade, "html": html, "numero_resultados": numero_resultados })

    return resultados


def extrair_dados_selenium(driver):
        
    # Buscar a tabela de resultados
    tabela = driver.find_element(By.CLASS_NAME, 'pesquisaResultado')
        
    # Encontrar todos os registros (cada registro tem 3 linhas: título, snippet, metadados)
    registros = []
    linhas_titulo = tabela.find_elements(By.CLASS_NAME, "pesquisaTituloRegistro")
    for i in range(0, len(linhas_titulo)):
        
        # Primeira linha: título
        linha_titulo = linhas_titulo[i]
        titulo_esquerda = linha_titulo.find_element(By.CLASS_NAME, "pesquisaTituloEsquerda")
        titulo_direita = linha_titulo.find_element(By.CLASS_NAME, "pesquisaTituloDireita")
        
        # Extrair ícone
        icone = titulo_esquerda.find_element(By.TAG_NAME, "img")
        src_icone = icone.get_attribute("src")
        alt_icone = icone.get_attribute("alt")
        title_icone = icone.get_attribute("title")
        
        # Extrair links e texto
        links = titulo_esquerda.find_elements(By.TAG_NAME, "a")
        spans = titulo_esquerda.find_elements(By.TAG_NAME, "span")
        tipo_documento = spans[0].text if spans else ""
        
        # Número do documento
        link_numero = links[1] if len(links) > 1 else None
        numero_documento = link_numero.text if link_numero else ""
        href_numero = link_numero.get_attribute("href") if link_numero else ""
        
        # Documento associado
        link_documento = links[2] if len(links) > 2 else None
        documento_associado = link_documento.text if link_documento else ""
        href_documento = link_documento.get_attribute("href") if link_documento else ""
        
        # Número à direita
        numero_direita = titulo_direita.find_element(By.TAG_NAME, "a").text
        href_direita = titulo_direita.find_element(By.TAG_NAME, "a").get_attribute("href")
        
        # Segunda linha: snippet (próxima linha após a linha de título)
        linha_snippet = linha_titulo.find_element(By.XPATH, "following-sibling::tr[1]")
        snippet_texto = linha_snippet.find_element(By.CLASS_NAME, "pesquisaSnippet").text
        
        # Terceira linha: metadados
        linha_metadados = linha_titulo.find_element(By.XPATH, "following-sibling::tr[2]")
        celulas_metadados = linha_metadados.find_elements(By.CLASS_NAME, "pesquisaMetatag")
        
        unidade = celulas_metadados[0].text.replace("Unidade: ", "")
        usuario = celulas_metadados[1].text.replace("Usuário: ", "")
        inclusao = celulas_metadados[2].text.replace("Inclusão: ", "")
        
        # Extrair links de unidade e usuário
        link_unidade = celulas_metadados[0].find_element(By.TAG_NAME, "a")
        link_usuario = celulas_metadados[1].find_element(By.TAG_NAME, "a")
        
        href_unidade = link_unidade.get_attribute("href")
        alt_unidade = link_unidade.get_attribute("alt")
        title_unidade = link_unidade.get_attribute("title")
        
        href_usuario = link_usuario.get_attribute("href")
        alt_usuario = link_usuario.get_attribute("alt")
        title_usuario = link_usuario.get_attribute("title")
        
        # Criar dicionário com os dados
        registro = {
            "icone": {
                "src": src_icone,
                "alt": alt_icone,
                "title": title_icone
            },
            "tipo_documento": tipo_documento,
            "numero_documento": {
                "texto": numero_documento,
                "href": href_numero
            },
            "documento_associado": {
                "texto": documento_associado,
                "href": href_documento
            },
            "numero_direita": {
                "texto": numero_direita,
                "href": href_direita
            },
            "snippet": snippet_texto,
            "unidade": {
                "texto": unidade,
                "href": href_unidade,
                "alt": alt_unidade,
                "title": title_unidade
            },
            "usuario": {
                "texto": usuario,
                "href": href_usuario,
                "alt": alt_usuario,
                "title": title_usuario
            },
            "inclusao": inclusao
        }
        
        registros.append(registro)
        
    return registros


def gerar_html(registros):
    """Gerar HTML com estilo semelhante à página original"""
    
    if type(registros) is str:
        return registros, 1
    
    if len(registros) == 0:
        return "<p>Nenhum registro encontrado.</p>", 0
    
    html = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resultados da Pesquisa</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }
        
        .pesquisaResultado {
            width: 100%;
            border-collapse: collapse;
            background-color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        .pesquisaTituloRegistro {
            background-color: #f0f0f0;
            border-top: 1px solid #ddd;
            border-bottom: 1px solid #ddd;
        }
        
        .pesquisaTituloEsquerda {
            padding: 8px;
            text-align: left;
            vertical-align: middle;
        }
        
        .pesquisaTituloDireita {
            padding: 8px;
            text-align: right;
            vertical-align: middle;
        }
        
        .pesquisaSnippet {
            padding: 8px;
            background-color: white;
            border-bottom: 1px solid #eee;
        }
        
        .pesquisaMetatag {
            padding: 8px;
            background-color: #f9f9f9;
            border-bottom: 1px solid #ddd;
        }
        
        .arvore {
            vertical-align: middle;
            margin-right: 5px;
        }
        
        .protocoloNormal {
            color: #0066cc;
            text-decoration: none;
        }
        
        .protocoloNormal:hover {
            text-decoration: underline;
        }
        
        .ancoraSigla {
            color: #0066cc;
            text-decoration: none;
        }
        
        .ancoraSigla:hover {
            text-decoration: underline;
        }
        
        b {
            font-weight: bold;
        }
        
        td {
            font-size: 14px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        h1 {
            color: #333;
            margin-bottom: 20px;
        }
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
                        <a href="{registro['icone']['src']}" target="_blank" class="arvore">
                            <img border="0" src="{registro['icone']['src']}" alt="{registro['icone']['alt']}" title="{registro['icone']['title']}" class="arvore">
                        </a>
                        <span>{registro['tipo_documento']}</span>
                        <a target="_blank" class="protocoloNormal" href="{registro['numero_documento']['href']}" title="{registro['tipo_documento']}">
                            {registro['numero_documento']['texto']}
                        </a>
                        (<a target="_blank" class="protocoloNormal" href="{registro['documento_associado']['href']}" title="{registro['documento_associado']['texto']}">
                            {registro['documento_associado']['texto']}
                        </a>)
                    </td>
                    <td class="pesquisaTituloDireita">
                        <a target="_blank" class="protocoloNormal" href="{registro['numero_direita']['href']}" title="{registro['documento_associado']['texto']}">
                            {registro['numero_direita']['texto']}
                        </a>
                    </td>
                </tr>
                <tr>
                    <td colspan="3" class="pesquisaSnippet">
                        {registro['snippet']}
                    </td>
                </tr>
                <tr>
                    <td width="33%" class="pesquisaMetatag">
                        <b>Unidade:</b>
                        <a alt="{registro['unidade']['alt']}" title="{registro['unidade']['title']}" class="ancoraSigla" href="{registro['unidade']['href']}">
                            {registro['unidade']['texto']}
                        </a>
                    </td>
                    <td width="33%" class="pesquisaMetatag">
                        <b>Usuário:</b>
                        <a alt="{registro['usuario']['alt']}" title="{registro['usuario']['title']}" class="ancoraSigla" href="{registro['usuario']['href']}">
                            {registro['usuario']['texto']}
                        </a>
                    </td>
                    <td width="33%" class="pesquisaMetatag">
                        <b>Inclusão:</b> {registro['inclusao']}
                    </td>
                </tr>"""
    
    html += """
            </tbody>
        </table>
    </div>
</body>
</html>"""
    
    return html, len(registros)