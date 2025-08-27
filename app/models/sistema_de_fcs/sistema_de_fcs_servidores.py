from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean
from app.config.db import db
from datetime import datetime, date

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de FCs Servidores
# =================================================================================================================================================================

class FCsServidor(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_SERVIDORES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    fc_id:                      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_RAMIFICADO.id")) # Id referente a FC do vínculo relacionado.
    rubrica_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS_VINCULOS.id")) # Rubrica do vinculo
    data_de_inicio:             Mapped[Optional[date]] = mapped_column() # Data de início da FC no vínculo
    data_fim_fc:                Mapped[Optional[date]] = mapped_column() # Data de término da FC no vínculo      
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# # =================================================================================================================================================================

# # Goiastec não fica Gratificação

    fc_ramificada:              Mapped["FCsRamificadas"] = db.relationship("FCsRamificadas", back_populates='fcs_servidores')
    rubrica_vinculo:            Mapped["RubricaVinculo"] = db.relationship("RubricaVinculo", back_populates='fcs_servidores')
    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='fcs_servidores')
