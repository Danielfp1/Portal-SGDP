# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Encontra os servidores cuja única função ativa é a 439
        df = pd.read_sql("""
                        SELECT  s.cpf,
                                v.vinculo,
                                m.funcao_id,
                                o.tipo_de_ocorrencia,
                                o.data_de_inicio,
                                o.data_de_termino,
                                o.data_de_invalidacao,
                                o.dados_da_invalidacao
                        FROM    SGDP_SERVIDORES  s
                        JOIN    SGDP_VINCULOS    v ON v.servidor_id = s.id
                        JOIN    SGDP_MODULACOES  m ON m.vinculo_id = v.id
                        JOIN    SGDP_OCORRENCIAS o ON o.vinculo_id = v.id

                        -- Função ativa
                        WHERE   (v.data_fim      IS NULL OR v.data_fim      > GETDATE())
                        AND   (m.data_retirada IS NULL OR m.data_retirada > GETDATE())
                        AND   m.funcao_id = 439

                        -- Busca a ocorrência de gratificação ativa
                        AND  o.tipo_de_ocorrencia = 'Gratificação de Estímulo à Efetiva Regência de Classe – GEERC'
                        AND (o.data_de_termino IS NULL OR o.data_de_termino > GETDATE())
                        AND o.data_de_invalidacao IS NULL
                         
                        -- Verifica se possui outra função
                        AND  NOT EXISTS (
                                SELECT 1
                                FROM   SGDP_MODULACOES m2
                                WHERE  m2.vinculo_id = v.id
                                AND (m2.data_retirada IS NULL OR m2.data_retirada > GETDATE())
                                AND  m2.funcao_id <> 439);
                        """, db.engine)

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)