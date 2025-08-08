# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING
from datetime import datetime

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Referencia import Referencia
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Rubrica import Rubrica
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas


# =================================================================================================================================================================
# Model de RubricaVinculo
# =================================================================================================================================================================

class RubricaVinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS_VINCULOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id')) # Referência da folha de pagamento a que se refere o registro provida da tabela SGDP_REFERENCIAS.
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    rubrica_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_RUBRICAS.id')) # Id referente à rubrica provida da tabela SGDP_RUBRICAS.
    valor:              Mapped[float] = mapped_column() # Valor da rubrica.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    referencia:         Mapped["Referencia"] = db.relationship("Referencia", back_populates='rubricas_vinculos')
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='rubricas_vinculos')
    rubrica:            Mapped["Rubrica"] = db.relationship("Rubrica", back_populates='rubricas_vinculos')
    fcs_ramificadas:    Mapped["FCsRamificadas"] = db.relationship("FCsRamificadas", back_populates='rubrica_vinculo')

