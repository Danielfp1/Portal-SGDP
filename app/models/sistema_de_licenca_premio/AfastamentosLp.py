# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Boolean

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de Modulacao
# =================================================================================================================================================================

class AfastamentosLp(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_LP_AFASTAMENTOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao usuário provido da tabela SGDP_USUARIOS.
    cpf:                        Mapped[Optional[str]] = mapped_column(String(14))
    data_de_inicio:             Mapped[Optional[date]] = mapped_column()
    data_de_termino:            Mapped[Optional[date]] = mapped_column()
    tipo_de_ocorrencia:         Mapped[Optional[str]] = mapped_column(String(255))
    sujeito_confirmacao:        Mapped[Optional[bool]] = mapped_column(Boolean)
    origem:                     Mapped[Optional[str]] = mapped_column(String(20))
    tipo_afastamento:           Mapped[datetime] = mapped_column(String(20)) 
    caminho_pdf:                Mapped[Optional[str]] = mapped_column(String(255))
    detalhes:                   Mapped[Optional[dict]] = mapped_column(db.JSON) # Dados da consulta interna da ocorrência.
    usuario_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.


# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='afastamentos_lp')
    usuario:                    Mapped['Usuario'] = db.relationship("Usuario", back_populates='')