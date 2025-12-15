# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from decimal import Decimal
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional
import json

# Imports de terceiros
from sqlalchemy import String, or_, Text, Numeric, UnicodeText, TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato

# =================================================================================================================================================================
# Model de AutomacaoLog
# =================================================================================================================================================================

class DadoPessoal(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_INCLUSAO_DADOS_PESSOAIS'

    id:                     Mapped[int] = mapped_column(primary_key=True) # Chave de identificação
    contrato_id:            Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATOS.id')) # Chave que idetifica qual contrato os dados se referem
    dados_json:             Mapped[str] = mapped_column(db.JSON) # Guarda todos dados pessoais que são armazenados para criar ou atualizar cadastro no rhnet
    status:                 Mapped[str] = mapped_column(String(10)) # Para manter o controle da inserção dos dados
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    contrato:               Mapped["Contrato"] = db.relationship("Contrato", back_populates="dados_pessoais")