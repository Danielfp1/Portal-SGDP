# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
    
# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS
# =================================================================================================================================================================

class Encaminhamento(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS"

    # Colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    nivel_analise:          Mapped[int] = mapped_column()
    unidade_lotacao_id:     Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"))
    unidade_superior_id:    Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"))
    vinculo_chefia_id:      Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id"))

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade_lotacao:        Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_lotacao_id], back_populates="encaminhamento_lotacao")
    unidade_superior:       Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_superior_id], back_populates="encaminhamento_superior")
    vinculo_chefia:         Mapped["Vinculo"] = db.relationship("Vinculo", back_populates="encaminhamento")