# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
from datetime import datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import Unicode, text
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.ExecucaoFrequencia import ExecucaoFrequencia


class EsquemaVersaoFrequencia(db.Model):
    # Versões do esquema da Análise de Frequência (o publicador externo confere a versão antes de gravar)
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_ESQUEMA_VERSAO"

    # Define as colunas da tabela
    versao:                 Mapped[int] = mapped_column(primary_key=True, autoincrement=False)  # Número da versão do esquema (não é IDENTITY)
    aplicado_em:            Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, server_default=text("GETDATE()"))  # Data e hora em que a versão foi aplicada
    descricao:              Mapped[str] = mapped_column(Unicode(255))  # Descrição da versão

    # Relacionamentos
    execucoes:              Mapped[List["ExecucaoFrequencia"]] = relationship(back_populates="esquema")
