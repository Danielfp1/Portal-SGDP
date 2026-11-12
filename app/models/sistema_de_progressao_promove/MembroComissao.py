# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de MembroComissao
# =================================================================================================================================================================

class MembroComissao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOVE_MEMBROS_COMISSAO"

    # Define as colunas da tabela (composição vigente da comissão; o limite de membros é controlado pela API)
    id:                             Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"), unique=True) # Id referente ao servidor membro da comissão provido da tabela SGDP_SERVIDORES.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
