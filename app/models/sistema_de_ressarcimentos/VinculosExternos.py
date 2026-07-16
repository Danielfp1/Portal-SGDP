# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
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
    from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class VinculosExternos(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_RESSARCIMENTOS_VINCULOS_EXTERNOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo:                        Mapped[str] = mapped_column(String(10), unique=True, nullable=True)  # Vínculo do servidor externo.
    cpf:                            Mapped[int] = mapped_column(String(14)) # CPF do servidor externo.
    nome:                           Mapped[str] = mapped_column(String(100)) # Nome do servidor externo.
    cargo:                          Mapped[str] = mapped_column(String(100)) # Cargo do vínculo.
    lotacao:                        Mapped[str] = mapped_column(String(100)) # Lotação do vínculo.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    cessao_externos:      Mapped[List["CessaoVinculos"]] = db.relationship("CessaoVinculos", back_populates='vinculo_externos')