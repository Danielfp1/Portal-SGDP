# =================================================================================================================================================================
# Imports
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
    def __init__ (self, id_funcionario: str, id_empresa: str, cpf_funcionario: str, nome_funcionario: str, id_cargo: str, cargo_funcionario: str, status_funcionario: str = "ativo"):
        self.id_funcionario = id_funcionario
        self.id_empresa = id_empresa
        self.cpf_funcionario = cpf_funcionario
        self.nome_funcionario = nome_funcionario
        self.id_cargo = id_cargo
        self.cargo_funcionario = cargo_funcionario
        self.status_funcionario = status_funcionario

    def __repr__(self):
        return f"Funcionario: {{id_funcionario: {self.id_funcionario}, id_empresa: {self.id_empresa},  cpf_funcionario: {self.cpf_funcionario},  nome_funcionario: {self.nome_funcionario},  id_cargo: {self.id_cargo},  cargo_funcionario: {self.cargo_funcionario},  status_funcionario: {self.status_funcionario}}}"

    def to_dict(self) -> dict:
        return {
            "id_funcionario": self.id_funcionario,
            "id_empresa": self.id_empresa,
            "cpf_funcionario": self.cpf_funcionario,
            "nome_funcionario": self.nome_funcionario,
            "id_cargo": self.id_cargo,
            "cargo_funcionario": self.cargo_funcionario,
            "status_funcionario": self.status_funcionario
        }