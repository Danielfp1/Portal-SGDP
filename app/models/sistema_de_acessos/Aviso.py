# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Sistema import Sistema

# =================================================================================================================================================================
# Model de Acesso
# =================================================================================================================================================================

class Aviso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_AVISOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_SISTEMAS.id')) # Id referente ao sistema provido da tabela de sistemas.
    mensagem:           Mapped[str] = mapped_column() # Mensagem do aviso.
    data_fim:           Mapped[datetime] = mapped_column() # Data de expiração do aviso.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    sistema:            Mapped["Sistema"] = db.relationship('Sistema', back_populates='avisos')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================
