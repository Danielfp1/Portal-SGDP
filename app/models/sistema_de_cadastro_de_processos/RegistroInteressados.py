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
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class RegistroInteressados(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_REGISTRO_INTERESSADOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo:                       Mapped[int] = mapped_column(String(255)) # Assunto do processo.
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    nome_interessado_sei:           Mapped[Optional[str]] = mapped_column(String(255)) # Nome do interessado no SEI.
    sigla_interessado_sei:          Mapped[Optional[str]] = mapped_column(String(255)) # Sigla do interessado no SEI.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

    tipo_aposentadoria:             Mapped[str] = mapped_column(String(255)) # Tipo de aposentadoria do interessado.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='sei_interessados', foreign_keys=[vinculo_id])