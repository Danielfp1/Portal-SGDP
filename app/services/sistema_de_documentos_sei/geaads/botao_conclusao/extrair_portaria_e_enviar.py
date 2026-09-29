import re
import os
import logging
import base64
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from app.utils.selenium_utils import switch_to_frame
from app.utils.sei_utils import click, send_keys, clear, buscar_processo, verificar_por_aviso, trocar_unidade, select_option
import time
from datetime import datetime
from app.config.socketio import socketio
from app.utils.exceptions import ErroRealizarLoginSei
from app.utils.selenium_utils import click_on_invisible_element
import shutil
import unicodedata
from app.config.requests import requests_session
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from app.services.sistema_de_documentos_sei.geaads.sub_execs.exportar_doc_sei import abrir_arvore, _clicar_evento_na_arvore

UNIT_SIGLA = 'SEDUC/GEAADS-16003'

def trocar_unidades(driver, sigla_unidade):
    """
    Troca a unidade do SEI de forma resiliente, ignorando o elemento duplicado oculto.
    """
    try:
        driver.switch_to.default_content()
        
        # 1. Busca TODOS os elementos com id="lnkInfraUnidade" (mobile e desktop)
        elementos = driver.find_elements(By.ID, "lnkInfraUnidade")
        if not elementos:
            logging.warning("Nenhum elemento lnkInfraUnidade encontrado.")
            return False

        # 2. Encontra o primeiro elemento que está visível na tela
        elem_visivel = None
        for elem in elementos:
            if elem.is_displayed():
                elem_visivel = elem
                break
        
        # Se nenhum estiver marcado como visível pelo Selenium, pega o último (versão desktop)
        if not elem_visivel:
            elem_visivel = elementos[-1]

        # 3. Se a unidade atual já for a desejada, não faz nada
        if sigla_unidade.upper() in elem_visivel.text.upper():
            logging.info(f"Já está na unidade desejada: {sigla_unidade}")
            return True

        # 4. Força o clique no elemento correto via JavaScript (imune a sobreposição/invisibilidade)
        driver.execute_script("arguments[0].click();", elem_visivel)
        
        time.sleep(1)
        return True

    except Exception as e:
        logging.error(f"Erro ao trocar unidade no SEI para {sigla_unidade}: {e}")
        raise e

