# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))

import logging
from multiprocessing import Process, Queue
from datetime import datetime

# Imports de terceiros
from sqlalchemy import text

# Imports locais
from app.config.db import db
from app.models.base.Ferias import Ferias
from app.utils.selenium_utils import iniciar_chrome
from app.utils.expresso_utils import realizar_login
from app.utils.rhnet_utils import acessar_rhnet, buscar_dados_ferias
from app.utils.multiprocessing_utils import split_ordered_data
from app.utils.db_utils import set_ultima_atualizacao

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 6

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

# Função auxiliar para converter o formato da data
def formatar_data(data_str):
    if not data_str:
        return None  # Retorna None se a data estiver vazia ou não existir

    # Converte de dd/mm/yyyy para o objeto date
    return datetime.strptime(data_str, "%d/%m/%Y").date()


def buscar_registros_db():
    """
    Traz os registros do banco.
    """
    global num_processos

    # Vínculos ativos no SGDP que não foram lidos desde ontem e que não estão gravados como inativos no RHNet
    resultado = db.session.execute(text("""
    SELECT
    SGDP_VINCULOS.ID,
    SGDP_VINCULOS.VINCULO,
    SGDP_SERVIDORES.CPF
    FROM SGDP_VINCULOS
    JOIN SGDP_SERVIDORES
        ON SGDP_SERVIDORES.ID = SGDP_VINCULOS.SERVIDOR_ID
    WHERE SGDP_VINCULOS.VINCULO IS NOT NULL
    AND (
            SGDP_VINCULOS.DATA_FIM > CAST(GETDATE() AS DATE)
            OR SGDP_VINCULOS.DATA_FIM IS NULL
        )
    AND NOT EXISTS (
            SELECT 1
            FROM SGDP_FERIAS
            WHERE SGDP_FERIAS.VINCULO_ID = SGDP_VINCULOS.ID
            AND (
                    SGDP_FERIAS.ATUALIZADO_EM >= DATEADD(DAY, -1, CAST(GETDATE() AS DATE))
                    OR SGDP_FERIAS.TIPO = 'inativo'
                )
        )
    ORDER BY SGDP_VINCULOS.ID ASC;
    """)
    )

    rows = resultado.fetchall()

    list_data = [
        {"vinculo_id": row[0], "vinculo": row[1], "cpf": row[2]}
        for row in rows
    ]

    return split_ordered_data(list_data, num_processos)


def finalizar_driver(driver):
    """
    Fecha o navegador e limpa o driver.
    """
    try:
        driver.quit()
    except Exception as e:
        pass
    return None


