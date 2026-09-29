# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
from datetime import datetime

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.utils.selenium_utils import *
from app.utils.sei_utils import *
from app.utils.db_utils import set_ultima_atualizacao
from app.models.base.ProcessosSEI import ProcessosSEI
from app.config.db import db

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

# Unidade única que este script mantém atualizada. É a cópia adaptada de
# `updates/processos_sei.py`, que percorre todas as unidades a partir de um
# Excel diário; aqui a extração e a escrita no banco ficam restritas a esta sigla.
UNIDADE_SUFOP = "SEDUC/SUFOP-06630"

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _extrair_processos_sufop():
    """
    Extrai, direto do SEI, os processos abertos apenas da unidade SEDUC/SUFOP-06630.

    Diferente do script original (que lê o Excel gerado pelo webscraping diário
    de todas as unidades), esta versão faz o scraping sob demanda de uma única
    unidade, para que o botão "Atualizar" sempre traga dados frescos.
    """

    # Inicia o SEI
    driver = iniciar_chrome(implicit_wait=10)

    try:
        realizar_login_with_credentials(
            driver,
            os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'),
            os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'),
        )

        # Verifica as unidades habilitadas para o usuário
        try:
            unidades = get_unidades_usuario(driver)
        except Exception:
            verificar_por_aviso(driver)
            unidades = get_unidades_usuario(driver)

        # Garante que a unidade da SUFOP está habilitada para o usuário
        siglas = [unidade['sigla'] for unidade in unidades]
        if UNIDADE_SUFOP not in siglas:
            raise RuntimeError(
                f"A unidade {UNIDADE_SUFOP} não está habilitada para o usuário do SEI utilizado."
            )

        # Extrai os processos abertos somente da SUFOP
        processos = buscar_processos_abertos_unidade(driver, UNIDADE_SUFOP)
        logging.info(f"Unidade: {UNIDADE_SUFOP} - Processos abertos: {len(processos)}")

    finally:
        driver.quit()

    # Organiza os dados em um dataframe
    df_processos = pd.DataFrame(processos)
    df_processos['unidade'] = UNIDADE_SUFOP

    return df_processos


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove caracteres indesejados
    df = df.replace(' ', None)
    df = df.replace(np.nan, None)

    # Retorna o DataFrame
    return df


def _ultima_movimentacao(valor):
    """Converte o campo de última movimentação para inteiro, tolerando valores vazios."""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _atualizar_dados(df):
    """Atualiza os dados no banco de dados, restrito à unidade SEDUC/SUFOP-06630."""

    # Define a data de hoje
    data = datetime.now().date()

    # Remove os processos de hoje APENAS da unidade da SUFOP
    processos = ProcessosSEI.query.filter(
        ProcessosSEI.data == data,
        ProcessosSEI.unidade == UNIDADE_SUFOP,
    ).all()
    for processo in processos:
        db.session.delete(processo)

    # Percorre os dados e insere os processos da SUFOP
    for i in df.index:

        processo = ProcessosSEI(
            data=data,
            unidade=UNIDADE_SUFOP,
            processo=df.at[i, 'processo'],
            atribuicao=df.at[i, 'atribuicao'],
            anotacao=df.at[i, 'anotacao'],
            tipo=df.at[i, 'tipo'],
            especificacao=df.at[i, 'especificacao'],
            prioridade=df.at[i, 'prioridade'],
            interessados=df.at[i, 'interessados'],
            observacao=df.at[i, 'observacao'],
            controle_de_prazo=df.at[i, 'controle_de_prazo'],
            para_devolver=df.at[i, 'para_devolver'],
            aguardando_retorno=df.at[i, 'aguardando_retorno'],
            ultima_movimentacao=_ultima_movimentacao(df.at[i, 'ultima_movimentacao']),
            marcadores=df.at[i, 'marcadores'],
        )
        db.session.add(processo)

    # Confirma as alterações no banco de dados
    db.session.commit()

    return len(df.index)


def atualizar_processos_sei_sufop():
    """
    Atualiza no banco de dados os processos abertos do SEI da unidade
    SEDUC/SUFOP-06630. Feito para ser acionado pelo botão "Atualizar" da
    página de Processos SEI do Sistema de Férias.

    Returns:
        dict: Mensagem de sucesso, quantidade de processos e horário da atualização.
    """

    logging.info(f"Extraindo processos abertos da unidade {UNIDADE_SUFOP}.")
    df = _extrair_processos_sufop()

    logging.info("Formatando os dados dos processos.")
    df = _formatar_dados(df)

    logging.info("Atualizando a tabela SGDP_PROCESSOS_SEI (somente SUFOP).")
    quantidade = _atualizar_dados(df)

    # Chave própria para não interferir com o marcador da atualização diária
    # completa (SGDP_PROCESSOS_SEI), que continua responsável por todas as unidades.
    set_ultima_atualizacao("SGDP_PROCESSOS_SEI_SUFOP")

    return {
        "message": "Processos da SUFOP atualizados com sucesso.",
        "quantidade": quantidade,
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
    }
