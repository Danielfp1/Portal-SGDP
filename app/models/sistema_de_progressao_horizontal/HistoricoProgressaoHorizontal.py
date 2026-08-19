from typing import Optional, Optional, TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.config.db import db
from sqlalchemy import String


# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.base.Cargo import Cargo
    from app.models.base.Ocorrencia import Ocorrencia
    

class HistoricoProgressaoHorizontal(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROGRESSAO_HORIZONTAL_HISTORICO'

    id:                         Mapped[int] = mapped_column(primary_key=True)
    ph_id:                      Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_HORIZONTAL.id")) # Id referente a
    referencia_id:              Mapped[int] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id")) # Id referente à referência provido da tabela SGDP_REFERENCIAS.
    cargo_servidor:             Mapped[Optional[str]] = mapped_column(db.ForeignKey("SGDP_CARGOS.id")) # Cargo do servidor no momento da progressão horizontal.
    referencia_cargo:           Mapped[str] = mapped_column(String(1)) # Dados da referência do cargo no momento da progressão horizontal.
    data_progressao:            Mapped[Optional[datetime]] = mapped_column() # Data da progressão horizontal.
    ocorrencia_id:              Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id")) # Id referente à ocorrência provido da tabela SGDP_OCORRENCIAS.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    progressaohorizontal:       Mapped["ProgressaoHorizontal"] = db.relationship("ProgressaoHorizontal")
    referencia:                 Mapped["Referencia"] = db.relationship("Referencia")
    cargo:                      Mapped["Cargo"] = db.relationship("Cargo")
    ocorrencia:                 Mapped["Ocorrencia"] = db.relationship("Ocorrencia")