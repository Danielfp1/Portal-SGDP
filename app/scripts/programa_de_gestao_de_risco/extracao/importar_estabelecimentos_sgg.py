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
import pandas as pd
import numpy as np
import logging

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_gestao_de_riscos.Estabelecimento import Estabelecimento
from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados com o Pandas
        df = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\Gestão de riscos - SGG\SEDUC UNIDADES COM CODIGO.xlsx", dtype='str')
        
        # Substitui valores nulos por strings vazias
        df = df.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

        # Iterate sobre as linhas do DataFrame e adiciona os dados na tabela de estabelecimentos
        for row in df.itertuples():
            
            # Busca a unidade correspondente ao MDL
            unidade = Unidade.query.filter_by(mdl=row.mdl).first()
            if not unidade:
                logging.error(f"Unidade com MDL {row.mdl} não encontrada.")
                continue
            
            # Busca se já existe um estabelecimento com o mesmo código SGG
            estabelecimento = Estabelecimento.query.filter_by(unidade_id=unidade.id).first()
            if estabelecimento:
                logging.info(f"Estabelecimento já existe para a unidade com MDL {unidade.mdl}.")
                continue

            # Cria um novo estabelecimento
            estabelecimento = Estabelecimento(
                unidade_id=unidade.id,
                tipo_logradouro=row.tipo_logradouro,
                logradouro=row.logradouro,
                numero=row.numero,
                complemento=row.complemento,
                bairro=row.bairro,
                cep=row.cep,
                quadra=row.quadra,
                lote=row.lote,
                municipio=row.municipio,
                codigo_sgg=row.codigo,
                codigo_rh=row.codigo_rh,
                atualizado_em=datetime.now(),
                criado_em=datetime.now())
            estabelecimento.save()
            logging.info(f"Estabelecimento MDL: {row.mdl} - SGG: {row.codigo} adicionado com sucesso.")