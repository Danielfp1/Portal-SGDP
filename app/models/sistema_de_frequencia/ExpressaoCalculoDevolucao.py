# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    pass

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ExpressaoCalculoDevolucao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_EXPRESSAO_CALCULO_DEVOLUCAO"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    devolucao:                      Mapped[Optional[str]] = mapped_column(String(255))                                        # Devolução do auxílio alimentação, GDPI, GRATCP, etc.
    expressao:                      Mapped[Optional[str]] = mapped_column(String(255))                                        # Expressão para cálculo.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)             # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)                                    # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
