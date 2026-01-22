# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime, date
import calendar
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
import numpy as np
from sqlalchemy import func

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Referencia import Referencia
from app.models.base.Ocorrencia import Ocorrencia

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Filtrar os servidores modulados como vigia
        df = pd.read_sql(f"""
            SELECT
                v.id AS vinculo_id,
                v.vinculo,
                s.cpf,
                s.nome,
                m.funcao_id AS codigo_funcao,
                f.descricao AS descricao_funcao,
                v.situacao_vinculo,
                c.descricao As cargo
            FROM SGDP_VINCULOS v
            INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
            INNER JOIN SGDP_MODULACOES m ON m.vinculo_id = v.id
            INNER JOIN SGDP_FUNCOES f ON f.id = m.funcao_id
            INNER JOIN SGDP_CARGOS c ON c.id = v.cargo_id
            WHERE (v.data_fim IS NULL OR v.data_fim > GETDATE())
            AND m.data_retirada IS NULL
            AND (m.funcao_id = 29 OR m.funcao_id = 735)
            """, db.engine)
        
        # Busca os afastamentos do mês anterior
        referencia_afastamentos = Referencia.query.filter(Referencia.mes == 12, Referencia.ano == 2025).first() # Afastamentos mes anterior
        referencia_faltas = '2026-1' # faltas lançadas no mes corrente
        mes = referencia_afastamentos.mes
        ano = referencia_afastamentos.ano
        num_days = calendar.monthrange(ano, mes)[1]
        primeiro_dia = date(ano, mes, 1)
        ultimo_dia = date(ano, mes, num_days)
        for i in df.index:
            cpf = df.at[i, 'cpf']
            vinculo_id = df.at[i, 'vinculo_id'].item()

            # Filtra ocorrências de afastamento válidas
            ocorrencias = Ocorrencia.query\
                .filter(Ocorrencia.vinculo_id == vinculo_id,
                        Ocorrencia.grupo_de_ocorrencia == "Afastamento", 
                        Ocorrencia.data_de_invalidacao.is_(None),
                        Ocorrencia.data_de_inicio <= ultimo_dia, Ocorrencia.data_de_termino >= primeiro_dia).all()
            
            # Conta a quantidade de dias afastado no mês
            dias_unicos = set()
            for ocorrencia in ocorrencias:
                data_de_inicio = ocorrencia.data_de_inicio if ocorrencia.data_de_inicio > primeiro_dia else primeiro_dia
                data_de_termino = ocorrencia.data_de_termino if ocorrencia.data_de_termino < ultimo_dia else ultimo_dia
                data_atual = data_de_inicio
                while data_atual <= data_de_termino:
                    dias_unicos.add(data_atual)
                    data_atual += pd.Timedelta(days=1)
            dias_afastado = len(dias_unicos)

            # Busca as faltas lançadas no mês
            faltas = Ocorrencia.query\
                .filter(Ocorrencia.vinculo_id == vinculo_id,
                        Ocorrencia.data_de_invalidacao.is_(None),
                        Ocorrencia.tipo_de_ocorrencia == "Falta",
                        func.format(Ocorrencia.data_da_transacao, 'yyyy-MM') == referencia_faltas).count()
            
            logging.info(f"Processando CPF {cpf} - Vínculo ID {vinculo_id} - Faltas: {faltas} - Dias afastado: {dias_afastado}")
            df.at[i, 'faltas'] = faltas
            df.at[i, 'dias_afastado'] = dias_afastado
            
        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)