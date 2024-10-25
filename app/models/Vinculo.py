# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.Servidor import Servidor
    from app.models.Cargo import Cargo
    from app.models.Modulacao import Modulacao
    from app.models.ModulacaoFechamento import ModulacaoFechamento
    from app.models.RubricaVinculoFechamento import RubricaVinculoFechamento
    from app.models.LogVinculo import LogVinculo


# =================================================================================================================================================================
# Model de Vinculo
# =================================================================================================================================================================

class Vinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS'

    # Define as colunas da tabela
    id:                           Mapped[int] = mapped_column(primary_key=True)
    vinculo:                      Mapped[str]
    servidor_id:                  Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    cargo_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    situacao_vinculo:             Mapped[str]
    data_inicio:                  Mapped[date]
    data_fim:                     Mapped[date]
    atualizado_em:                Mapped[datetime]
    criado_em:                    Mapped[datetime]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                     Mapped["Servidor"] = db.relationship("Servidor", back_populates='vinculos')
    cargo:                        Mapped["Cargo"] = db.relationship("Cargo", back_populates='vinculos')
    modulacoes:                   Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='vinculo')
    modulacoes_fechamento:        Mapped[List["ModulacaoFechamento"]] = db.relationship("ModulacaoFechamento", back_populates='vinculo')
    rubricas_vinculos_fechamento: Mapped[List["RubricaVinculoFechamento"]] = db.relationship("RubricaVinculoFechamento", back_populates='vinculo')
    update_logs:                  Mapped[List["LogVinculo"]] = db.relationship("LogVinculo", back_populates='vinculo')