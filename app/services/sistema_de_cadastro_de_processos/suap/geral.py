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
from app.config.requests import requests_session

idUnidade = "6631"

def gerar_docs(process_number, cpf, vinculo, assinaturas=None, driver=None, ano_vinculo=None, cargo_vinculo=None):

    nome_sgdp = assinaturas.get('sgdp', {}).get('nome')
    cargo_sgdp = assinaturas.get('sgdp', {}).get('cargo')
    nome_gevan = assinaturas.get('gevan', {}).get('nome')
    cargo_gevan = assinaturas.get('gevan', {}).get('cargo')
    bloco_interno = assinaturas.get('blocos', {}).get('interno')
    bloco_apostila = assinaturas.get('blocos', {}).get('apostila')
    bloco_assinatura = assinaturas.get('blocos', {}).get('assinatura') or bloco_apostila

    driver_proprio = False

    try:
        # Reabrir o processo rapidão
        payload = {
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": process_number
        }

        requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sei_api/reabrir_processo", json=payload)

        # Documentos que o SUAP já gerou neste processo e continuam no SEI não são gerados de novo.
        # Os que foram apagados do SEI a API marca como "Excluído" no log, e esses são gerados outra vez
        resp_documentos = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/verificar_documentos_suap", json={"processo": process_number})
        if not resp_documentos.ok:
            raise Exception(resp_documentos.json().get("message"))
        documentos_existentes = resp_documentos.json()["data"]

        if driver is None:
            driver = start_new_driver_session()
            driver_proprio = True

        # As conferências (Despacho, Portaria, Diário e RHNet) vêm antes de gravar no SEI,
        # para o processo não ficar com documento enviado e marcado como falha

        # 1. EXTRAÇÃO DE DADOS DO DESPACHO DO GABINETE (Aba 1 - SEI)
        # Esta função deve navegar até o documento e usar Regex
        evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, evento_planilha = extract_data_from_sei(driver, process_number)
        if not all([evento_despacho, titulo_despacho, titulo_portaria, texto_despacho, evento_planilha]):
            # Despacho de retificação ("resolvem retificar"): o extract_data_from_sei troca o marcador e devolve só o número do despacho
            if evento_despacho and titulo_despacho is None:
                raise Exception("O Despacho do Gabinete é de retificação. Gere os documentos deste processo pelo Apostilamento Retificado.")
            raise Exception("Falha ao extrair dados do Despacho do Gabinete.")

        # 2. EXTRAIR DADOS: PORTARIA E DIÁRIO (Aba 1 - SEI)
        evento_portaria = check_for_portaria(driver, process_number)
        diario_date, temp_download_dir = check_diario_date(driver, process_number)
        if not evento_portaria or not diario_date:
            raise Exception("Portaria ou Data do Diário não encontradas.")

        # 3. CONSULTA RHNET (Expresso) (Aba 2 - RHNet)
        person_name, vinculo_number, temp_dir_path = automate_RHnet(
            cpf_number=cpf,
            vinculo=vinculo,
            driver=driver
        )
        if not all([person_name, vinculo_number, temp_dir_path]):
            raise Exception("Falha no RHnet")

        # 4. EDITAL (UPLOAD CAPA e LISTA)
        year_to_find = determine_year_range(ano_vinculo)
        if year_to_find:
            if not automate_Edital(
                year_to_find=year_to_find,
                cargo_text=cargo_vinculo,
                process_number=process_number,
                idUnidade=idUnidade,
                bloco_interno=bloco_interno,
                bloco_assinatura=bloco_assinatura,
                documentos_existentes=documentos_existentes
            ):
                raise Exception("Edital processing failed.")
        else:
            logging.info("No applicable Edital year found. Skipping Edital step.")

        # 5. FICHA FINANCEIRA (MERGE E UPLOAD); a que o SUAP já enviou e continua no processo não é enviada de novo
        if "Contracheque ou Holerite" not in documentos_existentes:
            combined_pdf_path = merge_pdfs(temp_dir_path)
            if not combined_pdf_path:
                raise Exception("Falha ao unir PDFs da Ficha Financeira.")

            if not upload_Ficha_Financeira(combined_pdf_path, process_number, idUnidade, bloco_interno, bloco_assinatura):
                raise Exception("Falha no upload da Ficha Financeira.")

        # 6. Criar APOSTILA (Usando as variáveis extraídas no passo 1); a que já está no processo não é gerada de novo
        if "Apostila" not in documentos_existentes:
            if not automate_Apostila(
                titulo_portaria, evento_portaria, process_number,
                person_name, cpf, texto_despacho, titulo_despacho,
                evento_despacho, vinculo_number, diario_date, evento_planilha,
                idUnidade, bloco_assinatura, nome_sgdp, cargo_sgdp, bloco_interno
            ):
                raise Exception("Falha na geração da Apostila.")

        # # 7. Criar DESPACHO FINAL
        # if not automate_Despacho(
        #     cpf, process_number, bloco_assinatura, nome_sgdp,
        #     cargo_sgdp, nome_gevan, cargo_gevan, bloco_interno,
        #     idUnidade, person_name, bloco_despacho
        # ):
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

        # Os documentos já foram gerados: se um passo final falhou, o processo conta como concluído, com aviso do que
        # fazer à mão no SEI (se ficar no bloco 1848069, ele seria gerado de novo no próximo lote)
        pendentes = [passo for passo, resp in (("retirar do bloco 1848069", resp_retirar), ("incluir no bloco interno", resp_incluir), ("atribuir ao Hudson", resp_atribuir)) if not resp.ok]
        if pendentes:
            logging.error(f"Processo {process_number}: documentos gerados, mas falhou: {', '.join(pendentes)}")
            return {
                'success': True,
                'aviso': True,
                'message': f"Documentos gerados, mas não foi possível {', '.join(pendentes)}. Faça isso no SEI."
            }

        return {
            'success': True,
            'message': 'Processo concluído com sucesso!'
        }

    except Exception as e:
        error_msg = str(e)
        logging.error(f"Erro no processo {process_number}: {error_msg}")

        # Verifica se o erro foi de login (SEI ou Expresso)
        is_login_error = "LOGIN_FAILED" in error_msg or "Login falhou no SEI" in error_msg

        return {
            'success': False,
            'message': error_msg,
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
