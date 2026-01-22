# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Referencia import Referencia
    
# =================================================================================================================================================================
# Model de Atualizacao
# =================================================================================================================================================================

class EstruturaSalarial(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_APOSENTADORIA_ESTRUTURAS_SALARIAIS'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    cargo_id:                           Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    letra:                              Mapped[Optional[str]] = mapped_column(String(1))
    vencimento:                         Mapped[Optional[float]] = mapped_column()
    referencia_id:                      Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id')) # referência_id do vencimento.
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    referencia:                          Mapped["Referencia"] = db.relationship("Referencia", back_populates='estruturas_salariais')
