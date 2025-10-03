from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.Vaga import Vagas
    from app.models.sistema_de_fcs.Ramificada import Ramificada
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Funcao import Funcao
    from app.models.base.Cargo import Cargo
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model do histórico de uma vaga (servidor que ocupou, datas de início e fim, etc)
# =================================================================================================================================================================

class Historico_Vagas(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_HISTORICO_VAGAS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_vaga: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_VAGAS.id"))
    id_ramificada: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_RAMIFICADAS.id"), nullable=True)
    id_rubrica_vinculo: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS_VINCULOS.id"), nullable=True)
    id_funcao: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_FUNCOES.id"), nullable=True)
    id_cargo: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_CARGOS.id"), nullable=True)
    id_ocorrencia: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id"), nullable=True)
    id_unidade: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"), nullable=True)
    
    # Controle
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    
# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    rubrica_vinculo: Mapped[Optional["RubricaVinculo"]] = db.relationship("RubricaVinculo")
    ocorrencia: Mapped[Optional["Ocorrencia"]] = db.relationship("Ocorrencia")
    funcao: Mapped[Optional["Funcao"]] = db.relationship("Funcao", back_populates="historico_vagas")
    cargo: Mapped[Optional["Cargo"]] = db.relationship("Cargo", back_populates="historico_vagas")
    vaga: Mapped["Vagas"] = db.relationship("Vagas", back_populates="historico_vagas")
    ramificada: Mapped[Optional["Ramificada"]] = db.relationship("Ramificada", back_populates="historico_vagas")
    unidade: Mapped[Optional["Unidade"]] = db.relationship("Unidade", back_populates="historico_vagas")