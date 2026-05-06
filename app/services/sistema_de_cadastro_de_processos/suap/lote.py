from app.services.sistema_de_cadastro_de_processos.suap.geral import gerar_docs
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
import logging

def executar_lote(processos, assinaturas):
    """
    Executa a automação para uma lista de processos, um por vez.
    
    Args:
        processos: Lista de dicionários com 'processo', 'cpf', 'vinculo'
        assinaturas: Dicionário com configurações de assinaturas
    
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
            
            # Passamos o driver ativo. O 'gerar_docs' usará este e NÃO irá fechá-lo.
            result = gerar_docs(processo, cpf, vinculo, assinaturas, driver=driver)
            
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