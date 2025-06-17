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
    from app.models.base.Unidade import Unidade
    from app.models.sistema_de_inclusao.Vaga import Vaga

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class Inclusao(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_INCLUSAO_INCLUSAO'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    numero_processo:        Mapped[str] = mapped_column(String(15))
    cpf:                    Mapped[str] = mapped_column(String(14))
    nome:                   Mapped[str] = mapped_column(String(100))
    vaga_id:                Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_INCLUSAO_VAGAS.id'))
    funcao_id:              Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'))
    unidade_id:             Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    ch_horas:               Mapped[int] = mapped_column()
    ch_aulas:               Mapped[int] = mapped_column()
    tipo_inclusao:          Mapped[str] = mapped_column(String(100))
    data_inicio:            Mapped[str] = mapped_column(String(100))
    data_fim:               Mapped[str] = mapped_column(String(100))
    status:                 Mapped[Optional[str]] = mapped_column(String(100))
    observacao:             Mapped[Optional[str]] = mapped_column(String(100))
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    # vaga:                   Mapped["Vaga"] = db.relationship("Vaga", back_populates='inclusoes')
    # funcao:                 Mapped["Funcao"] = db.relationship("Funcao", back_populates='inclusoes')
    # unidade:                Mapped["Unidade"] = db.relationship("Unidade", back_populates='inclusoes')
