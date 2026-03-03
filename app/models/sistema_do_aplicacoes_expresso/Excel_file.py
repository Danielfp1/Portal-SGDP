from flask_wtf import FlaskForm
from wtforms import ValidationError, SubmitField
from flask_wtf.file import FileField, FileRequired, FileAllowed

import pandas as pd

class Excel_file(FlaskForm):
    file = FileField(
        label="Escolha o arquivo Excel para ser usado:",
        validators=[
            FileRequired(),
            FileAllowed(["xlsx", "xlsm", "csv"], "Arquivo selecionado não é um arquivo Excel.")
        ]
    )
    submit = SubmitField(
        label="Enviar Arquivo."
    )

    # O nome da função deve conter "validate_" no inicio
    # def validate_file(self, field):
        # try:
            # field.data.stream.seek(0)
            # pd.read_excel(field.data, engine="openpyxl")
        # except Exception:
            # raise ValidationError("Arquivo Excel inválido.")