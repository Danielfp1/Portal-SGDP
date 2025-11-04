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

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    pass

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class MaquinaDePonto(db.Model):

    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_MAQUINA_DE_PONTO"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    unidade_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"))                        # Id referente à unidade provido da tabela SGDP_UNIDADES.
    coordenacao_regional_id:        Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_COORDENACOES_REGIONAIS.id"))          # Id referente à coordenação regional provido da tabela SGDP_COORDENACOES_REGIONAIS.
    descricao:                      Mapped[Optional[str]] = mapped_column(String(255))                                              # Descrição da máquina de ponto.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)                   # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)                                          # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
