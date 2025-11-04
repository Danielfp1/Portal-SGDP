from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.Especifica import Especifica
    from app.models.sistema_de_fcs.Tipada import Tipada

# =================================================================================================================================================================
# Model de Entidade Geral do Sistema de FCs e Gratificações
# =================================================================================================================================================================

class Geral(db.Model):
    # Nome da tabela no banco
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_GERAIS'

    # PK
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Dados
    nome: Mapped[str] = mapped_column(String(200), nullable=False)  # Nome geral da FC/Gratificação
    tabela_referente: Mapped[str] = mapped_column(String(50), nullable=False)  # Tabela de origem
    qtde_esperada_vagas: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    valor_total_esperado: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Controle
    status_inativa: Mapped[bool] = mapped_column(Boolean, default=False)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================
    
    especificas: Mapped[List["Especifica"]] = relationship("Especifica", back_populates="geral")
    tipadas: Mapped[List["Tipada"]] = relationship("Tipada", back_populates="geral")