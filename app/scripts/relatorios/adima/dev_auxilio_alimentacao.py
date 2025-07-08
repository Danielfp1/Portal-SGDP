# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import sys
import os

# Imports de terceiros
from sqlalchemy import func
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.base.CargoGrupo import CargoGrupo

def levantamento_dev_auxilio_alimentacao():
    """
    Levanta os dados de devoluçao de auxílio alimentação dos servidores.
    """
    
    try:
        # Rubricas de dev de auxílio alimentção
        rubricas = [
            1101148, 1101048, 1101049, 1100586, 1100771, 1101042,
            1100869, 1101034, 1100898, 1100587, 1100874, 1100331,
            1100905, 1101072, 1101130, 1101161, 1101070, 1100934,
            1101176, 1101145, 1100514, 1100981, 1100879, 1100880
        ]

        # Referências de 1/2025 - 4/2025
        id_referencias = [2, 3, 4, 5]

        # Busca todos os vinculos que devolveram o auxilio alimentação
        sub_rubricas = db.session.query(
            RubricaVinculo.id.label("id"),
            RubricaVinculo.referencia_id.label("referencia_id"),
            RubricaVinculo.vinculo_id.label("vinculo_id"),
            RubricaVinculo.rubrica_id.label("rubrica_id"),
            RubricaVinculo.valor.label("valor"),
            CargoGrupo.tipo.label("tipo")
        ).join(
            Vinculo, RubricaVinculo.vinculo_id == Vinculo.id
        ).join(
            Cargo, Vinculo.cargo_id == Cargo.id
        ).join(
            CargoGrupo, Cargo.cargos_grupos_id == CargoGrupo.id
        ).filter(
            RubricaVinculo.rubrica_id.in_(rubricas), 
            RubricaVinculo.referencia_id.in_(id_referencias)
        )\
        .subquery("sub_rubricas")
        
        # Faz o agrupamento por referência e tipo de cargo
        consulta_final = db.session.query(
            sub_rubricas.c.referencia_id,
            func.sum(sub_rubricas.c.valor).label("total_valor"),
            sub_rubricas.c.tipo,
            func.count(sub_rubricas.c.vinculo_id)
        ).group_by(
            sub_rubricas.c.referencia_id,
            sub_rubricas.c.tipo
        ).all()

        # Converte para DataFrame
        df = pd.DataFrame(consulta_final, columns=["Referencia", "Valor", "Tipo Cargo", "Qtd. Servidores"])

        # Salva em planilha Excel
        df.to_excel(r"C:\Users\06343161171\Documents\LevantamentoDevAuxilioAlimentacao.xlsx", index=False)
        
    except Exception as e:
        pass
    
if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        levantamento_dev_auxilio_alimentacao()