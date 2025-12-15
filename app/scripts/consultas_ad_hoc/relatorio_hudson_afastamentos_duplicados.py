# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import sys
import os

# Imports de terceiros
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.Unidade import Unidade
from app.models.base.Modulacao import Modulacao
from app.models.base.Funcao import Funcao

def unidades_vigias():

    # Query que busca os vigias nas determinadas unidades
    sql = f"""SELECT
                cr.nome as coordenacao_regional,
                u.nome_folha as lotacao,
                v.vinculo,
                s.cpf,
                s.nome,
                o.identificador,
                o.tipo_de_ocorrencia,
                o.grupo_de_ocorrencia,
                o.data_de_inicio,
                o.data_de_termino,
                o.data_de_invalidacao,
                o.dados_da_invalidacao
            FROM SGDP_VINCULOS v
            INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
            INNER JOIN SGDP_OCORRENCIAS o ON o.vinculo_id = v.id
            LEFT JOIN SGDP_UNIDADES u ON v.unidade_id = u.id
            INNER JOIN SGDP_COORDENACOES_REGIONAIS cr ON cr.id = u.coordenacao_regional_id
            WHERE o.grupo_de_ocorrencia = 'Afastamento'
                AND o.data_de_invalidacao IS NULL
                AND EXISTS (
                    SELECT 1 FROM SGDP_OCORRENCIAS o2 
                    WHERE o2.vinculo_id = o.vinculo_id
                        AND o2.tipo_de_ocorrencia = o.tipo_de_ocorrencia
                        AND o2.identificador <> o.identificador
                        AND o2.data_de_invalidacao IS NULL
                        AND o2.data_de_inicio = o.data_de_inicio
                        AND o2.data_de_termino = o.data_de_termino
                );
        """

    # Executa o sql e coloca em um DataFrame
    ocorrencias = pd.read_sql(sql, db.engine)

    # Exporta uma planilha
    ocorrencias.to_excel("relatorio.xlsx", index=False)


if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        unidades_vigias()