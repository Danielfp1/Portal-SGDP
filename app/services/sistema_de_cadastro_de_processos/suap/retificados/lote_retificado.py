from app.services.sistema_de_cadastro_de_processos.suap.retificados.geral_retificado import gerar_docs_retificados
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
import logging

def executar_lote_retificados(processos, assinaturas):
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

            # EXTRAÇÃO DO ANO
            ano_vinc = ""
            if vinculo:
                import re
                match = re.search(r'/(\d{4})', vinculo)
                ano_vinc = match.group(1) if match else ""
                ano_vinculo = int(ano_vinc)

            # Extração do Cargo
            cargo_vinculo = ""
            if vinculo:
                import re
                # Busca o que está entre o primeiro " - " e o " ["
                match_cargo = re.search(r' - (.*?) \s*\[', vinculo)
                cargo_vinculo = match_cargo.group(1).strip() if match_cargo else ""
            
            # Passamos o driver ativo. O 'gerar_docs' usará este e NÃO irá fechá-lo.
            result = gerar_docs_retificados(processo, cpf, vinculo, assinaturas, driver=driver, ano_vinculo=ano_vinculo, cargo_vinculo=cargo_vinculo)

            if result.get('login_failed'):
                raise Exception("LOGIN_FAILED: Credenciais inválidas ou sessão do SEI expirada.")
            
            results.append({
                'processo': processo,
                'success': result.get('success', False),
                'message': result.get('message', ''),
                'steps': result.get('steps', {}),
                'data': result.get('data', {})
            })
            
    except Exception as e:
        logging.error(f"Erro crítico na execução do lote: {str(e)}")
        raise e
    finally:
        # O driver só é fechado aqui, após o loop terminar ou em caso de erro grave
        if driver:
            driver.quit()
    
    return results