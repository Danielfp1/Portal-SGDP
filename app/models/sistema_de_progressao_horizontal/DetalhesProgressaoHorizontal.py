from typing import Optional, List, Optional, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean, Integer
from app.config.db import db
from datetime import datetime, date

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Referencia import Referencia
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal

class DetalhesProgressaoHorizontal(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROGRESSAO_HORIZONTAL_DETALHES'

    id:                         Mapped[int] = mapped_column(primary_key=True)
    ph_id:                      Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_HORIZONTAL.id")) # Id referente a
    vinculo_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    ocorrencia_id:              Mapped[int] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id")) # Id referente à ocorrência provido da tabela SGDP_OCORRENCIAS.
    detalhes:                   Mapped[Optional[dict]] = mapped_column(db.JSON) # Dados da consulta interna da ocorrência.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    progressaohorizontal: Mapped["ProgressaoHorizontal"] = db.relationship("ProgressaoHorizontal")
    ocorrencia:         Mapped["Ocorrencia"] = db.relationship("Ocorrencia")
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo")