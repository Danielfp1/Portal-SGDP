# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
import uuid
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import BigInteger, String, Uuid, CheckConstraint, Index
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor


class AuditoriaAcessoFrequencia(db.Model):
    # Trilha de auditoria (só INSERT) de quem acessou o quê na Análise de Frequência. Toda visualização de foto, lista, alerta,
    # exportação e triagem deve gerar uma linha aqui.
    # alerta_id e foto_id NÃO têm FK de propósito: a trilha precisa sobreviver à eliminação de fotos (retenção) e de alertas.
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_AUDITORIA_ACESSOS"
    __table_args__ = (
        CheckConstraint("acao IN ('ver_lista','ver_alerta','ver_foto','exportar','triar')", name="CK_FOLHA_FREQUENCIA_AUDITORIA_ACAO"),
        Index("IX_FOLHA_FREQUENCIA_AUDITORIA_CRIADO", "criado_em"),
        Index("IX_FOLHA_FREQUENCIA_AUDITORIA_USUARIO", "usuario_id", "criado_em"),
    )

    ACOES = ("ver_lista", "ver_alerta", "ver_foto", "exportar", "triar")

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(BigInteger, primary_key=True)
    usuario_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que acessou
    ip:                     Mapped[Optional[str]] = mapped_column(String(45))  # IP de origem (IPv4 ou IPv6)
    acao:                   Mapped[str] = mapped_column(String(20))  # ver_lista | ver_alerta | ver_foto | exportar | triar
    alerta_id:              Mapped[Optional[int]] = mapped_column()  # Alerta acessado (sem FK, ver nota acima)
    foto_id:                Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)  # Foto acessada (sem FK, ver nota acima)
    cpf_consultado:         Mapped[Optional[str]] = mapped_column(String(11))  # CPF do servidor cujo dado foi consultado
    criado_em:              Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now)  # Data e hora do acesso

    # Relacionamentos
    usuario:                Mapped["Servidor"] = relationship()  # Servidor que acessou
