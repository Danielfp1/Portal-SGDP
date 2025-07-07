# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================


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
                            vinculo.situacao_vinculo AS tipo_colaborador,
                            servidor.cpf,
                            servidor.nome,
                            FORMAT(servidor.data_nascimento, 'dd/MM/yyyy') AS data_nascimento,
                            servidor.sexo AS genero,
                            (SELECT contato.contato FROM SGDP_CONTATOS contato WHERE contato.servidor_id = servidor.id AND tipo_contato = 'Telefone primário') AS telefone_celular,
                            cargo.descricao AS cargo,
                            funcao.descricao AS funcao,
                            funcao.classificacao,
                            unidade.nome_analitico,
                            FORMAT(vinculo.data_inicio, 'dd/MM/yyyy') AS inicio_vinculo
                        FROM SGDP_VINCULOS vinculo
                        JOIN SGDP_MODULACOES modulacao ON modulacao.vinculo_id = vinculo.id
                        JOIN SGDP_FUNCOES funcao ON funcao.id = modulacao.funcao_id
                        JOIN SGDP_SERVIDORES servidor ON servidor.id = vinculo.servidor_id
                        JOIN SGDP_CARGOS cargo ON vinculo.cargo_id = cargo.id
                        JOIN SGDP_CARGOS_GRUPOS grupo_cargo ON grupo_cargo.id = cargo.cargos_grupos_id
                        JOIN SGDP_UNIDADES unidade ON unidade.id = vinculo.unidade_id
                        JOIN SGDP_COORDENACOES_REGIONAIS coordenacao_regional ON coordenacao_regional.id = unidade.coordenacao_regional_id
                        WHERE
                                (modulacao.data_retirada IS NULL OR modulacao.data_retirada >= GETDATE()) 
                            AND
                                (vinculo.vinculo IS NOT NULL AND (vinculo.data_fim IS NULL OR vinculo.data_fim > GETDATE()))
                            AND
                                unidade.mdl IN (7985, 18289)
                        """, db.engine, dtype="str")

        df.to_excel("relatorio.xlsx", index=False)
