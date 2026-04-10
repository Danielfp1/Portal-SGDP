# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String, Numeric, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_ressarcimentos.Ressarcimento import Ressarcimento
    

class RessarcimentoValores(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__= "SGDP_SISTEMA_RESSARCIMENTOS_VALORES"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ressarcimento_id: Mapped[int] = mapped_column(ForeignKey("SGDP_SISTEMA_RESSARCIMENTOS_RESSARCIMENTOS.id"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    valor: Mapped[float] = mapped_column(Numeric(20,2))
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)

    # =====================================================================
    # Relacionamento
    # =====================================================================
    ressarcimento: Mapped["Ressarcimento"] = db.relationship("Ressarcimento", back_populates="valores")