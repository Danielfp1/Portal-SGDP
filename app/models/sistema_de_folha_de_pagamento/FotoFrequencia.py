# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import CHAR, String, Uuid, CheckConstraint, Index, UniqueConstraint, text
from sqlalchemy.dialects.mssql import DATETIME2, VARBINARY
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class FotoFrequencia(db.Model):
    # Foto de rosto (DADO BIOMÉTRICO — LGPD). Gravada uma única vez por sha256 pelo publicador externo; vários alertas a referenciam.
    # O conteúdo só é entregue por endpoint autenticado + auditado (ver README/sistema_de_folha_de_pagamento/analise_frequencia.md)
    # e só é lido por services/api/sistema_de_folha_de_pagamento/analise_frequencia/fotos.py (ler_bytes_foto).
    # VARBINARY(None) = VARBINARY(MAX) no SQL Server. O LargeBinary genérico do SQLAlchemy vira IMAGE (tipo obsoleto) no mssql.
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_FOTOS"
    __table_args__ = (
        UniqueConstraint("sha256", name="UQ_FOLHA_FREQUENCIA_FOTOS_SHA256"),
        CheckConstraint("sha256 COLLATE Latin1_General_BIN NOT LIKE '%[^0-9a-f]%'", name="CK_FOLHA_FREQUENCIA_FOTOS_SHA256"),
        CheckConstraint("tamanho_bytes >= 0", name="CK_FOLHA_FREQUENCIA_FOTOS_TAMANHO"),
        Index("IX_FOLHA_FREQUENCIA_FOTOS_EXPIRA", "expira_em"),
    )

    # Define as colunas da tabela
    id:                     Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("NEWID()"))  # Identificador opaco (o publicador pode informar o próprio GUID)
    sha256:                 Mapped[str] = mapped_column(CHAR(64))  # Hash hex minúsculo do conteúdo (deduplicação: a mesma foto é gravada uma só vez)
    # deferred=True: o binário NUNCA é carregado em consultas comuns; só quando acessado explicitamente (fotos.ler_bytes_foto)
    conteudo:               Mapped[bytes] = mapped_column(VARBINARY(None), deferred=True)  # Bytes da imagem (VARBINARY(MAX))
    mime_type:              Mapped[str] = mapped_column(String(50))  # Ex.: image/jpeg
    largura:                Mapped[Optional[int]] = mapped_column()  # Largura em pixels
    altura:                 Mapped[Optional[int]] = mapped_column()  # Altura em pixels
    tamanho_bytes:          Mapped[int] = mapped_column()  # Tamanho do conteúdo em bytes
    criado_em:              Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, server_default=text("GETDATE()"))  # Data e hora da criação do registro
    expira_em:              Mapped[datetime] = mapped_column(DATETIME2)  # Fim da retenção: depois disso a foto não é servida e pode ser eliminada

    def to_dict(self) -> dict:
        """
        Converte a foto em dicionário serializável SEM o conteúdo (evita vazar o binário em JSON/log).
        Lista explícita de campos de propósito: não usa a implementação genérica da base, que varre todas as colunas.
        """

        return {
            "id": str(self.id),
            "sha256": self.sha256,
            "mime_type": self.mime_type,
            "largura": self.largura,
            "altura": self.altura,
            "tamanho_bytes": self.tamanho_bytes,
            "criado_em": self.criado_em,
            "expira_em": self.expira_em,
        }
