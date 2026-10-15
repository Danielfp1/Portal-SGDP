from datetime import date, datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, Date, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.sistema_de_folha_de_pagamento.UnidadeComissionados import UnidadeComissionados
    from app.models.sistema_de_folha_de_pagamento.TipoCargoComissionados import TipoCargoComissionados
    from app.models.sistema_de_folha_de_pagamento.PostoComissionados import PostoComissionados
    from app.models.sistema_de_folha_de_pagamento.RemanejamentoComissionados import RemanejamentoComissionados


class OcupacaoComissionados(db.Model):
    # Ocupação de um cargo comissionado por uma pessoa (nomeação até exoneração)
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_OCUPACOES"
    __table_args__ = (
        CheckConstraint(
            "situacao IN ('AGUARDANDO_POSSE','AGUARDANDO_EXERCICIO','EM_EXERCICIO','ENCERRADA')",
            name="CK_FOLHA_COMISSIONADOS_OCUP_SITUACAO",
        ),
        Index("IX_FOLHA_COMISSIONADOS_OCUP_CPF", "cpf"),
        Index("IX_FOLHA_COMISSIONADOS_OCUP_VINCULO", "vinculo"),
        Index("IX_FOLHA_COMISSIONADOS_OCUP_SITUACAO", "situacao"),
        Index("IX_FOLHA_COMISSIONADOS_OCUP_UNIDADE", "unidade_id"),
        Index("IX_FOLHA_COMISSIONADOS_OCUP_TIPO_CARGO", "tipo_cargo_id"),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    cpf:                    Mapped[str] = mapped_column(String(14))  # CPF formatado 000.000.000-00
    nome:                   Mapped[str] = mapped_column(String(150))  # Nome do ocupante
    servidor_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor na base do portal, quando existir
    tipo_cargo_id:          Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_TIPOS_CARGO.id"))  # Tipo de cargo ocupado
    posto_id:               Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_POSTOS.id"))  # Obrigatório p/ ESTRUTURA ativa; nulo p/ ASSESSORAMENTO
    unidade_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_UNIDADES.id"))  # Unidade de vínculo (Gabinete p/ assessoramento)
    lotacao_mdl:            Mapped[Optional[int]] = mapped_column()  # mdl (SGDP_UNIDADES) da lotação real — só p/ ASSESSORAMENTO; sem FK (tabela externa grande, mesma abordagem de unidade_base_id em UnidadeComissionados)
    lotacao_nome:           Mapped[Optional[str]] = mapped_column(String(255))  # Nome oficial da lotação, copiado de SGDP_UNIDADES no momento do preenchimento (pode ficar desatualizado se a unidade for renomeada lá)
    vinculo:                Mapped[Optional[str]] = mapped_column(String(20))  # Número do vínculo (vazio enquanto aguarda posse)
    possui_vinculo_efetivo: Mapped[Optional[bool]] = mapped_column()  # True = 60% | False = 100% | None = a confirmar
    situacao:               Mapped[str] = mapped_column(String(20))  # AGUARDANDO_POSSE | EM_EXERCICIO | ENCERRADA
    data_nomeacao:          Mapped[Optional[date]] = mapped_column(Date)  # Data da nomeação
    data_posse:             Mapped[Optional[date]] = mapped_column(Date)  # Data da posse
    data_inicio_exercicio:  Mapped[Optional[date]] = mapped_column(Date)  # Data de início do exercício
    data_fim:               Mapped[Optional[date]] = mapped_column(Date)  # Data de encerramento/exoneração
    ato_nomeacao:           Mapped[Optional[str]] = mapped_column(String(100))  # Ato/decreto de nomeação
    ato_exoneracao:         Mapped[Optional[str]] = mapped_column(String(100))  # Ato/decreto de exoneração
    motivo_encerramento:    Mapped[Optional[str]] = mapped_column(String(500))  # Motivo do encerramento
    funcao_descricao:       Mapped[Optional[str]] = mapped_column(String(255))  # Descrição da função exercida
    observacao:             Mapped[Optional[str]] = mapped_column(String(500))  # Observações livres
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que criou (nulo na importação)
    atualizado_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que atualizou por último
    tipo_ato:               Mapped[Optional[str]] = mapped_column(String(20))  # Tipo do ato de nomeação (DECRETO | PORTARIA)
    numero_ato:             Mapped[Optional[str]] = mapped_column(String(30))  # Número do ato de nomeação
    numero_diario_oficial:  Mapped[Optional[str]] = mapped_column(String(20))  # Número do Diário Oficial que publicou o ato
    data_diario_oficial:    Mapped[Optional[date]] = mapped_column(Date)  # Data de publicação no Diário Oficial
    data_ato:               Mapped[Optional[date]] = mapped_column(Date)  # Data do ato de nomeação (decreto ou portaria) 
    
    # Relacionamentos
    tipo_cargo:             Mapped["TipoCargoComissionados"] = relationship(back_populates="ocupacoes")
    posto:                  Mapped[Optional["PostoComissionados"]] = relationship(back_populates="ocupacoes")
    unidade:                Mapped[Optional["UnidadeComissionados"]] = relationship()
    remanejamentos:         Mapped[List["RemanejamentoComissionados"]] = relationship(back_populates="ocupacao")

    @property
    def remanejamento_aberto(self) -> Optional["RemanejamentoComissionados"]:
        """
        Remanejamento em aberto (data_fim nula) desta ocupação, se houver. No máximo um, garantido pelo índice
        único filtrado UQ_FOLHA_COMISSIONADOS_REMAN_ABERTO (WHERE data_fim IS NULL) do banco.
        """

        return next((r for r in self.remanejamentos if r.data_fim is None), None)

    