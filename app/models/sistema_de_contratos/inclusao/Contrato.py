# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from decimal import Decimal
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, or_, Text, Numeric
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Cargo import Cargo
    from app.models.base.Unidade import Unidade
    from app.models.base.Funcao import Funcao
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_contratos.ControleVaga import ControleVaga

# =================================================================================================================================================================
# Model de ControleVaga
# =================================================================================================================================================================

class Contrato(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True) # Chave de identificação
    processo:                       Mapped[str] = mapped_column(String(15)) # Guarda o número do processo relacionado a contratação
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Chave que guarda a unidade de destino
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Chave que referência o vinculo do contrato
    data_inicio:                    Mapped[datetime] = mapped_column() # Guarda a data de início do contrato
    anexos:                         Mapped[dict] = mapped_column(Text) # Guarda um json com o caminho temporário de cada documento que será anexado ao sei
    referencia_id:                  Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id')) # Chave que guarda a referência de inclusão em folha
    status:                         Mapped[str] = mapped_column(String(50)) # Guarda o status que encontra a contratação do servidor
    funcao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Guarda a função
    cargo_id:                       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) # Guarda o cargo
    ch_vencimento:                  Mapped[Decimal] = mapped_column(Numeric(5, 2)) # Guarda o ch de vencimento
    obs_mdl:                        Mapped[str] = mapped_column(String(255)) # Armazena qual quer observação que a modulação fizer ao analisar
    obs_sucot:                      Mapped[str] = mapped_column(String(255)) # Armazena qual quer observação que a supervisão de contratos fizer ao analisar
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                    Mapped["Unidade"] = db.relationship("Unidade", back_populates='contratos')
    funcao:                     Mapped["Funcao"] = db.relationship("Funcao", back_populates='contratos')
    cargo:                      Mapped["Cargo"] = db.relationship("Cargo", back_populates='contratos')
    controle_vaga:              Mapped[List["ControleVaga"]] = db.relationship("ControleVaga", back_populates="vaga")
    