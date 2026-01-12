import time
import sys
import os
import pandas as pd
import unicodedata
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ==================================================================================================================================================================
# Configuração de Imports
# ==================================================================================================================================================================
try:
    from app.config.db import db
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.sistema_de_progressao_horizontal.DetalhesProgressaoHorizontal import DetalhesProgressaoHorizontal
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, send_keys, switch_to_window, click_on_invisible_element
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.config.db import db
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.sistema_de_progressao_horizontal.DetalhesProgressaoHorizontal import DetalhesProgressaoHorizontal
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Vinculo import Vinculo
    from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, send_keys, switch_to_window, click_on_invisible_element
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet

# ==================================================================================================================================================================
# Funções de Scraping
# ==================================================================================================================================================================

def clean_text(text):
    """
    Limpa e normaliza o texto para evitar problemas de codificação no banco.
    """
    if not text:
        return ""
    # Normaliza caracteres unicode (ex: transforma combinações estranhas em caracteres únicos)
    text = unicodedata.normalize('NFKC', text)
    return text.strip()

def coletar_texto_detalhes(driver):
    """
    Extrai campos específicos, tratando datas fragmentadas em 3 inputs.
    """
    dados_coletados = {}
    
    def get_simple_text(label_part):
        try:
            xpath = f"//td[@class='tdRotulo' and contains(normalize-space(.), '{label_part}')]/following-sibling::td[@class='tdCampo']"
            el = driver.find_element(By.XPATH, xpath)
            return clean_text(el.text)
        except:
            return "N/A"

    def get_date_from_inputs(label_part):
        try:
            xpath_td = f"//td[@class='tdRotulo' and contains(normalize-space(.), '{label_part}')]/following-sibling::td[@class='tdCampo']"
            td_element = driver.find_element(By.XPATH, xpath_td)
            inputs = td_element.find_elements(By.TAG_NAME, "input")
            if len(inputs) >= 3:
                dia = inputs[0].get_attribute("value").strip()
                mes = inputs[1].get_attribute("value").strip()
                ano = inputs[2].get_attribute("value").strip()
                if dia and mes and ano:
                    return f"{dia}/{mes}/{ano}"
            return "Data Incompleta"
        except:
            return "N/A"

    dados_coletados['Data Início'] = get_date_from_inputs("Data de Início")
    dados_coletados['Data Direito'] = get_date_from_inputs("Data Direito Evolução Funcional")
    dados_coletados['Nível'] = get_simple_text("Nível")

    try:
        historico_el = driver.find_element(By.NAME, "historico")
        # Pega o valor cru e limpa
        raw_hist = historico_el.get_attribute("value")
        dados_coletados['Histórico'] = clean_text(raw_hist)
    except:
        dados_coletados['Histórico'] = get_simple_text("Histórico")

    texto_final = (
        f"Data Início: {dados_coletados['Data Início']} | "
        f"Data Direito: {dados_coletados['Data Direito']} | "
        f"Nível: {dados_coletados['Nível']} | "
        f"Histórico: {dados_coletados['Histórico']}"
    )
    
    return texto_final

def buscar_ids_no_rhnet(driver, cpf, vinculo, lista_ids):
    resultados = {}
    try:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        try: click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
        except: pass

        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "CPF"))).clear()
        send_keys(driver, (By.NAME, "CPF"), cpf)
        click(driver, (By.NAME, 'Consultar'))

        try:
            sel = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, "codVinculo")))
            driver.execute_script(f"arguments[0].value = '{vinculo}'; arguments[0].dispatchEvent(new Event('change'));", sel)
        except: pass
        
        click(driver, (By.NAME, "Consultar"))

        for identificador in lista_ids:
            if not identificador or identificador == 0: continue
            id_str = str(int(float(identificador)))
            
            try:
                xpath = f"//tr[td[2][contains(text(), '{id_str}')]]/td[1]/input"
                if len(driver.find_elements(By.XPATH, xpath)) > 0:
                    click(driver, (By.XPATH, xpath))
                    btns = driver.find_elements(By.NAME, 'Consultar')
                    (btns[1] if len(btns) > 1 else btns[0]).click()
                    switch_to_window(driver, -1)
                    try: WebDriverWait(driver, 2).until(EC.alert_is_present()); driver.switch_to.alert.accept()
                    except: pass
                    resultados[identificador] = coletar_texto_detalhes(driver)
                    driver.close()
                    switch_to_window(driver, 0)
                    switch_to_frame(driver, (By.NAME, "principal"))
                else:
                    resultados[identificador] = "ID não encontrado na tabela"
            except Exception as e:
                print(f"Erro ID {id_str}: {e}")
                resultados[identificador] = f"Erro: {e}"
                try: switch_to_window(driver, 0); switch_to_frame(driver, (By.NAME, "principal"))
                except: pass
    except Exception as e:
        print(f"Erro CPF {cpf}: {e}")
    return resultados

# ==================================================================================================================================================================
# Função Principal
# ==================================================================================================================================================================

