# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os afastamentos de contratos e exportar para Excel."""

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
from app.models.base.Modulacao import Modulacao
from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados com o Pandas
        df = pd.read_sql("""
                        SELECT
                            v.situacao_vinculo,
                            v.vinculo,
                            s.cpf,
                            s.nome,
                            o.identificador,
                            o.tipo_de_ocorrencia,
                            o.data_de_inicio,
                            o.data_de_termino,
                            DATEDIFF(day, o.data_de_inicio, o.data_de_termino) AS duracao_em_dias
                        FROM SGDP_OCORRENCIAS o
                        JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
                        JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                        WHERE 
                        (v.situacao_vinculo = 'Contratado Temporário' OR v.situacao_vinculo = 'CONTRATO TEMPORÁRIO')
                        AND (v.data_fim IS NULL OR v.data_fim > GETDATE())
                        AND o.grupo_de_ocorrencia = 'Afastamento' 
                        AND o.data_de_termino > GETDATE() 
                        AND DATEDIFF(day, o.data_de_inicio, o.data_de_termino) >= 30
                        AND o.data_de_invalidacao IS NULL
                        """, db.engine)
        
        # Adiciona a CRE em que o servidor está modulado
        for i in df.index:
            
            # Busca a modulação do vínculo
            vinculo = Vinculo.query.filter(Vinculo.vinculo == df.at[i, 'vinculo'].item()).first()
            modulacao = vinculo.modulacoes_ativas[0] if vinculo and vinculo.modulacoes_ativas else None
            
            # Se encontrar a modulação, adiciona a unidade e CRE, senão marca como "NÃO MODULADO"
            if modulacao:
                df.at[i, 'Unidade'] = modulacao.unidade.nome_analitico
                df.at[i, 'CRE'] = modulacao.unidade.coordenacao_regional.nome
            else:
                df.at[i, 'Unidade'] = 'NÃO MODULADO'
                df.at[i, 'CRE'] = 'NÃO MODULADO'
        
        df.to_excel("relatorio.xlsx", index=False)