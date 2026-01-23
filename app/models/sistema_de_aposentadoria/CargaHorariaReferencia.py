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
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    
# =================================================================================================================================================================
# Model de Atualizacao
# =================================================================================================================================================================

class CargaHorariaReferencia(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id'))
    vinculo_id:                         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    ch:                                 Mapped[Optional[float]] = mapped_column() # Coluna CH CÁLCULO do arquivo geral da folha.
    cargo_id:                           Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    letra:                              Mapped[Optional[str]] = mapped_column(String(1))
    vencimento:                         Mapped[Optional[float]] = mapped_column()
    licenca:                            Mapped[Optional[str]] = mapped_column(String(3))
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    referencia:                          Mapped["Referencia"] = db.relationship("Referencia", back_populates='cargas_horarias_referencias')
    vinculo:                             Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='cargas_horarias_referencias')
    cargo:                               Mapped[Optional["Cargo"]] = db.relationship("Cargo", back_populates='cargas_horarias_referencias')