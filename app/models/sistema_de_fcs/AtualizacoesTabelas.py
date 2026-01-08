# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de AtualizacoesTabelas
# =================================================================================================================================================================

class AtualizacoesTabelas(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_ATUALIZACOES_TABELAS'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    tabela:                 Mapped[str] = mapped_column(String(500),unique=True)
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
