# =================================================================================================================================================================
# Imports
import re
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING

# Imports de terceiros

# Imports locais

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_gestao_de_riscos.Diferenciacao import Diferenciacao

# =================================================================================================================================================================

class Funcionario:
    def __init__ (
            self, 
            codigo_rh: str | None = None,
            id_empresa: str | None = None,
            cpf: str | None = None,
            nome: str | None = None,
            id_cargo: str | None = None,
            cargo: str | None = None,
            id_setor: str | None = None,
            setor: str | None = None,
            status: str = "ativo"
        ):
        self._codigo_rh = codigo_rh
        self._id_empresa = id_empresa
        self.cpf = cpf
        self.nome = nome
        self.id_cargo = id_cargo
        self.cargo = cargo
        self._id_setor = id_setor
        self.setor = setor
        self.status = status

    def __repr__(self):
        return f"Funcionario: {{codigo_rh: {self._codigo_rh}, id_empresa: {self._id_empresa},  cpf: {self.cpf},  nome: {self.nome},  id_cargo: {self.id_cargo},  cargo: {self.cargo}, id_setor: {self._id_setor}, setor: {self.setor},  status: {self.status}}}"

    def to_dict(self) -> dict:
        return {
            "codigo_rh": self._codigo_rh,
            "id_empresa": self._id_empresa,
            "cpf": self.cpf,
            "nome": self.nome,
            "id_cargo": self.id_cargo,
            "cargo": self.cargo,
            "id_setor": self._id_setor,
            "setor": self.setor,
            "status": self.status
        }

    @property
    def codigo_rh(self):
        return self._codigo_rh
    @codigo_rh.setter
    def codigo_rh(self, codigo_rh: str):
        try:
            self._codigo_rh = int(codigo_rh)
        except Exception:
            raise  Exception(rf"Valor inserido para o Vínculo do servidor não é válido. Vínculo: {codigo_rh}")

    @property
    def id_empresa(self):
        return self._id_empresa
    @id_empresa.setter
    def id_empresa(self, id_empresa: str):
        try:
            self._id_empresa = int(id_empresa)
        except Exception:
            raise  Exception(rf"Valor inserido para o código da empresa não é válido. Código da empresa: {id_empresa}")

    @property
    def id_setor(self):
        return self._id_setor
    @id_setor.setter
    def id_setor(self, id_setor: str):
        try:
            self._id_setor = int(id_setor)
        except Exception:
            raise  Exception(rf"Valor inserido para setor não é válido. Setor: {self.id_setor}")