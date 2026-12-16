# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import base64
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

EMEC_DETALHAMENTO_BASE = (
    "https://emec.mec.gov.br/emec/consulta-cadastro/detalhamento/"
    "d96957f455f6405d14c6542552b0f6eb/"
)


def gerar_url_emec(codigo_ies: Optional[int]) -> Optional[str]:
    if not codigo_ies:
        return None
    cod_b64 = base64.b64encode(str(int(codigo_ies)).encode("utf-8")).decode("ascii")
    return f"{EMEC_DETALHAMENTO_BASE}{cod_b64}"


# =================================================================================================================================================================
# Model de Instituição de Ensino Superior (Cadastro e-MEC)
# =================================================================================================================================================================


class InstituicaoEmec(db.Model):
    __tablename__ = "SGDP_SISTEMA_PROGRESSAO_PROMOCAO_IES_EMEC"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo_ies: Mapped[int] = mapped_column(unique=True, index=True)
    sigla: Mapped[Optional[str]] = mapped_column(String(60), nullable=True, index=True)
    nome: Mapped[str] = mapped_column(String(300), index=True)
    uf: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, index=True)
    municipio: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    organizacao_academica: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    tipo_credenciamento: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    categoria: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    categoria_administrativa: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    situacao: Mapped[Optional[str]] = mapped_column(String(60), nullable=True, index=True)
    data_ato_criacao: Mapped[Optional[date]] = mapped_column(nullable=True)
    data_descredenciamento: Mapped[Optional[date]] = mapped_column(nullable=True)
    url_emec: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

    # Colunas legadas/importação direta do CSV e-MEC
    CODIGO_DA_IES: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    NOME_DA_IES: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    CATEGORIA_DA_IES: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    COMUNITARIA: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    CONFESSIONAL: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    FILANTROPICA: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    CODIGO_MUNICIPIO_IBGE: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    SITUACAO_IES: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "codigo_ies": self.codigo_ies,
            "sigla": self.sigla or "",
            "nome": self.nome or "",
            "uf": self.uf or "",
            "municipio": self.municipio or "",
            "organizacao_academica": self.organizacao_academica or "",
            "tipo_credenciamento": self.tipo_credenciamento or "",
            "categoria": self.categoria or "",
            "situacao": self.situacao or "",
            "url_emec": self.url_emec or gerar_url_emec(self.codigo_ies),
        }
