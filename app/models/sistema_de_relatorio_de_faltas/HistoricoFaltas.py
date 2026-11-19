# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO
# =================================================================================================================================================================

class HistoricoFaltas(db.Model):
    # Nome da tabala no banco de dados
    __tablename__ = "SGDP_SISTEMA_RELATORIO_FALTAS_HISTORICO"

    # Colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey("SGDP_COORDENACOES_REGIONAIS.id"))
    mes_referencia:             Mapped[str] = mapped_column(String(10))
    primeiro_registro:          Mapped[bool] = mapped_column(server_default=db.false())
    atraso:                     Mapped[str] = mapped_column(String(10), server_default="**:**")
    falta:                      Mapped[int] = mapped_column(default=0)
    num_servidores:             Mapped[int] = mapped_column(default=0)
    num_servidores_atraso:      Mapped[int] = mapped_column(default=0)
    num_servidores_falta:       Mapped[int] = mapped_column(default=0)
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='faltas')