def extrair_portarias_e_enviar(dados_vinculo, driver=None, download_dir=None, diretorios=None):
    vinculo_id = dados_vinculo.get("vinculo_id")
    processo_gerado = dados_vinculo.get("processo_api")
    nome_servidor = dados_vinculo.get("nome")
    cargo = dados_vinculo.get("cargo_nome")
    status = dados_vinculo.get("status")
    numero_portaria = dados_vinculo.get("numero_portaria")

    response = requests_session.post(
        f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/buscar_evento_portaria_processo_geaads",
        json={"processo_gerado": processo_gerado}
    )

    if response.status_code != 200:
        raise Exception({"status": "error", "message": "Erro ao buscar lista"})
    evento_portaria = response.json().get("data", [])

    try:
        trocar_unidades(driver, UNIT_SIGLA)

        if not buscar_processo(driver, processo_gerado, exception=False):
            raise Exception(f'Processo {processo_gerado} não encontrado no SEI.')

        abrir_arvore(driver)

        # =====================================================================
        # === 1. Buscar e exportar PORTARIA
        # =====================================================================
        
        # Inicia variáveis para não quebrar o return final
        diretorios = diretorios or {}
        dir_gabinete = diretorios.get("dir_gabinete")
        dir_leya = diretorios.get("dir_leya")
        if dir_gabinete:
            dir_gabinete = dir_gabinete.strip('"').strip("'").strip()
        if dir_leya:
            dir_leya = dir_leya.strip('"').strip("'").strip()
        caminho_portaria_gabinete = dir_gabinete
        caminho_portaria_leya = dir_leya

        if evento_portaria:

            # Extração via API e Selenium
            _clicar_evento_na_arvore(driver, evento_portaria)
            
            # =====================================================================
            # EXPORTAÇÃO
            # =====================================================================
            if status == "enviar_pasta_z":
                
                # Supondo que a portaria SEMPRE seja gerada via sistema (impressão normal)
                # Fazemos o download apenas para o primeiro diretório
                resultado_portaria = _exportar_pdf_documento(driver, download_dir, tipo_documento="portaria")

                ano_atual = str(datetime.now().year)
                
                if resultado_portaria:
                    logging.info(f"Portaria exportada para Gabinete: {resultado_portaria}")

                    # ---------------------------------------------------------
                    # Copiar o arquivo baixado para o segundo diretório
                    # ---------------------------------------------------------
                    try:
                        # 1. Função para remover caracteres proibidos pelo Windows
                        def sanitizar_nome(texto):
                            if not texto:
                                return ""
                            # Substitui caracteres inválidos por traço
                            texto_limpo = re.sub(r'[\\/*?:"<>|]', "-", str(texto))
                            # Remove quebras de linha e espaços extras
                            return re.sub(r'\s+', ' ', texto_limpo).strip()

                        # 2. Limpa as variáveis antes de usar
                        safe_numero = sanitizar_nome(numero_portaria)
                        safe_nome = sanitizar_nome(nome_servidor)
                        safe_cargo = sanitizar_nome(cargo)
                        
                        # Cria o nome final seguro
                        nome_arquivo_leya = f"PORTARIA {safe_numero}-{ano_atual}-{evento_portaria} Homologar {safe_nome}.pdf"

                        nome_arquivo_gabinete = f"PORTARIA {safe_numero}-{ano_atual}-{evento_portaria} Homologar {safe_nome} pela confirmação no cargo de {safe_cargo}, do Quadro do Magistério da SEDUC.pdf"

                        # 3. Garante que as pastas base existem
                        if caminho_portaria_leya:
                            os.makedirs(caminho_portaria_leya, exist_ok=True)
                            destino_leya = os.path.abspath(os.path.join(caminho_portaria_leya, nome_arquivo_leya))
                            if os.name == 'nt' and not destino_leya.startswith('\\\\?\\'):
                                destino_leya = '\\\\?\\' + destino_leya
                            shutil.copy2(resultado_portaria, destino_leya)
                            logging.info(f"Portaria copiada para Leya: {destino_leya}")

                        if caminho_portaria_gabinete:
                            os.makedirs(caminho_portaria_gabinete, exist_ok=True)
                            destino_gabinete = os.path.abspath(os.path.join(caminho_portaria_gabinete, nome_arquivo_gabinete))
                            if os.name == 'nt' and not destino_gabinete.startswith('\\\\?\\'):
                                destino_gabinete = '\\\\?\\' + destino_gabinete
                            shutil.copy2(resultado_portaria, destino_gabinete)
                            logging.info(f"Portaria copiada para Gabinete: {destino_gabinete}")

                        # if caminho_portaria_leya:
                        #     os.makedirs(caminho_portaria_leya, exist_ok=True)
                            
                        # if caminho_portaria_gabinete:
                        #     os.makedirs(caminho_portaria_gabinete, exist_ok=True)

                        # # --- Cópia para o diretório Leya ---
                        # destino_leya = f"\\\\?\\{os.path.join(caminho_portaria_leya, nome_arquivo_leya)}"
                        # shutil.copy2(resultado_portaria, destino_leya)
                        # logging.info(f"Portaria copiada para Leya: {destino_leya}")
                        
                        # # --- Cópia para o diretório Gabinete ---
                        # destino_gabinete = f"\\\\?\\{os.path.join(caminho_portaria_gabinete, nome_arquivo_gabinete)}"
                        # shutil.copy2(resultado_portaria, destino_gabinete)
                        # logging.info(f"Portaria copiada para Gabinete: {destino_gabinete}")

                        # --- Deleção do arquivo original (resultado_portaria) e Limpeza Geral ---
                        try:
                            # 1. Deleta o arquivo que usamos especificamente
                            if os.path.exists(resultado_portaria):
                                os.remove(resultado_portaria)
                                logging.info(f"Arquivo original deletado com sucesso: {resultado_portaria}")
                                
                            # 2. NOVA LÓGICA: Varre o diretório temporário para apagar downloads órfãos do SEI
                            if download_dir and os.path.exists(download_dir):
                                for arquivo_orfao in os.listdir(download_dir):
                                    if arquivo_orfao.endswith(".pdf") or arquivo_orfao.endswith(".crdownload"):
                                        caminho_orfao = os.path.join(download_dir, arquivo_orfao)
                                        try:
                                            os.remove(caminho_orfao)
                                            logging.info(f"Arquivo residual deletado: {caminho_orfao}")
                                        except Exception as e:
                                            logging.warning(f"Não foi possível deletar arquivo residual {caminho_orfao}: {e}")
                                            
                        except OSError as e:
                            logging.error(f"Erro ao limpar o diretório temporário: {e}")

                        # Log no banco
                        requests_session.post(
                            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/atualizar_status_processos",
                            json={
                                "vinculo_id": vinculo_id,
                                "novo_status": "concluido"
                            }
                        )

                        # Adicionar referência
                        requests_session.post(
                            f"{os.getenv('API_BASE_URL')}/api/sistema_de_documentos_sei/inserir_referencia_conclusao",
                            json={
                                "vinculo_id": vinculo_id
                            }
                        )
                        
                    except Exception as copy_err:
                        logging.error(f"Erro ao copiar portaria para a pasta Leya/Gabinete: {copy_err}")
                        # Caso a cópia falhe, levanta o erro para não marcar como concluído incorretamente
                        raise Exception(f"Erro na cópia do PDF: {copy_err}")
                else:
                    logging.warning("Falha ao exportar Portaria na pasta Gabinete")
            else:
                resultado_posse = "Status não processável"

        else:
            logging.warning("Evento de Portaria não encontrado ou vazio")

    except Exception as e:
        logging.error(f"Erro no extrair_documentos_sei: {e}")
        return {"status": "error", "message": str(e)}

    return {"status": "success", "message": "Processamento concluído"}

