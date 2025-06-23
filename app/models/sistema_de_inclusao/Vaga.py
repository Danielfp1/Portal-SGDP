# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Cargo import Cargo
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class Vaga(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_INCLUSAO_VAGAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    cargo_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    coordenacao_regional_id:    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
    unidade_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    observacao:                 Mapped[Optional[str]] = mapped_column(String(100))
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                    Mapped["Unidade"] = db.relationship("Unidade")
    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional")