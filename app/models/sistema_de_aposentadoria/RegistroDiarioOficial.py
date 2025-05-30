# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de Atualizacao
# =================================================================================================================================================================

class RegistroDiarioOficial(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_APOSENTADORIA_REGISTRO_DIARIO_OFICIAL'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    tipo_de_registro:                   Mapped[str] = mapped_column(String(50))
    data_oficial:                       Mapped[date] = mapped_column()
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now())
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now())

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                             Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='registro_diario_oficiais')
