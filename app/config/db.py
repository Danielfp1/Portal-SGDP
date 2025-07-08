# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

# Imports locais

# =================================================================================================================================================================
# Classes
# =================================================================================================================================================================

class Base(DeclarativeBase):
    """Classe base para todos os models do SQL Alchemy."""

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}

    def add(self) -> None:
        """Adiciona a instância do model, mas não commita ainda."""
        from app.config.db import db
        db.session.add(self)

    def save(self) -> None:
        """Salva a instância do model no banco de dados."""
        from app.config.db import db
        db.session.add(self)
        db.session.commit()

    def delete(self) -> None:
        """Remove a instância do model do banco de dados."""
        from app.config.db import db
        db.session.delete(self)
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        """Desfaz as alterações pendentes no banco de dados."""
        from app.config.db import db
        db.session.rollback()

# =================================================================================================================================================================
# Variáveis
# =================================================================================================================================================================

db = SQLAlchemy(model_class=Base)