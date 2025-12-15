# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import multiprocessing
import threading
from functools import partial
import psutil

# Imports de terceiros

# Imports locais

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _split_list_into_chunks(list, num_chunks):
    """
    Divide a lista no número de pedaços especificado.

    Args:
        list (list): Lista a ser dividida.
        num_chunks (int): Número de pedaços.

    Returns:
        list: Lista de listas divididas.

    Exemplo:
    _split_list_into_chunks([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 3) -> [[1, 2, 3, 4], [5, 6, 7], [8, 9, 10]]
    """

    # Calcula o tamanho dos pedaços
    chunk_size = len(list) // num_chunks
    remainder = len(list) % num_chunks

    # Divide a lista no número de pedaços especificado
    chunks = []
    start = 0
    for i in range(num_chunks):
        end = start + chunk_size + (1 if i < remainder else 0)
        chunks.append(list[start:end])
        start = end

    # Retorna os pedaços
    return chunks


def split_ordered_data(list_, num_chunks):
    """
    Divide a lista no número de pedaços especificado de forma ordenada.

    Args:
        list (list): Lista a ser dividida.
        num_chunks (int): Número de pedaços.

    Returns:
        list: Lista de listas divididas.

    Exemplo:
    split_ordered_data([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 3) -> [[1, 4, 7, 10], [2, 5, 8], [3, 6, 9]]
    """

    # Create empty chunks
    chunks = [[] for _ in range(num_chunks)]
    
    # Distribute items across chunks
    for i, value in enumerate(list_):
        chunks[i % num_chunks].append(value)
        
    return chunks


def criar_threads(func, list, num_threads, args={}) -> list:
    """
    Divide a lista em grupos e executa a função em paralelo em cada grupo.

    Args:
        func (function): Função a ser executada em paralelo.
        list (list): Lista a ser dividida em grupos.
        num_threads (int): Número de threads a serem criadas.

    Returns:
        list: Lista processada.
    """

    # Divide a lista em grupos a serem processados por cada thread
    grupos = _split_list_into_chunks(list, num_threads)

    # Define a função parcial com os parâmetros fixos para facilitar o mapeamento de processos
    func = partial(func, **args)

    # Cria as threads
    threads = []
    for grupo in grupos:
        t = threading.Thread(target=func, args=(grupo,))
        threads.append(t)
        t.start()

    # Espera as threads terminarem
    for t in threads:
        t.join()

    # Junta os grupos
    list = []
    for grupo in grupos:
        list.extend(grupo)

    # Retorna a lista processada
    return list


def criar_processos(func: callable, list: list, num_processos: int, args: dict = {}) -> list:
    """
    Divide a lista em grupos e executa a função em paralelo em cada grupo usando processos.

    Args:
        func (function): Função a ser executada em paralelo.
        lista (list): Lista a ser dividida em grupos.
        num_processos (int): Número de processos a serem criados.
        args (dict): Dicionário de argumentos a serem passados para a função.

    Returns:
        list: Lista processada.
    """

    # Divide a lista em grupos a serem processados por cada processo
    grupos = _split_list_into_chunks(list, num_processos)

    # Define a função parcial com os parâmetros fixos para facilitar o mapeamento de processos
    func = partial(func, **args)

    # Cria os processos
    processos = []
    for grupo in grupos:
        p = multiprocessing.Process(target=func, args=(grupo,))
        processos.append(p)
        p.start()

    # Espera os processos terminarem
    for p in processos:
        p.join()

    # Junta os grupos
    list = []
    for grupo in grupos:
        list.extend(grupo)

    # Retorna a lista processada
    return list


def kill_process_tree(pid):
    """
    Mata o processo e todos os seus processos filhos.
    Args:
        pid (int): ID do processo a ser morto.
    Returns:
        None
    """
    try:
        parent = psutil.Process(pid)
        for child in parent.children(recursive=True):
            child.kill()
        parent.kill()
    except psutil.NoSuchProcess:
        pass