# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP

# =================================================================================================================================================================
# Model de ProcessoLpStatus
# =================================================================================================================================================================

# Seed previsto: Análise SUPLIC, Análise CORSET, Consta PAD, Análise GEMOS,
# Ficha de análise, Análise Secretária, Indeferido, Despacho Concessório, RH NET,
# Despacho conclusivo, Finalizado.


class ProcessoLpStatus(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_LP_PROCESSOS_STATUS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    status:                         Mapped[str] = mapped_column(String(50))  # Status do processo LP. Exemplo: Análise SUPLIC, Ficha de análise, Finalizado.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processos:                      Mapped[List["ProcessoLP"]] = db.relationship("ProcessoLP", back_populates="status")
