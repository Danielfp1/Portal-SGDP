from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, Unicode, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.OcupacaoComissionados import OcupacaoComissionados


class ComparativoVerificacaoComissionados(db.Model):
    # Verificações manuais do Comparativo com a Folha (itens conferidos e justificados pela equipe)
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_COMPARATIVO_VERIFICACOES"
    __table_args__ = (
        # Só pode existir uma verificação ativa por item
        Index(
            "UQ_FOLHA_COMISSIONADOS_COMPVERIF_ITEM_ATIVO",
            "tipo", "cpf", "chave_item",
            unique=True,
            mssql_where=text("ativo = 1"),
        ),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    tipo:                   Mapped[str] = mapped_column(String(50))  # Código do tipo de divergência (ex.: NA_FOLHA_SEM_OCUPACAO_AQUI)
    cpf:                    Mapped[str] = mapped_column(String(14))  # CPF formatado 000.000.000-00
    nome:                   Mapped[Optional[str]] = mapped_column(Unicode(200))  # Nome no momento da marcação
    ocupacao_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_OCUPACOES.id"))  # Quando o item se refere a uma ocupação nossa
    chave_item:             Mapped[str] = mapped_column(String(120))  # Identifica o item (ex.: COMISSAO:123, VINCULO:456)
    assinatura:             Mapped[str] = mapped_column(String(64))  # Hash dos dados comparados no momento da marcação
    resumo:                 Mapped[Optional[str]] = mapped_column(Unicode(500))  # "Nosso x Folha" no momento da marcação
    justificativa:          Mapped[str] = mapped_column(Unicode(1000))  # Justificativa da verificação
    ativo:                  Mapped[bool] = mapped_column(default=True)  # Falso quando a verificação é desfeita
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da marcação
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que marcou
    desfeito_em:            Mapped[Optional[datetime]] = mapped_column()  # Data e hora em que a verificação foi desfeita
    desfeito_por_id:        Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que desfez
    motivo_desfazer:        Mapped[Optional[str]] = mapped_column(Unicode(500))  # Motivo de ter desfeito

    # Relacionamentos
    ocupacao:               Mapped[Optional["OcupacaoComissionados"]] = relationship()