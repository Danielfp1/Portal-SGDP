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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
import logging

# Imports locais
from app.config.config import create_context
from app.config.db import db

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados com o Pandas
        df_sgg = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Gestão de riscos - SGG\SGG ESTABELECIMENTOS.xlsx", dtype='str')
        df_seduc = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Gestão de riscos - SGG\SEDUC UNIDADES.xlsx", dtype='str')

        # Gera um novo df para buscar o código no df_sgg cruzando nome e municipio
        for row in df_seduc.itertuples():

            # Busca o código no df_sgg cruzando nome e município
            sgg = df_sgg.loc[(df_sgg['Nome Fantasia/Apelido'] == row.nome_folha) & (df_sgg['Cidade'] == row.municipio)]
            
            if sgg.empty:

                # Tenta buscar pelo CEP se não encontrar pelo nome e município
                logging.warning(f"Nenhum resultado encontrado para {row.nome_folha} em {row.municipio}. Tentando buscar pelo CEP.")
                sgg = df_sgg.loc[df_sgg['CEP'] == row.cep]

                if sgg.empty:
                    logging.warning(f"Nenhum resultado encontrado para {row.nome_folha} com CEP {row.cep}.")
                    continue
            
            if len(sgg) > 1:
                logging.warning(f"Mais de um resultado encontrado para {row.nome_folha} em {row.municipio}.")
                continue
            
            codigo = sgg.iloc[0]['Código']
            codigo_rh = sgg.iloc[0]['Codigo RH']
            df_seduc.at[row.Index, 'codigo'] = codigo
            df_seduc.at[row.Index, 'codigo_rh'] = codigo_rh

        # Exporta o DataFrame atualizado para um novo arquivo Excel
        df_seduc.to_excel("unidades_seduc.xlsx", index=False)