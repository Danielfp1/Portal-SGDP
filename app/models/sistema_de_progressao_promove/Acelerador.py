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
    from app.models.sistema_de_progressao_promove.Progressao import Progressao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Acelerador(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOVE_ACELERADORES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    progressao_id:                  Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROGRESSOES.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROGRESSOES.
    pontuacao:                      Mapped[float] = mapped_column() # Coluna referente a pontuação do acelerador
    tipo:                           Mapped[str] = mapped_column(String(30)) # Coluna referente á qual o acelerador
    dados_documento:                Mapped[Optional[dict]] = mapped_column(db.JSON) # Coluna armazenadora de dados de todos os documentos que serão criados
    dados_banco:                    Mapped[Optional[dict]] = mapped_column(db.JSON) # Armazena os dados oferecidos pelo banco ao simular a progressão
    evento_servidor:                Mapped[Optional[str]] = mapped_column(String(15)) # Coluna que guarda o evento sei do documento do servidor
    assinatura_servidor:            Mapped[Optional[datetime]] = mapped_column(default=None) # Coluna que guarda a data de assinatura do evento do servidor
    evento_chefia:                  Mapped[Optional[str]] = mapped_column(String(15)) # Coluna que guarda o evento sei do documento da chefia
    assinatura_chefia:              Mapped[Optional[datetime]] = mapped_column(default=None) # Coluna que guarda a data de assinatura do evento da chefia
    evento_comissao:                Mapped[Optional[str]] = mapped_column(String(15)) # Coluna que guarda o evento sei do documento da comissão
    assinatura_comissao:            Mapped[Optional[datetime]] = mapped_column(default=None) # Coluna que guarda a data de assinatura do evento da comissao
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    progressao:           Mapped["Progressao"] = db.relationship("Progressao", back_populates='aceleradores')
    