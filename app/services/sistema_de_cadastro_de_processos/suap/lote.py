from app.services.sistema_de_cadastro_de_processos.suap.geral import gerar_docs
from app.services.sistema_de_cadastro_de_processos.suap.utils import start_new_driver_session
from flask import copy_current_request_context
from functools import partial
import logging
import queue
import re
import threading
import time

#quantidade de threads que serão abertas para processar os processos em paralelo
THREADS = 1

def executar_lote(processos, assinaturas):
    """
    Executa a automação para uma lista de processos, com um Chrome por vez (mais de um derrubava o RHNet).

    Args:
        processos: Lista de dicionários com 'processo', 'cpf', 'vinculo'
        assinaturas: Dicionário com configurações de assinaturas

    Returns:
        Lista de resultados para cada processo, na ordem da lista
    """
    # Processo repetido na lista seria gerado por dois Chromes ao mesmo tempo: fica uma vez só
    processos = list({proc.get('processo'): proc for proc in processos}.values())

    # Fila de processos: cada Chrome pega o próximo assim que termina o seu
    fila = queue.Queue()
    for indice, proc in enumerate(processos):
        fila.put((indice, proc))

    results = [None] * len(processos)
    erros = []
    drivers = []

    def trabalhador(numero):
        try:
            # Para de pegar processos se outro Chrome teve erro grave (ex.: login)
            while not erros:
                try:
                    indice, proc = fila.get_nowait()
                except queue.Empty:
                    return

                processo = proc.get('processo')
                cpf = proc.get('cpf')
                vinculo = proc.get('vinculo')

                # EXTRAÇÃO DO ANO
                # Sem o ano de início do vínculo não dá para saber se precisa de edital: o processo fica como falha, sem tocar no SEI
                match = re.search(r'/(\d{4})', vinculo or "")
                if not match:
                    logging.warning(f"Processo {processo} sem data de início do vínculo: '{vinculo}'")
                    results[indice] = {
                        'processo': processo,
                        'success': False,
                        'message': 'Processo sem vínculo com data de início. Vincule o servidor antes de gerar os documentos.',
                        'steps': {},
                        'data': {}
                    }
                    continue
                ano_vinculo = int(match.group(1))

                # Extração do Cargo: o que está entre o primeiro " - " e o " ["
                match_cargo = re.search(r' - (.*?) \s*\[', vinculo)
                cargo_vinculo = match_cargo.group(1).strip() if match_cargo else ""

                # Passamos o driver deste trabalhador. O 'gerar_docs' usará este e NÃO irá fechá-lo.
                # Se a janela do Chrome for fechada no meio do processo, abre outra e refaz o processo uma vez.
                # Os documentos que já foram gerados não são gerados de novo (o gerar_docs confere no verificar_documentos_suap)
                driver = drivers[numero]
                for tentativa in range(2):
                    result = gerar_docs(processo, cpf, vinculo, assinaturas, driver=driver, ano_vinculo=ano_vinculo, cargo_vinculo=cargo_vinculo)
                    try:
                        driver.current_url
                        break
                    except Exception:
                        logging.warning(f"Janela do Chrome fechada durante o processo {processo}. Abrindo outra.")
                        try:
                            driver.quit()
                        except Exception:
                            pass
                        # Guarda o Chrome novo na lista, para ser fechado no fim do lote
                        driver = drivers[numero] = start_new_driver_session()
                        if result.get('success'):
                            break

                if result.get('login_failed'):
                    raise Exception("LOGIN_FAILED: Credenciais inválidas ou sessão do SEI expirada.")

                results[indice] = {
                    'processo': processo,
                    'success': result.get('success', False),
                    'aviso': result.get('aviso', False),
                    'message': result.get('message', ''),
                    'steps': result.get('steps', {}),
                    'data': result.get('data', {})
                }
        except Exception as e:
            erros.append(e)

    try:
        # Um Chrome por trabalhador, abertos um de cada vez (o ChromeDriverManager pode baixar o driver, e duas chamadas juntas se atrapalham)
        for _ in range(min(THREADS, len(processos))):
            drivers.append(start_new_driver_session())

        # Cada thread recebe a sua cópia da requisição, para os services lerem a session do Flask
        threads = [threading.Thread(target=copy_current_request_context(partial(trabalhador, numero))) for numero in range(len(drivers))]
        for t in threads:
            t.start()

        # Espera com o sleep do gevent, que deixa o Portal respondendo enquanto o lote roda
        while any(t.is_alive() for t in threads):
            time.sleep(1)

        if erros:
            raise erros[0]

    except Exception as e:
        logging.error(f"Erro crítico na execução do lote: {str(e)}")
        raise e
    finally:
        # Os Chromes só são fechados aqui, após os trabalhadores terminarem ou em caso de erro grave
        for driver in drivers:
            try:
                driver.quit()
            except Exception:
                pass

    return results
