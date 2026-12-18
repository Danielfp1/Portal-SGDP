# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_progressao_e_promocao.ProcessoProgressaoPromocao import (
        ProcessoProgressaoPromocao,
    )
    from app.models.sistema_de_progressao_e_promocao.OcorrenciaPessoaExterna import (
        OcorrenciaPessoaExternaProgressaoPromocao,
    )

# =================================================================================================================================================================
# Model de Pessoa Externa (não cadastrada na base SGDP_SERVIDORES / SGDP_VINCULOS)
# =================================================================================================================================================================


class PessoaExternaProgressaoPromocao(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_PESSOAS_EXTERNAS"

    id: Mapped[int] = mapped_column(primary_key=True)
    cpf: Mapped[str] = mapped_column(String(14), index=True)
    nome: Mapped[str] = mapped_column(String(255))
    vinculo_numero: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    cargo: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    nivel_salarial: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    observacao: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(
        db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"), nullable=True
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        default=datetime.now, onupdate=datetime.now
    )
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    # Relacionamentos
    usuario: Mapped[Optional["Usuario"]] = db.relationship("Usuario")
    processos: Mapped[List["ProcessoProgressaoPromocao"]] = db.relationship(
        "ProcessoProgressaoPromocao", back_populates="pessoa_externa"
    )
    ocorrencias: Mapped[List["OcorrenciaPessoaExternaProgressaoPromocao"]] = db.relationship(
        "OcorrenciaPessoaExternaProgressaoPromocao",
        back_populates="pessoa_externa",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "cpf": self.cpf,
            "nome": self.nome,
            "vinculo_numero": self.vinculo_numero,
            "cargo": self.cargo,
            "nivel_salarial": self.nivel_salarial,
            "observacao": self.observacao,
            "usuario_id": self.usuario_id,
            "criado_em": self.criado_em.strftime("%d/%m/%Y %H:%M") if self.criado_em else None,
        }
