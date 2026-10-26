from app.services.sistema_de_cadastro_de_processos.suap.retificados.geral_retificado import gerar_docs_retificados
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
import logging
import re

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
            # Sem o ano de início do vínculo não dá para saber se precisa de edital: o processo fica como falha, sem tocar no SEI
            match = re.search(r'/(\d{4})', vinculo or "")
            if not match:
                logging.warning(f"Processo {processo} sem data de início do vínculo: '{vinculo}'")
                results.append({
                    'processo': processo,
                    'success': False,
                    'message': 'Processo sem vínculo com data de início. Vincule o servidor antes de gerar os documentos.',
                    'steps': {},
                    'data': {}
                })
                continue
            ano_vinculo = int(match.group(1))

            # Extração do Cargo: o que está entre o primeiro " - " e o " ["
            match_cargo = re.search(r' - (.*?) \s*\[', vinculo)
            cargo_vinculo = match_cargo.group(1).strip() if match_cargo else ""
            
            # Passamos o driver ativo. O 'gerar_docs' usará este e NÃO irá fechá-lo.
            # Se a janela do Chrome for fechada no meio do processo, abre outra e refaz o processo uma vez.
            # Os documentos que já foram gerados não são gerados de novo (o gerar_docs_retificados confere no verificar_documentos_suap)
            for tentativa in range(2):
                result = gerar_docs_retificados(processo, cpf, vinculo, assinaturas, driver=driver, ano_vinculo=ano_vinculo, cargo_vinculo=cargo_vinculo)
                try:
                    driver.current_url
                    break
                except Exception:
                    logging.warning(f"Janela do Chrome fechada durante o processo {processo}. Abrindo outra.")
                    try:
                        driver.quit()
                    except Exception:
                        pass
                    driver = start_new_driver_session()
                    if result.get('success'):
                        break

            if result.get('login_failed'):
                raise Exception("LOGIN_FAILED: Credenciais inválidas ou sessão do SEI expirada.")
            
            results.append({
                'processo': processo,
                'success': result.get('success', False),
                'aviso': result.get('aviso', False),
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