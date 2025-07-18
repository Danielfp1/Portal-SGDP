# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para gerar um relatório geral."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
from sqlalchemy import text

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_frequencia.Devolucao import Devolucao

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_ocorrencias():
    """
    Função para obter as funções do banco de dados.
    """

    df = pd.read_sql(f"""
        SELECT
            v.vinculo,
            s.cpf,
            s.nome,
            d.identificador,
            FORMAT(d.data_da_transacao, 'dd/MM/yyyy') AS data_da_transacao,
            FORMAT(d.data_de_inicio, 'dd/MM/yyyy') AS data_de_inicio,
            FORMAT(d.data_de_termino, 'dd/MM/yyyy') AS data_de_termino,
            -- valor da rubrica de alimentacao
            (SELECT rv.valor 
            FROM SGDP_RUBRICAS_VINCULOS rv 
            JOIN SGDP_RUBRICAS r ON r.id = rv.rubrica_id 
            WHERE rv.vinculo_id = v.id 
            AND r.nome_abreviado = 'AUX. ALIMENTACAO - SEDUC - AUT.') AS valor_alimentacao,
            -- valor da rubrica de GDPI
            (SELECT rv.valor 
            FROM SGDP_RUBRICAS_VINCULOS rv 
            JOIN SGDP_RUBRICAS r ON r.id = rv.rubrica_id 
            WHERE rv.vinculo_id = v.id 
            AND r.nome_abreviado = 'GRAT. DED. PLENA INTEGRAL - GDPI - LEI 21.316/2022 - DEC. JUD.') AS valor_gdpi,
            -- valor da rubrica de GEERC
            (SELECT rv.valor 
            FROM SGDP_RUBRICAS_VINCULOS rv 
            JOIN SGDP_RUBRICAS r ON r.id = rv.rubrica_id 
            WHERE rv.vinculo_id = v.id 
            AND r.nome_abreviado = 'GRAT. ESTIMULO EFETIVA REGENCIA DE CLASSE - GEERC') AS valor_geerc,
            -- valor da rubrica de GRATCP
            (SELECT rv.valor 
            FROM SGDP_RUBRICAS_VINCULOS rv 
            JOIN SGDP_RUBRICAS r ON r.id = rv.rubrica_id 
            WHERE rv.vinculo_id = v.id 
            AND r.nome_abreviado = 'GRAT. COORDENACAO PEDAGOGICA - GRATCP') AS valor_gratcp
        FROM SGDP_VINCULOS v
        JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
        JOIN SGDP_SISTEMA_FREQUENCIA_DEVOLUCOES d ON d.vinculo_id = v.id
        WHERE 
            d.status = 'Pendente de cálculo'
    """, con=db.engine)

    df.to_excel('relatorio.xlsx')


if __name__ == "__main__":
    """
    Executa a função principal quando o script é executado diretamente.
    """
    app = create_context()
    with app.app_context():
        atualizar_ocorrencias()
