# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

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
# Model de Funcao
# =================================================================================================================================================================

class FuncaoHistorico(db.Model):
    # Define o nome da tabela no banvo de dados
    __tablename__ = 'SGDP_FUNCOES_HISTORICO'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Código da função. Consulte em MDL > Manter Funções.
    funcao_id:                  Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Chave estrangeira para a tabela de funções.
    descricao:                  Mapped[str] = mapped_column(String(100)) # Descrição da função. Consulte em MDL > Manter Funções.
    classificacao:              Mapped[str] = mapped_column(String(50)) # Classificação da função. Consulte em MDL > Manter Funções.
    data_inicio_da_vigencia:    Mapped[date] = mapped_column() # Data de início da vigência da função. Consulte em MDL > Manter Funções.
    data_fim_da_vigencia:       Mapped[Optional[date]] = mapped_column() # Data de fim da vigência da função. Consulte em MDL > Manter Funções.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    funcao:                     Mapped["Funcao"] = db.relationship("Funcao", back_populates='historico')