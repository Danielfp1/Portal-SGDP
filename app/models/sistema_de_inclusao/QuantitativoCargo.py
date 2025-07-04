# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, or_
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.sistema_de_inclusao.Vaga import Vaga

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class QuantitativoCargo(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_INCLUSAO_QUANTITATIVOS_CARGOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    cargo_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    qtd:                        Mapped[int] = mapped_column()
    observacao:                 Mapped[Optional[str]] = mapped_column(String(100))
    extinto:                    Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o cargo já foi extinto
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    cargo:           Mapped["Cargo"] = db.relationship("Cargo")
    vagas:           Mapped[List["Vaga"]] = db.relationship("Vaga", back_populates='quantitativos')