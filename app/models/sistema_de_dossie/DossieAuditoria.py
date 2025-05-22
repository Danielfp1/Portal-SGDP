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
    from app.models.sistema_de_dossie.Dossie import Dossie

# =================================================================================================================================================================
# Model de Dossie
# =================================================================================================================================================================

class DossieAuditoria(db.Model):
    # Define o nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_DOSSIE_AUDITORIAS"

    # Define as colunas da tabela
    id:             Mapped[int] = mapped_column(primary_key=True)                                        # id
    codid:          Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DOSSIE_DOSSIES.id"))                                                        # id estrangeiro com a tabela Dossie.
    de:             Mapped[str] = mapped_column(String(15))                                              # Campo e dados originais.
    para:           Mapped[str] = mapped_column(String(255))                                             # Campo e dados auterados.
    por:            Mapped[str] = mapped_column(String(15))                                              # Quem fez a alteração User, qual PC, e usuario logado no PC.
    data_log:       Mapped[str] = mapped_column(String(15))                                              # Data e hora da alteração.
    ataulizado_em:  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now())    # Data e hora da última atualização do registro.
    criado_em:      Mapped[datetime] = mapped_column(default=datetime.now())                             # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    dossie: Mapped["Dossie"] = db.relationship("Dossie", back_populates='dossie_auditoria')