from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.Tipada import Tipada

# =================================================================================================================================================================
# Model especificação de Entidades
# =================================================================================================================================================================

class Variavel(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_VARIAVEIS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tipada: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_TIPADAS.id"))
    
    variacao: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    valor_variavel: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    obs: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    possui_reducao: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=False)
    
    # Controle
    status_inativa: Mapped[bool] = mapped_column(Boolean, default=False) # Indica se a FC/Grat está inativa (não deve ser mais usada)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    tipada: Mapped["Tipada"] = relationship("Tipada", back_populates="variaveis")