def _exportar_pdf_documento(driver, caminho_pdf=None, tipo_documento="documento"):
    """
    Extrai o link do 'Imprimir Web' e utiliza o Chrome DevTools Protocol (CDP)
    para capturar o PDF, garantindo o retorno à interface principal do SEI ao final.
    """
    # Guarda a URL da interface principal do SEI antes de mudar de página
    url_base_sei = driver.current_url

    try:
        os.makedirs(caminho_pdf, exist_ok=True)
        
        # 1. Muda para o iframe do conteúdo principal
        driver.switch_to.default_content()
        parent_iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="ifrConteudoVisualizacao"]'))
        )
        driver.switch_to.frame(parent_iframe)
        
        # 2. Localiza o botão "Imprimir Web" e extrai o link
        wait = WebDriverWait(driver, 10)
        btn_pdf = wait.until(
            EC.presence_of_element_located((By.XPATH, '//*[@title="Imprimir Web"]/parent::a | //*[@alt="Imprimir Web"]/parent::a | //a[contains(@onclick, "Imprimir")]'))
        )
        
        link_imprimir = btn_pdf.get_attribute("href")
        
        if not link_imprimir:
            onclick_text = btn_pdf.get_attribute("onclick") or ""
            if "controlador.php?" in onclick_text:
                start_idx = onclick_text.find("controlador.php?")
                end_idx = onclick_text.find("'", start_idx)
                if end_idx == -1: end_idx = onclick_text.find('"', start_idx)
                base_url = driver.current_url.split("/sei/")[0] + "/sei/"
                link_imprimir = base_url + onclick_text[start_idx:end_idx]

        if not link_imprimir:
            raise Exception("Não foi possível extrair o link de impressão do SEI.")

        # 3. Anula o popup de impressão nativo
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": "window.print = function() { console.log('Impressão nativa anulada.'); };"
        })
        
        # Navega para a página de impressão
        driver.get(link_imprimir)
        
        # Aguarda carregamento completo
        WebDriverWait(driver, 15).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, 'body'))
        )
        time.sleep(0.5)
        
        # 4. Gera o PDF via CDP
        pdf_options = {
            'landscape': False,
            'displayHeaderFooter': False,
            'printBackground': True,
            'preferCSSPageSize': True,
        }
        
        try:
            driver.execute_cdp_cmd("Emulation.setEmulatedMedia", {"media": "print"})
        except Exception:
            pass

        result = driver.execute_cdp_cmd("Page.printToPDF", pdf_options)
        
        if not result or 'data' not in result:
            raise Exception("O CDP Page.printToPDF retornou dados vazios.")

        pdf_bytes = base64.b64decode(result['data'])
        nome_destino = f"{tipo_documento}.pdf"
        caminho_destino = os.path.join(caminho_pdf, nome_destino)
        
        with open(caminho_destino, "wb") as f:
            f.write(pdf_bytes)
            
        logging.info(f"PDF salvo com sucesso via CDP em: {caminho_destino}")
        
        return caminho_destino
            
    except Exception as e:
        logging.error(f"Erro ao exportar PDF via CDP ({tipo_documento}): {str(e)}")
        return None

    finally:
        try:
            # Força saída de qualquer iframe interno
            driver.switch_to.default_content()
            driver.get(url_base_sei)
            
            # Aguarda a página carregar completamente
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            time.sleep(0.5)
        except Exception as err_retorno:
            logging.warning(f"Aviso ao retornar para a página principal do SEI: {err_retorno}")