def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """
    driver = None
    while True:
        try:
            driver = iniciar_chrome()
            driver.maximize_window()
            realizar_login(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
            return driver
        except Exception as e:
            logging.error(f"Erro ao acessar o sistema: {e}")
            driver = finalizar_driver(driver)


def buscar_periodos(rows: list, result_queue) -> None:
    """
    Busca no RHNet os períodos aquisitivos e as parcelas de gozo de cada vínculo do lote.
    """
    driver = None
    try:
        # O processo filho não herda o log do Portal: configura o próprio para os erros irem para o tmp/.log
        from app.config.config import configure_logging
        configure_logging()

        for row in rows:
            tentativas = 0
            while True:
                try:
                    if not driver:
                        driver = iniciar_driver()

                    periodos = buscar_dados_ferias(driver, row.get("cpf"), row.get("vinculo"))
                    result_queue.put({"vinculo_id": row.get("vinculo_id"), "cpf": row.get("cpf"), "vinculo": row.get("vinculo"), "periodos": periodos})
                    break
                except Exception as e:
                    tentativas += 1
                    logging.error(f"Erro ao buscar as férias do vínculo {row.get('vinculo')} do CPF {row.get('cpf')} (tentativa {tentativas}): {e}")
                    if tentativas >= 5:
                        result_queue.put({"vinculo_id": row.get("vinculo_id"), "cpf": row.get("cpf"), "vinculo": row.get("vinculo"), "periodos": []})
                        break

                    # Fecha a janela de férias que ficou aberta e volta para o RHNet
                    try:
                        if len(driver.window_handles) > 1:
                            driver.switch_to.window(driver.window_handles[1])
                            driver.close()
                            driver.switch_to.window(driver.window_handles[0])
                        acessar_rhnet(driver, portal="Portal Goiás")
                    except Exception as e:
                        driver = finalizar_driver(driver)

    finally:
        # Avisa a gravação que o lote acabou antes de fechar o navegador, que às vezes trava ao fechar
        result_queue.put("FIM")
        finalizar_driver(driver)


def atualizar_db(result):
    """
    Atualiza os registros no banco de dados usando db.session (SQL Server).
    """
    vinculo_id = result.get("vinculo_id")

    # Vínculo que aparece no RHNet sem nenhuma linha "Ativo"
    inativo = len(result.get("periodos")) > 0 and result.get("periodos")[0].get("observacao") == "Vínculo inativo no RHNet."

    # Ignora e registra o vínculo que o RHNet não devolveu (sem período aquisitivo, alerta na tela ou 5 falhas), que é buscado de novo na próxima execução
    periodos = [periodo for periodo in result.get("periodos") if periodo.get("data_de_inicio")]
    if not periodos and not inativo:
        motivo = result.get("periodos")[0].get("observacao") if result.get("periodos") else "5 tentativas sem sucesso."
        logging.warning(f"Nenhum período aquisitivo lido para o vínculo {result.get('vinculo')} do CPF {result.get('cpf')} (vinculo_id {vinculo_id}): {motivo}")
        return

    try:

        # Troca as férias do vínculo inativo por uma linha só, com tipo "inativo", que o tira das próximas buscas
        if inativo:
            Ferias.query.filter(Ferias.vinculo_id == vinculo_id).delete()
            db.session.add(Ferias(vinculo_id=vinculo_id, parcela=0, tipo="inativo"))
            db.session.commit()
            logging.info(f"Vínculo {result.get('vinculo')} do CPF {result.get('cpf')} (vinculo_id {vinculo_id}) gravado como inativo.")
            return

        # Busca de uma vez só as férias que o vínculo já tem no banco
        ferias_db = {
            (ferias.inicio_aquisitivo, ferias.inicio_gozo, ferias.parcela, ferias.tipo): ferias
            for ferias in Ferias.query.filter(Ferias.vinculo_id == vinculo_id).all()
        }

        # Monta as parcelas do vínculo do período aquisitivo mais antigo para o mais novo, para os ids saírem em ordem
        linhas = []
        for periodo in periodos:
            for gozo in periodo.get("gozos"):
                linhas.append({
                    "inicio_aquisitivo": formatar_data(periodo.get("data_de_inicio")),
                    "fim_aquisitivo": formatar_data(periodo.get("data_de_termino")),
                    "inicio_gozo": formatar_data(gozo.get("data_de_inicio_gozo")),
                    "fim_gozo": formatar_data(gozo.get("data_de_termino_gozo")),
                    "parcela": int(gozo.get("periodo_gozo") or 0),
                    "dias": int(gozo.get("dias_de_gozo")) if gozo.get("dias_de_gozo") else None,
                    "tipo": gozo.get("tipo"),
                    "processo": gozo.get("processo"),
                })
        linhas.sort(key=lambda linha: (linha["inicio_aquisitivo"], linha["parcela"]))

        # Atualiza a parcela que já existe e insere a que falta
        for linha in linhas:
            ferias = ferias_db.get((linha["inicio_aquisitivo"], linha["inicio_gozo"], linha["parcela"], linha["tipo"]))

            if ferias:
                # Atualiza o registro existente
                ferias.fim_aquisitivo = linha["fim_aquisitivo"]
                ferias.fim_gozo = linha["fim_gozo"]
                ferias.dias = linha["dias"]
                ferias.processo = linha["processo"]
                ferias.atualizado_em = datetime.now()

            else:
                # Cria um novo registro
                db.session.add(Ferias(vinculo_id=vinculo_id, **linha))

        # Comita todas as alterações com sucesso
        db.session.commit()

    except Exception as e:
        # Em caso de erro, desfaz tudo o que foi feito na transação corrente
        db.session.rollback()
        logging.error(f"Erro ao gravar as férias do vínculo {result.get('vinculo')} do CPF {result.get('cpf')} (vinculo_id {vinculo_id}): {e}")


def result_writer(result_queue, num_lotes):
    """
    Processo dedicado a escrever no banco de dados dentro do contexto do App.
    """
    # Criamos o contexto do app diretamente dentro do processo filho
    from app.config.config import create_context
    app = create_context()

    # Agora ativamos o contexto normalmente
    with app.app_context():
        try:
            processados = 0
            lotes_concluidos = 0

            # Grava até todos os lotes avisarem que acabaram
            while lotes_concluidos < num_lotes:
                result = result_queue.get()

                if result == "FIM":
                    lotes_concluidos += 1
                    continue

                # Atualiza os dados do banco usando SQLAlchemy
                atualizar_db(result)

                # Registra o progresso a cada 500 vínculos
                processados += 1
                if processados % 500 == 0:
                    logging.info(f"{processados} vínculos gravados.")

            logging.info(f"Gravação das férias finalizada. {processados} vínculos processados.")

        finally:
            # Remove a sessão ao finalizar o processo
            db.session.remove()


def buscar_ferias():
    """
    Encapsula o fluxo de extração de dados e multiprocessamento, para possibilidade de import.
    """
    # Importação interna para evitar o Circular Import
    from app.config.config import create_context

    # Cria o contexto do app principal apenas para buscar os registros iniciais
    app = create_context()

    with app.app_context():
        # Traz os registros do banco
        logging.info("Carregando dados de vínculos ativos para a busca de férias.")
        chunks = buscar_registros_db()

        result_queue = Queue()
        writer_process = Process(target=result_writer, args=(result_queue, len(chunks)))
        writer_process.start()

        # Inicia o restante dos processos que extraem os dados
        logging.info(f"Iniciando busca de férias de {sum(len(chunk) for chunk in chunks)} vínculos.")
        processes = []
        for chunk in chunks:
            p = Process(target=buscar_periodos, args=(chunk, result_queue))
            processes.append(p)
            p.start()

        # A gravação termina quando todos os lotes avisam que acabaram
        writer_process.join()

        # Encerra o processo de busca que travou ao fechar o navegador
        for p in processes:
            p.join(timeout=60)
            if p.is_alive():
                logging.warning("Um processo de busca de férias travou ao fechar o navegador e foi encerrado.")
                p.terminate()

        # Marca a data da última atualização da tabela
        set_ultima_atualizacao("SGDP_FERIAS")

    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":

    buscar_ferias()
