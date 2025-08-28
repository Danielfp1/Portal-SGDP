# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import time
from multiprocessing import Process, Queue
from queue import Empty
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from selenium.webdriver.common.by import By
import pyodbc

# Imports locais
from app.config.config import create_context
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.selenium_utils import iniciar_chrome, click, send_keys
from app.utils.rhnet_utils import acessar_rhnet, consulta_curso_servidor_pensionista_previdenciario
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":

    arquivo = r"C:\Users\02379883130\Downloads\Arquivo simples SGDP.xlsx"
    planilha = "ARQUIVO TXT"
    col_vinculo_excel = 1
    col_cpf_coordenador_excel = 2
    col_cpf_gestor_1_excel = 3
    col_cpf_gestor_2_excel = 4
    col_cpf_gestor_3_excel = 5

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def buscar_cursos(username: str, password: str, rows: list, result_queue: Queue):
    """
    Função executada por cada processo para buscar os cursos.
    """

    # Inicia o navegador e navega para a página de Professores Probatório
    driver = iniciar_chrome()
    realizar_login_with_credentials(driver, username, password)
    acessar_rhnet(driver)

    # Lista todos os arquivos em tmp/Sistema de Estágio Probatório
    for row in rows:

        sucesso = False

        while not sucesso:

            try:

                # Pega a mensagem de notificação
                cursos = consulta_curso_servidor_pensionista_previdenciario(driver, formatar_cpf(row["CPF"]))

                # Envia o resultado para a fila
                resultado = {'VÍNCULO': row["VÍNCULO"], 'cursos': cursos}
                result_queue.put(resultado)
                sucesso = True

            except:
                
                # Reinicia o driver
                try:
                    driver.quit()
                except:
                    pass
                driver = iniciar_chrome()
                realizar_login_with_credentials(driver, username, password)
                acessar_rhnet(driver)



def result_writer(queue, connection_string):

    # Cria uma lista para armazenar os resultados
    results = []

    # Conecta com o banco de dados
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    while True:

        try:

            # Pega o resultado da fila
            result = queue.get(timeout=0.5)
            
            # Fim da execução
            if result == "DONE":
                break
                
            # Preenche a resposta no banco
            if not result['cursos']:
                cursor.execute("INSERT INTO CURSOS (VÍNCULO, CURSO) VALUES (?, ?)", result['VÍNCULO'], "Nenhum curso encontrado")
            else:
                for curso in result['cursos']:
                    cursor.execute(f"INSERT INTO CURSOS (VÍNCULO, CURSO, INSTITUIÇÃO, INÍCIO, [DATA CONCLUSÃO]) VALUES (?, ?, ?, ?, ?)",
                                result['VÍNCULO'], curso['CURSO'], curso['INSTITUIÇÃO'], curso['INÍCIO'], curso['DATA CONCLUSÃO'])
            conn.commit()
            
        except Empty:

            # Continua tentando buscar resultados
            continue


if __name__ == "__main__":

    # Conexão com o banco de dados
    app = create_context()
    connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\02379883130\Downloads\Relatório Cursos.accdb;"
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    rows = cursor.execute("""
        SELECT
            SERVIDORES.VÍNCULO, SERVIDORES.CPF
        FROM SERVIDORES
        LEFT JOIN CURSOS ON SERVIDORES.VÍNCULO = CURSOS.VÍNCULO
        WHERE CURSOS.CURSO IS NULL
    """).fetchall()

    # Transforma em um tipo de dados serializável
    columns = [column[0] for column in cursor.description]
    rows = [dict(zip(columns, row)) for row in rows]

    # Divide a lista em pedaços
    chunk_size = len(rows) // 5
    chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]

    # Cria o processo para escrever os resultados
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue, connection_string))
    writer_process.start()

    # Cria processos para enviar os arquivos
    processes = []
    for chunk in chunks:
        p = Process(target=buscar_cursos, args=(os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"), chunk, result_queue))
        processes.append(p)
        p.start()

    # Espera todos os processos terminarem
    for p in processes:
        p.join()
        
    # Envia uma mensagem para o processo de escrita para terminar
    result_queue.put("DONE")
    writer_process.join()