# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from flask_login import UserMixin # Utilizado para o login do usuário no sistema web
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.sistema_de_cadastro_de_processos.LogDocumentosSEI import LogDocumentosSEI


# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_progressao_promove.Progressao import Progressao
    from app.models.sistema_de_acessos.Acesso import Acesso
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.base.Log import Log
    from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
    from app.models.painel_sgdp.AcessoDashboard import AcessoDashboard
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
    from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp
    from app.models.sistema_de_contratos.inclusao.AutomacaoLog import AutomacaoLog
    from app.models.sistema_de_acessos.AcessoDetalhado import AcessoDetalhado
    from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev
    from app.models.sistema_de_atestados.Justificativa import Justificativa
    from app.models.sistema_de_atestados.Auditoria import Auditoria
    from app.models.sistema_de_progressao_promove.Progressao import Progressao
    from app.models.sistema_de_atestados.Devolucao import Devolucao
    from app.models.sistema_de_licenca_premio.LocksLP import LocksLP
    from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias
    from app.models.sistema_de_atestados.CadastroTerceirizado import CadastroTerceirizado
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
    from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
    from app.models.sistema_de_comparacao_modulacao_x_folha.AcessosCRE import AcessosCRE
    from app.models.base.AcertoEfetivo import AcertoEfetivo
    from app.models.sistema_de_cadastro_de_processos.RegistroDocsSiap import RegistroDocsSiap

# =================================================================================================================================================================
# Model de Usuario
# =================================================================================================================================================================

class Usuario(db.Model, UserMixin):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_USUARIOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    servidor_id:        Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao servidor provido da tabela SGDP_SERVIDORES.
    hash_senha:         Mapped[str] = mapped_column(String(255)) # Hash da senha.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:               Mapped["Servidor"] = db.relationship('Servidor', back_populates='usuario')
    ferias_coletivas:       Mapped["AnalisesFeriasColetivas"] = db.relationship('AnalisesFeriasColetivas', back_populates="usuario")
    acessos:                Mapped[List["Acesso"]] = db.relationship('Acesso', back_populates='usuario')
    solicitacoes:           Mapped[List["Solicitacao"]] = db.relationship('Solicitacao', back_populates='usuario')
    logs:                   Mapped[List["Log"]] = db.relationship('Log', back_populates='usuario')
    acesso_dashboard:       Mapped[List["AcessoDashboard"]] = db.relationship('AcessoDashboard', back_populates='usuario')
    pendencias_sfr:         Mapped[List["PendenciaSFR"]] = db.relationship('PendenciaSFR', back_populates='usuario')
    registros_lp:           Mapped[List["RegistrosCalculoLp"]] = db.relationship('RegistrosCalculoLp', back_populates='usuario')
    automacoes:             Mapped["AutomacaoLog"] = db.relationship("AutomacaoLog", back_populates="usuario")
    acesso_detalhado:       Mapped[List["AcessoDetalhado"]] = db.relationship('AcessoDetalhado', back_populates='usuario')
    processo_goiasprev:     Mapped[List["ProcessosGoiasprev"]] = db.relationship('ProcessosGoiasprev', back_populates='usuario')
    processo_log:           Mapped[List["LogDocumentosSEI"]] = db.relationship('LogDocumentosSEI', back_populates='usuario')
    progressoes_promove:    Mapped[List["Progressao"]] = db.relationship('Progressao', back_populates="usuario")
    justificativas:         Mapped[List["Justificativa"]] = db.relationship('Justificativa', back_populates='usuario')
    auditorias:             Mapped[List["Auditoria"]] = db.relationship('Auditoria', back_populates='usuario')
    devolucoes:             Mapped[List["Devolucao"]] = db.relationship('Devolucao', back_populates='usuario')
    locks_lp:               Mapped[List["LocksLP"]] = db.relationship('LocksLP', back_populates='usuario')
    processos_lp_historico: Mapped[List["ProcessoLpHistorico"]] = db.relationship("ProcessoLpHistorico", back_populates="usuario")
    servidor:               Mapped["Servidor"] = db.relationship('Servidor', back_populates='usuario')
    # ferias_coletivas:       Mapped["AnalisesFeriasColetivas"] = db.relationship('AnalisesFeriasColetivas', back_populates="usuario")
    # acessos:                Mapped[List["Acesso"]] = db.relationship('Acesso', back_populates='usuario')
    # solicitacoes:           Mapped[List["Solicitacao"]] = db.relationship('Solicitacao', back_populates='usuario')
    # logs:                   Mapped[List["Log"]] = db.relationship('Log', back_populates='usuario')
    # acesso_dashboard:       Mapped[List["AcessoDashboard"]] = db.relationship('AcessoDashboard', back_populates='usuario')
    # pendencias_sfr:         Mapped[List["PendenciaSFR"]] = db.relationship('PendenciaSFR', back_populates='usuario')
    # registros_lp:           Mapped[List["RegistrosCalculoLp"]] = db.relationship('RegistrosCalculoLp', back_populates='usuario')
    # automacoes:             Mapped["AutomacaoLog"] = db.relationship("AutomacaoLog", back_populates="usuario")
    # acesso_detalhado:       Mapped[List["AcessoDetalhado"]] = db.relationship('AcessoDetalhado', back_populates='usuario')
    # processo_goiasprev:     Mapped[List["ProcessosGoiasprev"]] = db.relationship('ProcessosGoiasprev', back_populates='usuario')
    # processo_log:           Mapped[List["LogDocumentosSEI"]] = db.relationship('LogDocumentosSEI', back_populates='usuario')
    ferias_cadastradas:     Mapped[List["SolicitacaoFerias"]] = db.relationship('SolicitacaoFerias', back_populates='usuario')
    cadastros_terceirizado: Mapped[List["CadastroTerceirizado"]] = db.relationship('CadastroTerceirizado', back_populates='usuario')
    atestados_cadastrados:  Mapped[List["SolicitacaoAtestado"]] = db.relationship('SolicitacaoAtestado', back_populates='usuario')
    acessos_cre:            Mapped[List["AcessosCRE"]] = db.relationship('AcessosCRE', back_populates='usuario')
    acertos_efetivos:       Mapped[List["AcertoEfetivo"]] = db.relationship('AcertoEfetivo', back_populates='usuario')
    registros_docs_siap:    Mapped[List["RegistroDocsSiap"]] = db.relationship('RegistroDocsSiap', back_populates='usuario')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {"id": self.id, "servidor_id": self.servidor_id, "atualizado_em": self.atualizado_em, "criado_em": self.criado_em}

    def sistemas_acessos(self) -> list:
        """Retorna uma lista de ids de sistemas que o usuário tem permissão para acessar."""
        return list({ sistema.sistema_id for sistema in self.acessos })