def buscar_detalhes_selenium():
    print("=== INICIANDO BUSCA DE DETALHES E ATUALIZAÇÃO DO BANCO ===")
    
    excel_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'Relatorio_Retificacoes_Progressao.xlsx')
    if not os.path.exists(excel_path):
        print("Arquivo Excel não encontrado.")
        return

    df = pd.read_excel(excel_path)
    df['ID Anterior'] = pd.to_numeric(df['ID Anterior'], errors='coerce').fillna(0).astype(int)
    df['ID Atual'] = pd.to_numeric(df['ID Atual'], errors='coerce').fillna(0).astype(int)

    mapa_selenium = {}
    for _, row in df.iterrows():
        key = (row['CPF'], row['Vinculo'])
        if key not in mapa_selenium: mapa_selenium[key] = set()
        if row['ID Anterior']: mapa_selenium[key].add(row['ID Anterior'])
        if row['ID Atual']: mapa_selenium[key].add(row['ID Atual'])

    driver = iniciar_chrome()
    try:
        realizar_login_portal_antigo(driver, goias_prev=True)
        acessar_rhnet(driver, portal="Portal Goiás")
    except:
        print("Erro login RHNet")
        return

    cache_detalhes = {}
    total = len(mapa_selenium)
    for i, ((cpf, vinculo), ids) in enumerate(mapa_selenium.items()):
        print(f"[{i+1}/{total}] Consultando CPF {cpf}...")
        res = buscar_ids_no_rhnet(driver, cpf, vinculo, list(ids))
        cache_detalhes.update(res)
    
    driver.quit()

    print("5. Salvando dados na tabela DetalhesProgressaoHorizontal...")

    count_saved = 0
    for _, row in df.iterrows():
        cpf = str(row['CPF'])
        vinculo_num = str(row['Vinculo'])
        id_ant = row['ID Anterior']
        id_atual = row['ID Atual'] # Este é o IDENTIFICADOR EXTERNO (Ex: 28799020)
        
        det_ant = cache_detalhes.get(id_ant, "Não verificado")
        det_atual = cache_detalhes.get(id_atual, "Não verificado")
        texto_final = f"ANTERIOR (ID {id_ant}) -> [{det_ant}] || ATUAL (ID {id_atual}) -> [{det_atual}]"

        try:
            # 1. Buscar PH_ID
            ph = ProgressaoHorizontal.query.filter_by(cpf=cpf, vinculo=vinculo_num).first()
            ph_id = ph.id if ph else None

            # 2. Buscar OCORRENCIA REAL (PK) usando o Identificador
            # CORREÇÃO CRÍTICA: Traduz Identificador (Excel) -> ID Interno (Banco)
            ocorrencia_obj = Ocorrencia.query.filter_by(identificador=str(id_atual)).first()
            
            if ocorrencia_obj:
                real_ocorrencia_pk = ocorrencia_obj.id # ID Interno (Ex: 150)
                real_vinculo_id = ocorrencia_obj.vinculo_id
            else:
                # Se não achou a atual, tenta a anterior para pegar pelo menos o vínculo
                print(f"   Aviso: Ocorrência {id_atual} não encontrada no banco local. Buscando anterior...")
                ocorrencia_ant = Ocorrencia.query.filter_by(identificador=str(id_ant)).first()
                if ocorrencia_ant:
                    real_ocorrencia_pk = None # Não podemos salvar FK se não existe
                    real_vinculo_id = ocorrencia_ant.vinculo_id
                else:
                    real_ocorrencia_pk = None
                    real_vinculo_id = None

            # 3. Salvar / Atualizar
            if ph_id:
                registro = DetalhesProgressaoHorizontal.query.filter_by(ph_id=ph_id).first()
                
                if not registro:
                    registro = DetalhesProgressaoHorizontal(
                        ph_id=ph_id,
                        vinculo_id=real_vinculo_id,
                        ocorrencia_id=real_ocorrencia_pk, # Salva o ID Interno Correto
                        detalhes=texto_final
                    )
                    db.session.add(registro)
                else:
                    registro.vinculo_id = real_vinculo_id
                    registro.ocorrencia_id = real_ocorrencia_pk
                    registro.detalhes = texto_final
                    registro.atualizado_em = datetime.now()
                
                db.session.commit()
                count_saved += 1
            else:
                print(f"   Ignorado: Servidor {cpf} não encontrado na tabela ProgressaoHorizontal.")

        except Exception as e:
            db.session.rollback() # CRÍTICO: Reseta a sessão para o próximo loop
            print(f"Erro ao salvar linha CPF {cpf}: {e}")

    print(f"=== FINALIZADO ===")
    print(f"Total de registros salvos/atualizados: {count_saved}")

def run_script():
    from flask import has_app_context
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        with app.app_context():
            buscar_detalhes_selenium()
    else:
        buscar_detalhes_selenium()

if __name__ == "__main__":
    run_script()