from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.UnidadeComissionados import UnidadeComissionados
    from app.models.sistema_de_folha_de_pagamento.TipoCargoComissionados import TipoCargoComissionados
    from app.models.sistema_de_folha_de_pagamento.OcupacaoComissionados import OcupacaoComissionados


class PostoComissionados(db.Model):
    # Postos (vagas) de cargos da estrutura, vinculados a uma unidade
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_POSTOS"
    __table_args__ = (
        Index("IX_FOLHA_COMISSIONADOS_POSTO_UNIDADE", "unidade_id"),
        Index("IX_FOLHA_COMISSIONADOS_POSTO_TIPO_CARGO", "tipo_cargo_id"),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    unidade_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_UNIDADES.id"))  # Unidade à qual o posto pertence
    tipo_cargo_id:          Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_TIPOS_CARGO.id"))  # Tipo de cargo do catálogo
    codigo_decreto:         Mapped[Optional[str]] = mapped_column(String(20))  # Código no decreto (ex.: 2.15.3.1)
    ordem_decreto:          Mapped[Optional[int]] = mapped_column()  # Coluna ORDEM da planilha
    denominacao_funcao:     Mapped[str] = mapped_column(String(255))  # Denominação do posto (ex.: "Chefe de Unidade Técnica de Estúdio")
    quantidade_vagas:       Mapped[int] = mapped_column(default=1, server_default="1")  # Número de vagas do posto
    observacao:             Mapped[Optional[str]] = mapped_column(String(500))  # Observações livres
    ativo:                  Mapped[bool] = mapped_column(default=True, server_default="1")  # Exclusão lógica
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que criou (nulo na importação)
    atualizado_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que atualizou por último

    # Relacionamentos
    unidade:                Mapped["UnidadeComissionados"] = relationship()
    tipo_cargo:             Mapped["TipoCargoComissionados"] = relationship(back_populates="postos")
    ocupacoes:              Mapped[List["OcupacaoComissionados"]] = relationship(back_populates="posto")
