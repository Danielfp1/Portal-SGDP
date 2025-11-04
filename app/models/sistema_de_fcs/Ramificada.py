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
    from app.models.base.Rubrica import Rubrica
    from app.models.sistema_de_fcs.Historico_Vaga import Historico_Vagas
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas

# =================================================================================================================================================================
# Model de Ocorrência do RHNet
# =================================================================================================================================================================

class Ramificada(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_RAMIFICADAS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_especifica: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_ESPECIFICAS.id"))
    id_rubrica: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS.id"), nullable=True)
    id_ramificada_antiga: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_RAMIFICADO.id"), nullable=True)
    
    # Identificadores
    cod_ocorrencia: Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # Código da ocorrência no RHNet
    cod_fc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # Código da FC/Grat importado do RHNet
    
    # Dados
    fixo: Mapped[bool] = mapped_column(Boolean, default=True) # Indica se a ocorrência é fixa (sempre presente) ou variável
    variavel: Mapped[str] = mapped_column(String(100), nullable=True) # Se não é fixa, guarda a variável referente (VAR 1, VAR 2, etc)
    descricao: Mapped[str] = mapped_column(String(200), nullable=False) # Descrição completa da ocorrência
    valor_unitario: Mapped[Optional[float]] = mapped_column(Float, nullable=True) # Valor específico da ocorrência
    frequencia_alunos: Mapped[Optional[str]] = mapped_column(String(200), nullable=True) # Frequência de alunos para calcular valor da FC/Grat de escola (se aplicável)
    
    # Controle
    status_inativa: Mapped[bool] = mapped_column(Boolean, default=False)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    especifica: Mapped["Especifica"] = relationship("Especifica", back_populates="ramificadas")
    rubrica: Mapped[Optional["Rubrica"]] = relationship("Rubrica")
    historico_vagas: Mapped[List["Historico_Vagas"]] = relationship("Historico_Vagas", back_populates="ramificada")
    ramificada_antiga: Mapped[Optional["FCsRamificadas"]] = relationship("FCsRamificadas", back_populates="ramificada_nova")