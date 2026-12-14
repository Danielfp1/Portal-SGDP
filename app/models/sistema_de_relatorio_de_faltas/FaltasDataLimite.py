# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE
# =================================================================================================================================================================

class FaltasDataLimite(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_RELATORIO_FALTAS_DATA_LIMITE"

    # Colunas da tabela
    id:             Mapped[int] = mapped_column(primary_key=True)
    data_limite:    Mapped[str] = mapped_column(String(20))
    criado_em:      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.