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
    from app.models.base.Ferias import Ferias
    from app.models.base.Servidor import Servidor
# =================================================================================================================================================================
# Model de Solicitação de Férias
# =================================================================================================================================================================

class ProcessosFerias(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS"
    

    # Define as colunas da tabela
    id:                                 Mapped[int]  =  mapped_column(primary_key=True)
    processo:                           Mapped[str]  =  mapped_column(String(15))  # Número de processo relacionado ao pedido de férias.
    vinculo_id:                         Mapped[str]  =  mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Número do vínculo do servidor relacionado ao pedido de férias.
    codigo_lotacao:                     Mapped[str]  =  mapped_column(String(255)) # Código da lotação do servidor relacionado ao pedido de férias.
    lotacao:                            Mapped[str]  =  mapped_column(String(255)) # Número da lotação do servidor relacionado ao pedido de férias.
    codigo_bloco:                       Mapped[Optional[str]]  =  mapped_column(String(255)) # Código do bloco do servidor relacionado ao pedido de férias.
    bloco:                              Mapped[str]  =  mapped_column(String(255)) # Número do bloco do servidor relacionado ao pedido de férias.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:           Mapped["Servidor"] = db.relationship("Servidor", back_populates='processos_ferias')
