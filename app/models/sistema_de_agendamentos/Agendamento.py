# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional

# =================================================================================================================================================================
# Model de Agendamento
# =================================================================================================================================================================

class Agendamento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_AGENDAMENTOS_AGENDAMENTOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao servidor provido da tabela SGDP_SERVIDORES.
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id')) # Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS onde será feito o atendimento.
    data_agendamento:           Mapped[datetime] = mapped_column() # Data e hora agendada para o agendamento.
    descricao:                  Mapped[str] = mapped_column(String(255)) # Descrição do motivo do agendamento.
    status:                     Mapped[str] = mapped_column(String(255)) # Flag para indicar se o agendamento foi realizado.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                   Mapped["Servidor"] = db.relationship("Servidor", back_populates='agendamentos')
    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='agendamentos')