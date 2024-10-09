from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, datetime

from app.config.db import db

from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from app.models.Usuario import Usuario
    from app.models.Endereco import Endereco
    from app.models.Contato import Contato
    from app.models.Vinculo import Vinculo
    from app.models.Atendimento import Atendimento

class Servidor(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SERVIDORES'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    cpf:                Mapped[str] = mapped_column(unique=True)
    nome:               Mapped[str]
    data_nascimento:    Mapped[date]
    sexo:               Mapped[str]
    rg:                 Mapped[str]
    escolaridade:       Mapped[str]
    nome_mae:           Mapped[str]
    atualizado_em:      Mapped[datetime]
    criado_em:          Mapped[datetime]

    # Define os relacionamentos com outras tabelas
    usuario:           Mapped["Usuario"] = db.relationship("Usuario", back_populates='servidor')
    enderecos:         Mapped[List["Endereco"]] = db.relationship("Endereco", back_populates='servidor')
    contatos:          Mapped[List["Contato"]] = db.relationship("Contato", back_populates='servidor')
    vinculos:          Mapped[List["Vinculo"]] = db.relationship("Vinculo", back_populates='servidor')
    atendimentos:      Mapped[List["Atendimento"]] = db.relationship("Atendimento", back_populates='servidor')