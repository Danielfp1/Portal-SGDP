# ESPELHO: manter idêntico ao model do Portal app (repositório que gera a migração)
import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import CHAR, String, Unicode, Numeric, Uuid, CheckConstraint, Index, UniqueConstraint, text
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_folha_de_pagamento.ExecucaoFrequencia import ExecucaoFrequencia
    from app.models.sistema_de_folha_de_pagamento.FotoFrequencia import FotoFrequencia
    from app.models.sistema_de_folha_de_pagamento.TriagemHistoricoFrequencia import TriagemHistoricoFrequencia


class AlertaFrequencia(db.Model):
    # Alerta de possível irregularidade no ponto eletrônico por foto. O publicador externo grava; o Portal só altera `status_triagem`.
    # Os server_default (GETDATE/'pendente') existem porque o publicador faz INSERT direto no banco, sem passar pelo SQLAlchemy.
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_ALERTAS"
    __table_args__ = (
        UniqueConstraint("chave_unica", name="UQ_FOLHA_FREQUENCIA_ALERTAS_CHAVE"),
        CheckConstraint("chave_unica COLLATE Latin1_General_BIN NOT LIKE '%[^0-9a-f]%'", name="CK_FOLHA_FREQUENCIA_ALERTAS_CHAVE"),
        CheckConstraint("nivel IN ('ALTO','MEDIO')", name="CK_FOLHA_FREQUENCIA_ALERTAS_NIVEL"),
        CheckConstraint("status_triagem IN ('pendente','em_analise','descartado','encaminhado')", name="CK_FOLHA_FREQUENCIA_ALERTAS_STATUS"),
        CheckConstraint("cpf NOT LIKE '%[^0-9]%' AND LEN(cpf) = 11", name="CK_FOLHA_FREQUENCIA_ALERTAS_CPF"),
        CheckConstraint("cpf_relacionado IS NULL OR (cpf_relacionado NOT LIKE '%[^0-9]%' AND LEN(cpf_relacionado) = 11)", name="CK_FOLHA_FREQUENCIA_ALERTAS_CPF_REL"),
        CheckConstraint("semelhanca IS NULL OR (semelhanca >= 0 AND semelhanca <= 1)", name="CK_FOLHA_FREQUENCIA_ALERTAS_SEMELHANCA"),
        CheckConstraint("detalhes IS NULL OR ISJSON(detalhes) = 1", name="CK_FOLHA_FREQUENCIA_ALERTAS_DETALHES"),
        Index("IX_FOLHA_FREQUENCIA_ALERTAS_STATUS_NIVEL", "status_triagem", "nivel"),
        Index("IX_FOLHA_FREQUENCIA_ALERTAS_CPF", "cpf"),
        Index("IX_FOLHA_FREQUENCIA_ALERTAS_BATIDA", "data_hora_batida"),
        Index("IX_FOLHA_FREQUENCIA_ALERTAS_LOTACAO", "lotacao_snapshot"),
    )

    NIVEIS = ("ALTO", "MEDIO")
    STATUS_TRIAGEM = ("pendente", "em_analise", "descartado", "encaminhado")

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    chave_unica:            Mapped[str] = mapped_column(CHAR(64))  # Hash hex minúsculo estável de cpf + data/hora da batida + tipo (reexecução atualiza, não duplica)
    execucao_primeira_id:   Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_EXECUCOES.id"))  # Execução que criou o alerta
    execucao_ultima_id:     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_EXECUCOES.id"))  # Última execução que confirmou/atualizou o alerta
    cpf:                    Mapped[str] = mapped_column(String(11))  # CPF só com dígitos (SGDP_SERVIDORES.cpf é formatado: 000.000.000-00)
    servidor_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Ponte opcional para o servidor do Portal (pode ser nulo)
    nome_snapshot:          Mapped[str] = mapped_column(Unicode(150))  # Nome na data da execução
    lotacao_snapshot:       Mapped[Optional[str]] = mapped_column(Unicode(255))  # Lotação na data da execução
    data_hora_batida:       Mapped[datetime] = mapped_column(DATETIME2)  # Data e hora da batida de ponto
    tipo_alerta:            Mapped[str] = mapped_column(String(40))  # Código curto do tipo de alerta (definido pelo publicador)
    nivel:                  Mapped[str] = mapped_column(String(5))  # ALTO | MEDIO
    semelhanca:             Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4))  # Semelhança facial, de 0 a 1
    cpf_relacionado:        Mapped[Optional[str]] = mapped_column(String(11))  # Outro servidor envolvido (batedor alheio / acúmulo)
    detalhes:               Mapped[Optional[dict]] = mapped_column(db.JSON)  # Detalhes livres do publicador (NVARCHAR(MAX) com JSON)
    foto_batida_id:         Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_FOTOS.id"))  # Foto da batida
    foto_tipica_id:         Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_FOTOS.id"))  # Foto típica do servidor
    foto_referencia_id:     Mapped[Optional[uuid.UUID]] = mapped_column(Uuid, db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_FREQUENCIA_FOTOS.id"))  # Foto de referência cadastral
    status_triagem:         Mapped[str] = mapped_column(String(20), default="pendente", server_default="pendente")  # pendente | em_analise | descartado | encaminhado (só o Portal altera)
    criado_em:              Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, server_default=text("GETDATE()"))  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(DATETIME2, default=datetime.now, onupdate=datetime.now, server_default=text("GETDATE()"))  # Data e hora da última atualização

    # Relacionamentos (as fotos são carregadas SEM o conteúdo — a coluna é deferred)
    execucao_primeira:      Mapped["ExecucaoFrequencia"] = relationship(foreign_keys=[execucao_primeira_id])
    execucao_ultima:        Mapped["ExecucaoFrequencia"] = relationship(foreign_keys=[execucao_ultima_id])
    servidor:               Mapped[Optional["Servidor"]] = relationship()
    foto_batida:            Mapped[Optional["FotoFrequencia"]] = relationship(foreign_keys=[foto_batida_id])
    foto_tipica:            Mapped[Optional["FotoFrequencia"]] = relationship(foreign_keys=[foto_tipica_id])
    foto_referencia:        Mapped[Optional["FotoFrequencia"]] = relationship(foreign_keys=[foto_referencia_id])
    triagens:               Mapped[List["TriagemHistoricoFrequencia"]] = relationship(back_populates="alerta", order_by="TriagemHistoricoFrequencia.criado_em")
