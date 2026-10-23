import logging
import os
import shutil
from app.services.sistema_de_cadastro_de_processos.suap.utils import *
from app.services.sistema_de_cadastro_de_processos.suap.rhnet import *
from app.services.sistema_de_cadastro_de_processos.suap.sei import extract_data_from_sei
from app.services.sistema_de_cadastro_de_processos.suap.edital import automate_Edital
from app.services.sistema_de_cadastro_de_processos.suap.apostilamento import *
from app.services.sistema_de_cadastro_de_processos.suap.ficha_financeira import *
from app.services.sistema_de_cadastro_de_processos.suap.apostila import *
from app.services.sistema_de_cadastro_de_processos.suap.despacho import *
from datetime import datetime
from app.config.requests import requests_session

idUnidade = "6631"

def gerar_docs(process_number, cpf, vinculo, assinaturas=None, driver=None, ano_vinculo=None, cargo_vinculo=None):

    nome_sgdp = assinaturas.get('sgdp', {}).get('nome')
    cargo_sgdp = assinaturas.get('sgdp', {}).get('cargo')
    nome_gevan = assinaturas.get('gevan', {}).get('nome')
    cargo_gevan = assinaturas.get('gevan', {}).get('cargo')
    bloco_interno = assinaturas.get('blocos', {}).get('interno')
    bloco_assinatura = assinaturas.get('blocos', {}).get('assinatura')
    bloco_despacho = assinaturas.get('blocos', {}).get('despacho')

    # Dicionário de controle para o Front-end
    steps = {
        "rhnet": "pending",
        "merge": "pending",
        "extracao_sei": "pending",
        "edital": "pending",
        "portaria_diario": "pending",
        "upload_ficha": "pending",
        "apostila": "pending"
    }
        # "despacho": "pending"
    
    # Reabrir o processo rapidão
    payload = {
        "IdUnidade": idUnidade,
        "ProtocoloProcedimento": process_number
    }

    requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/reabrir_processo", json=payload)

    driver_proprio = False 

    try:
        # Documentos que o SUAP já gerou neste processo e continuam no SEI não são gerados de novo.
        # Os que foram apagados do SEI a API marca como "Excluído" no log, e esses são gerados outra vez
        resp_documentos = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/verificar_documentos_suap", json={"processo": process_number})
        if not resp_documentos.ok:
            save_failed_process(process_number)
            raise Exception(resp_documentos.json().get("message"))
        documentos_existentes = resp_documentos.json()["data"]

        if driver is None:
            driver = start_new_driver_session()
            driver_proprio = True

        current_date = datetime.now().strftime("%d/%m/%Y")

        # 3. EXTRAÇÃO DE DADOS DO DESPACHO AP (As variáveis que faltavam)
        # Esta função deve navegar até o documento e usar Regex
        evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, evento_planilha = extract_data_from_sei(driver, process_number)
        if not all([evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, evento_planilha]):
            steps["extracao_sei"] = "failed"
            save_failed_process(process_number)
            # Despacho de retificação ("resolvem retificar"): o extract_data_from_sei troca o marcador e devolve só o número do despacho
            if evento_despacho and titulo_despacho is None:
                raise Exception("O Despacho do Gabinete é de retificação. Gere os documentos deste processo pelo Apostilamento Retificado.")
            raise Exception("Falha ao extrair dados do Despacho do Gabinete.")
        steps["extracao_sei"] = "success"

        # drivers, process_numbers = extract_data_from_sei(driver, process_number)
        # if not all([drivers], [process_numbers]):
        #     steps

        # 4. EDITAL (UPLOAD CAPA e LISTA)
        year_to_find = determine_year_range(ano_vinculo)
        if year_to_find:
            process_xpath = f"//span[text()='{process_number}']/ancestor::a"
            edital_success = automate_Edital(
                driver=driver,
                year_to_find=year_to_find,
                cargo_text=cargo_vinculo,
                current_date=current_date,
                process_xpath=process_xpath,
                process_number=process_number,
                idUnidade=idUnidade,
                bloco_interno=bloco_interno,
                bloco_assinatura=bloco_assinatura,
                documentos_existentes=documentos_existentes
            )

            if not edital_success:
                steps["edital"] = "failed"
                save_failed_process(process_number)
                raise Exception("Edital processing failed.")
            
            steps["edital"] = "success"
        else:
            logging.info("No applicable Edital year found. Skipping Edital step.")

        # 5. EXTRAIR DADOS: PORTARIA E DIÁRIO
        evento_portaria = check_for_portaria(driver, process_number)
        diario_date, temp_download_dir = check_diario_date(driver, process_number)
        if evento_portaria and diario_date:
            steps["portaria_diario"] = "success"
        else:
            steps["portaria_diario"] = "failed"
            save_failed_process(process_number)
            raise Exception("Portaria ou Data do Diário não encontradas.")

        # 1. CONSULTA RHNET (Expresso)
        person_name, vinculo_number, year, cargo, temp_dir_path = automate_RHnet(
            cpf_number=cpf,
            vinculo=vinculo,
            driver=driver
        )
        if not all([person_name, vinculo_number, year, cargo, temp_dir_path]):
            steps["rhnet"] = "failed"
            save_failed_process(process_number)
            return {'success': False, 'message': 'Falha no RHnet', 'steps': steps}
        steps["rhnet"] = "success"

        # Ficha financeira que o SUAP já enviou e continua no processo não é enviada de novo
        if "Contracheque ou Holerite" in documentos_existentes:
            steps["merge"] = "skipped"
            steps["upload_ficha"] = "skipped"
        else:
            # 2. MERGE PDFS
            combined_pdf_path = merge_pdfs(temp_dir_path)
            if not combined_pdf_path:
                steps["merge"] = "failed"
                save_failed_process(process_number)
                raise Exception("Falha ao unir PDFs da Ficha Financeira.")
            steps["merge"] = "success"

            # 6. UPLOAD FICHA FINANCEIRA
            if upload_Ficha_Financeira(combined_pdf_path, process_number, idUnidade, bloco_interno, bloco_assinatura):
                steps["upload_ficha"] = "success"
            else:
                steps["upload_ficha"] = "failed"
                save_failed_process(process_number)
                raise Exception("Falha no upload da Ficha Financeira.")

        # 7. Criar APOSTILA (Usando as variáveis extraídas no passo 3); a que já está no processo não é gerada de novo
        if "Apostila" in documentos_existentes:
            steps["apostila"] = "skipped"
        elif automate_Apostila(
            titulo_portaria, evento_portaria, process_number,
            person_name, cpf, texto_despacho, titulo_despacho,
            evento_despacho, vinculo_number, diario_date, evento_planilha,
            idUnidade, bloco_assinatura, nome_sgdp, cargo_sgdp, bloco_interno
        ):
            steps["apostila"] = "success"
        else:
            steps["apostila"] = "failed"
            save_failed_process(process_number)
            raise Exception("Falha na geração da Apostila.")

        # # 8. Criar DESPACHO FINAL
        # if automate_Despacho(
        #     cpf, process_number, bloco_assinatura, nome_sgdp, 
        #     cargo_sgdp, nome_gevan, cargo_gevan, bloco_interno, 
        #     idUnidade, person_name, bloco_despacho
        # ):
        #     steps["despacho"] = "success"
        # else:
        #     steps["despacho"] = "failed"
        #     save_failed_process(process_number)
        #     raise Exception("Falha no Despacho final.")

        # Retirar do bloco interno de origem
        payload_bloco_interno_origem = {
            "IdUnidade": idUnidade,
            "IdBloco": "1848069",
            "ProtocoloProcedimento": process_number
        }

        resp_retirar = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/retirar_processo_bloco", json=payload_bloco_interno_origem)

        # Enviar p/ bloco interno de destino
        payload_bloco_interno = {
            "IdUnidade": idUnidade,
            "IdBloco": bloco_interno,
            "ProtocoloProcedimento": process_number
        }

        resp_incluir = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/incluir_processo_bloco", json=payload_bloco_interno)

        # Atribuir p/ Hudson
        payload_atribuir = {
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": process_number,
            "IdUsuario": "100001800"
        }

        resp_atribuir = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/atribuir_processo", json=payload_atribuir)

        save_successful_process(process_number)

        # Os documentos já foram gerados: se um passo final falhou, o processo conta como concluído, com aviso do que
        # fazer à mão no SEI (se ficar no bloco 1848069, ele seria gerado de novo no próximo lote)
        pendentes = [passo for passo, resp in (("retirar do bloco 1848069", resp_retirar), ("incluir no bloco interno", resp_incluir), ("atribuir ao Hudson", resp_atribuir)) if not resp.ok]
        if pendentes:
            logging.error(f"Processo {process_number}: documentos gerados, mas falhou: {', '.join(pendentes)}")
            return {
                'success': True,
                'aviso': True,
                'message': f"Documentos gerados, mas não foi possível {', '.join(pendentes)}. Faça isso no SEI.",
                'steps': steps,
                'data': {'cargo': cargo, 'ano': year}
            }

        return {
            'success': True, 
            'message': 'Processo concluído com sucesso!', 
            'steps': steps,
            'data': {'cargo': cargo, 'ano': year}
        }

    except Exception as e:
        error_msg = str(e)
        logging.error(f"Erro no processo {process_number}: {error_msg}")
        
        # Verifica se o erro foi de login (SEI ou Expresso)
        is_login_error = "LOGIN_FAILED" in error_msg or "Login falhou no SEI" in error_msg
        
        return {
            'success': False, 
            'message': error_msg, 
            'steps': steps,
            'login_failed': is_login_error
        }
    finally:
        if driver and driver_proprio:
            driver.quit()
        # Evita erro se temp_download_dir não foi definida antes do except
        if 'temp_download_dir' in locals() and temp_download_dir:
            shutil.rmtree(temp_download_dir, ignore_errors=True)
        # Apaga a pasta com a ficha financeira deste servidor
        if 'temp_dir_path' in locals() and temp_dir_path:
            shutil.rmtree(temp_dir_path, ignore_errors=True)