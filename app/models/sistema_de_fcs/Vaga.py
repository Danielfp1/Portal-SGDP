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
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_fcs.Historico_Vaga import Historico_Vagas
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de Vagas que pertencem a uma FC/Gratificação
# =================================================================================================================================================================

class Vagas(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_VAGAS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_especifica: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_ESPECIFICAS.id"))
    id_vinculo_atual:Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id"), nullable=True)
    id_unidade_atual:Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"), nullable=True)
    
    # Dados
    data_criacao: Mapped[datetime] = mapped_column(default=None) # Data de criação da vaga em sentido de início de sua existência. 
    data_ultima_alteracao: Mapped[Optional[datetime]] = mapped_column(default=None) # Data da última alteração nas informações e detalhes internos da vaga.
    descricao: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    obs: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    disponivel: Mapped[bool] = mapped_column(Boolean, default=True) # Indica se a vaga está disponível para ser ocupada.
    excedente: Mapped[bool] = mapped_column(Boolean, default=False) # Indica se a vaga é excedente e foi gerada além da quantia ideal.
    
    # Controle
    status_inativa: Mapped[bool] = mapped_column(Boolean, default=True) # Indica se a vaga foi inativada.
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    
# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    especifica: Mapped["Especifica"] = relationship("Especifica", back_populates="vagas")
    unidade: Mapped[Optional["Unidade"]] = relationship("Unidade")
    vinculo: Mapped["Vinculo"] = relationship("Vinculo", back_populates="vaga")
    historico_vagas: Mapped[List["Historico_Vagas"]] = relationship("Historico_Vagas", back_populates="vaga")
