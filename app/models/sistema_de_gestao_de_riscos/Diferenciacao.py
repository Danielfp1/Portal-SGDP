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

class Diferenciacao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_GESTAO_DE_RISCOS_DIFERENCIACOES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    setor:                          Mapped[str] = mapped_column(String(100)) # Nome do setor em que deve ser realizada a diferenciação.
    cargo:                          Mapped[Optional[str]] = mapped_column(String(100)) # Nome do cargo que deve ser diferenciado no setor ou None se for para todos os cargos do setor.
    subtitulo:                      Mapped[str] = mapped_column(String(100)) # Subtítulo que será exibido na diferenciação.
    descricao:                      Mapped[str] = mapped_column(String(500)) # Descrição que será exibida na diferenciação.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
