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
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    
# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class Inclusao(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_INCLUSAO_INCLUSAO'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    numero_processo:        Mapped[Optional[str]] = mapped_column(String(15))
    cpf:                    Mapped[Optional[str]] = mapped_column(String(14))
    nome:                   Mapped[Optional[str]] = mapped_column(String(100))
    vaga_id:                Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_INCLUSAO_VAGAS.id'))
    cargo_id:               Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    funcao_id:              Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'))
    unidade_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    substituicao_vinculo_id:Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    vinculo_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    tipo_inclusao:          Mapped[Optional[str]] = mapped_column(String(100))
    data_inicio:            Mapped[Optional[date]] = mapped_column()
    data_fim:               Mapped[Optional[date]] = mapped_column()
    status:                 Mapped[Optional[str]] = mapped_column(String(100))
    observacao_cre:         Mapped[Optional[str]] = mapped_column()
    observacao_gemos:       Mapped[Optional[str]] = mapped_column()
    disciplina:             Mapped[Optional[str]] = mapped_column(String(100))
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vaga:                   Mapped["Vaga"] = db.relationship("Vaga", back_populates='inclusoes')
    cargo:                  Mapped["Cargo"] = db.relationship("Cargo")
    funcao:                 Mapped["Funcao"] = db.relationship("Funcao")
    unidade:                Mapped["Unidade"] = db.relationship("Unidade")
    vinculo:                Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='inclusao', foreign_keys=[vinculo_id])
    vinculo_substituicao:   Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='inclusoes_substituicao', foreign_keys=[substituicao_vinculo_id])