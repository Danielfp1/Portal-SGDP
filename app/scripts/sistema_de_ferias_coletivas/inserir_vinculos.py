# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para inserir os vínculos de servidores na tabela de vinculos ferias coletivas."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros 

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.base.Modulacao import Modulacao
from app.models.base.Funcao import Funcao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        try:
            # O correto seria acrescentar uma flag na tabela de funcoes para indicar que a função tem direito a férias coletivas
            # Funcões que que tem direito a férias coletivas
            #funcoes = [48,60,63,66,67,99,100,4,10,31,32,153,157,337,353,396,461,527,621,658,666,677,692,694,709,711,714,720,730,747,44,588,708,716,729,35,53,439,36,366,619,722]

            # Cargos que tem direito a férias coletivas
            cargos = [1,1838,1906,2,2175,2194,2304,2329,2403,2406,2416,2433,2548,2580,2611,2684,2690,2692,2753,2770,2804,2959,3,3018,3163,3165,3168,3289,3290,3420,3438,3448,3581,3584,4,458,491,5,516,6,7,8,898,967,968,515,3879,3736]

            # Faz a consulta com os vinculos que tem direito a férias coletivas
            query = Vinculo.query\
                .join(Cargo, Cargo.id == Vinculo.cargo_id)\
                .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
                .join(Funcao, Funcao.id == Modulacao.funcao_id)\
                .filter(Cargo.id.in_(cargos))\
                .filter(Vinculo.data_fim.is_(None))\
                .all()
            
            # Insere em uma lista de VinculosFeriasColetivas os vínculos que tem direito a férias coletivas
            vinculos_ferias_coletivas = [
                VinculosFeriasColetivas(
                    vinculo_id = vinculo.id,
                    ano = datetime.now().year,
                    analise_inicial = False,
                    analise_cre = False,
                    analise_final = False,
                )
                for vinculo in query
            ]
            
            # Adciona os vínculos na sessão do banco de dados
            db.session.add_all(vinculos_ferias_coletivas) 
            db.session.commit()

            print("Vínculos inseridos com sucesso!")
        except Exception as e:
            # Caso ocorra algum erro, desfaz as alterações no banco de dados
            db.session.rollback()

            # loga o erro no terminal
            logging.error(f"Erro ao inserir os vinculos: {e}")
            
        