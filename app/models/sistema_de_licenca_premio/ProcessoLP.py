# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
    from app.models.sistema_de_licenca_premio.ProcessoLpStatus import ProcessoLpStatus

# =================================================================================================================================================================
# Model de ProcessoLP
# =================================================================================================================================================================


class ProcessoLP(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_LP_PROCESSOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo:                       Mapped[str] = mapped_column()  # Número do processo SEI.
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id"))  # Vínculo do interessado?
    qtd_meses_solicitado:           Mapped[Optional[int]] = mapped_column()  # Quantidade de meses de LP solicitados.
    qtd_meses_concedido:            Mapped[Optional[int]] = mapped_column()  # Quantidade de meses de LP concedidos.
    analista_id:                    Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))  # Analista responsável pelo processo.
    status_id:                      Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_LP_PROCESSOS_STATUS.id"))  # Status do processo na tabela SGDP_SISTEMA_LP_PROCESSOS_STATUS.
    eventos_json:                   Mapped[Optional[dict]] = mapped_column(db.JSON)  # Eventos do processo em JSON.
    data_inicio:                    Mapped[Optional[date]] = mapped_column()  # Data de início do processo de análise.
    invalidado:                     Mapped[bool] = mapped_column(server_default=db.false())  # Indica se o registro foi invalidado.
    data_invalidacao:               Mapped[Optional[datetime]] = mapped_column()  # Data e hora da invalidação.
    motivo_invalidacao:             Mapped[Optional[str]] = mapped_column(Text)  # Motivo da invalidação.
    observacao:                     Mapped[Optional[str]] = mapped_column(Text)  # Nota interna. Não entra na ficha, no PDF nem na análise final.
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))  # Referência de folha (SGDP_REFERENCIAS).
    tipo_documento:                 Mapped[Optional[str]] = mapped_column(String(100))  # Tipo de documento associado ao processo.
    tipo_processo:                  Mapped[Optional[str]] = mapped_column(String(20))  # Natureza do pedido na ficha: administrativo ou judicial.
    motivo_reabertura:              Mapped[Optional[str]] = mapped_column(String(20))  # retificacao ou prorrogacao; nulo quando a linha nao nasceu de um reabrir.
    motivo_ajuste:                  Mapped[Optional[str]] = mapped_column(String(500))  # ultimo texto de retorno desta linha a ficha; nulo enquanto ninguem devolveu.
    gera_contrato:                  Mapped[bool] = mapped_column(default=False, server_default=db.false())  # Checkbox Gera Contrato da ficha.
    data_inicial_gozo:              Mapped[Optional[date]] = mapped_column()  # Data inicial do gozo informada na ficha.
    habilitacao:                    Mapped[Optional[str]] = mapped_column(String(255))  # Habilitação informada pelo analista na ficha.
    movimentacoes_json:             Mapped[Optional[dict]] = mapped_column(db.JSON)  # Datas dos atos e a chave motivacao da ficha.
    ocorrencias_confirmadas_json:   Mapped[Optional[dict]] = mapped_column(db.JSON)  # Ids das ocorrências amarelas confirmadas no status 1.
    despacho_conferido_em:          Mapped[Optional[datetime]] = mapped_column()  # Quando o analista final marcou o despacho concessório como certo.
    despacho_conferido_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))  # Quem marcou. A tela só mostra sim ou não.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    status:                         Mapped["ProcessoLpStatus"] = db.relationship("ProcessoLpStatus", back_populates="processos")
    vinculo:                        Mapped[Optional["Vinculo"]] = db.relationship("Vinculo", back_populates="processos_lp")
    analista:                       Mapped[Optional["Usuario"]] = db.relationship(
        "Usuario",
        foreign_keys=[analista_id],
    )
    referencia:                     Mapped[Optional["Referencia"]] = db.relationship("Referencia", back_populates="processos_lp")
    historico:                      Mapped[List["ProcessoLpHistorico"]] = db.relationship(
        "ProcessoLpHistorico",
        back_populates="processo_lp",
        order_by="ProcessoLpHistorico.criado_em",
    )
