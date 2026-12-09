from app.services.sistema_de_cadastro_de_processos.suap.geral import gerar_docs
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
import logging
import re

def executar_lote(processos, assinaturas):
    """
    Executa a automação para uma lista de processos, um por vez, no mesmo greenlet/thread
    da requisição (evitando 'cannot switch to a different thread' no gevent/requests_session).

    Args:
        processos: Lista de dicionários com 'processo', 'cpf', 'vinculo'
        assinaturas: Dicionário com configurações de assinaturas

    Returns:
        (results, restantes): os resultados, na ordem da lista, e os processos que não chegaram a rodar.
        restantes só vem preenchido quando o login do SEI/RHNet falhou: o lote para ali e o processo
        que estava rodando (que ainda não tinha gravado nada no SEI) volta junto com os seguintes
    """
    # Processo repetido na lista: fica uma vez só
    processos = list({proc.get('processo'): proc for proc in processos}.values())

    results = []
    driver = None

    try:
        # Iniciamos 1 único driver para o lote todo (usando 2 abas internas: Aba 1 = SEI, Aba 2 = RHNet)
        driver = start_new_driver_session()

        for indice, proc in enumerate(processos):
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
                    'message': 'Processo sem vínculo com data de início. Vincule o servidor antes de gerar os documentos.'
                })
                continue
            ano_vinculo = int(match.group(1))

            # Extração do Cargo: o que está entre o primeiro " - " e o " ["
            match_cargo = re.search(r' - (.*?) \s*\[', vinculo)
            cargo_vinculo = match_cargo.group(1).strip() if match_cargo else ""

            # Passamos o driver ativo (com 2 abas: Aba 1 = SEI, Aba 2 = RHNet).
            for tentativa in range(2):
                result = gerar_docs(
                    processo,
                    cpf,
                    vinculo,
                    assinaturas,
                    driver=driver,
                    ano_vinculo=ano_vinculo,
                    cargo_vinculo=cargo_vinculo,
                )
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

            # Login falhou: para sem perder o que já foi feito, e o resto roda depois do novo login
            if result.get('login_failed'):
                return results, processos[indice:]

            results.append({
                'processo': processo,
                'success': result.get('success', False),
                'aviso': result.get('aviso', False),
                'message': result.get('message', '')
            })

    except Exception as e:
        logging.error(f"Erro crítico na execução do lote: {str(e)}")
        raise e
    finally:
        # O driver só é fechado aqui, após o loop terminar ou em caso de erro grave
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

    return results, []
