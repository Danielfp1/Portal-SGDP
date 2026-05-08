# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
# Imports padrões
import logging
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Pega o arquivo que contém os candidatos rescindidos a pedido
        arquivo = r"C:\Users\06343161171\Desktop\Servidores_p_excluir_convocacao.xlsx"
        
        # Inicia o DF em uma variavel
        df_pss_a_pedido = pd.read_excel(arquivo)
        # df_pss_a_pedido = df_pss_a_pedido[df_pss_a_pedido["observacao"] == 'teste']

        contador = 0

        for i, row in df_pss_a_pedido.iterrows():
            contador += 1
            solicitacao_id = row['solicitacao_id']
            inscricao_id = row['inscricao_id']
            
            logging.info(f"Executando a convocação {contador}/{len(df_pss_a_pedido)}")

            solicitacao = Solicitacao.query.filter(Solicitacao.id==solicitacao_id).first()
            solicitacao.status_id = 2

            convocacao = Convocacao.query.filter(Convocacao.solicitacao_id == solicitacao_id).delete()

            db.session.commit() 