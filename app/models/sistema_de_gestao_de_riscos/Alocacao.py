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
    from app.models.base.Funcao import Funcao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Alocacao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_GESTAO_DE_RISCOS_ALOCACOES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    setor:                          Mapped[str] = mapped_column(String(255)) # Nome do setor em que deve ser realizada a diferenciação.
    funcao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Função que deve ser alocada no setor.
    prioridade:                     Mapped[int] = mapped_column() # Prioridade da diferenciação (ordem de exibição).
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    funcao:                         Mapped["Funcao"] = db.relationship("Funcao", back_populates='alocacoes')