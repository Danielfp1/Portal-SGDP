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
# Model de SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO
# =================================================================================================================================================================

class FaltasMesAno(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_RELATORIO_FALTAS_MES_ANO"

    # Colunas da tabela
    id:             Mapped[int] = mapped_column(primary_key=True)
    mes_ano:        Mapped[str] = mapped_column(String(10))
    criado_em:      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.