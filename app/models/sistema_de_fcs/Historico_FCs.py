from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date, datetime
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.sistema_de_fcs.Detalhes import Detalhes
    from app.models.sistema_de_fcs.Geral import Geral
    from app.models.sistema_de_fcs.Tipada import Tipada
    from app.models.sistema_de_fcs.Variavel import Variavel
    from app.models.sistema_de_fcs.Base import Base

# =================================================================================================================================================================
# Model do histórico de uma vaga (servidor que ocupou, datas de início e fim, etc)
# =================================================================================================================================================================

class Historico_FCs(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_HISTORICO_FCS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    id_detalhes: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES.id"), unique=True)
    id_rubrica_vinculo: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS_VINCULOS.id"), nullable=True)
    id_geral: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_GERAIS.id"))
    id_tipada: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_TIPADAS.id"))
    id_variavel: Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_VARIAVEIS.id"), nullable=True)
    
    # Controle
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    
# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    detalhes: Mapped["Detalhes"] = relationship("Detalhes", backref="historicos")
    rubrica_vinculo: Mapped[Optional["RubricaVinculo"]] = relationship("RubricaVinculo", backref="historicos")
    geral: Mapped["Geral"] = relationship("Geral", backref="historicos")
    tipada: Mapped["Tipada"] = relationship("Tipada", backref="historicos")
    variavel: Mapped[Optional["Variavel"]] = relationship("Variavel", backref="historicos")