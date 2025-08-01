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

def descobrir_vigias_unidade():
    
    pass