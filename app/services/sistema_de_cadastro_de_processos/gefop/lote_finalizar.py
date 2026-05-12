from app.services.sistema_de_cadastro_de_processos.gefop.etapa_final import finalizar_vinculo_rhnet
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
import logging

def executar_lote_finalizar(processos):
    """
    Executa a automação para uma lista de processos, um por vez.
    
    Args:
        processos: Lista de dicionários com 'processo', 'cpf', 'vinculo'
    
    Returns:
        Lista de resultados para cada processo
    """
    results = []
    driver = None

    try:
        # Iniciamos o driver UMA VEZ para o lote todo
        driver = start_new_driver_session()
        
        for proc in processos:
            processo = proc.get('processo')
            cpf = proc.get('cpf')
            vinculo = proc.get('vinculo')
            tipo_aposentadoria = proc.get('tipo_aposentadoria')
            portaria = proc.get('portaria')
            data_publicacao = proc.get('data_publicacao')
            
            # Passamos o driver ativo. O 'gerar_docs' usará este e NÃO irá fechá-lo.
            result = finalizar_vinculo_rhnet(processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao)
            
            results.append({
                'processo': processo,
                'success': result.get('success', False),
                'message': result.get('message', ''),
                'steps': result.get('steps', {}),
                'data': result.get('data', {})
            })
            
    except Exception as e:
        logging.error(f"Erro crítico na execução do lote: {str(e)}")
    finally:
        # O driver só é fechado aqui, após o loop terminar ou em caso de erro grave
        if driver:
            driver.quit()
    
    return results