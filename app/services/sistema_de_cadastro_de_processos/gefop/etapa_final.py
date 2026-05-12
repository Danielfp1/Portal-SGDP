import logging

from app.services.sistema_de_cadastro_de_processos.gefop.gefop_rhnet import automate_RHnet
from app.utils.selenium_utils import iniciar_chrome


def finalizar_vinculo_rhnet(processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano):
    driver_proprio = False
    driver = None
    try:
        driver = iniciar_chrome()
        if driver is None:
            return {'success': False, 'message': 'Não foi possível iniciar o navegador RHNet.'}
        driver_proprio = True

        # 1. CONSULTA RHNET (Expresso)
        resultado_rhnet = automate_RHnet(
            processo=processo,
            cpf_number=cpf,
            vinculo=vinculo,
            tipo_aposentadoria=tipo_aposentadoria,
            portaria=portaria,
            data_publicacao=data_publicacao,
            mes=mes,
            ano=ano,
            driver=driver
        )

        if not resultado_rhnet.get('success'):
            return resultado_rhnet

        return {'success': True, 'message': 'RHNet finalizado com sucesso.', 'data': resultado_rhnet.get('data', {})}

    except Exception as e:
        logging.error(f"Erro no processo {processo}: {str(e)}")
        return {'success': False, 'message': str(e)}
    finally:
        if driver and driver_proprio:
            driver.quit()