from datetime import date

from flask_wtf import FlaskForm
from wtforms import SubmitField, FormField, validators, IntegerField, DateField
from flask_wtf.file import FileField, FileRequired, FileAllowed

class Excel_file(FlaskForm):
    file = FileField(
        label="Escolha o arquivo Excel para ser usado:",
        validators=[
            FileRequired(),
            FileAllowed(["xlsx", "xlsm"], "Arquivo selecionado não é um arquivo Excel")
        ]
    )


class Diario_oficial(FlaskForm):
    # numero_diario = IntegerField(
        # label="Número do Diário Oficial",
        # validators=[validators.input_required()]
    # )
    # data_pub_diario = DateField(
        # label="Data de publicação do Diário Oficial",
        # validators=[validators.DataRequired()],
        # format="%Y-%m-%d"
    # )
    inicio_folha = DateField(
        label="Data de ínicio da folha",
        validators=[validators.DataRequired()],
        format="%Y-%m-%d"
    )


class Pagamento_especial(FlaskForm):
    excel_file = FormField(Excel_file)
    diario_oficial = FormField(Diario_oficial)
    
    submit = SubmitField(
        label="Enviar Dados"
    )

    def validate_pagamento_especial(form: FlaskForm) -> bool:
        errors = list()

        if form.excel_file.validate(form) and form.diario_oficial.validate(form):
            # if not form.diario_oficial.data_pub_diario.data > date.today() and not form.diario_oficial.inicio_folha.data > date.today():
                return True, "sucesso"
            # else:
                # errors.append("Data de publicação do Diário Oficial ou do Ínicio da folha maior que o dia de hoje.")

        if "excel_file" in form.errors:
            errors.append(f"{form.errors["excel_file"]["file"][0]}")
        if "diario_oficial" in form.errors:
            if "numero_diario" in form.errors["diario_oficial"]:
                errors.append(f"{form.errors["diario_oficial"]["numero_diario"][0]}")
            if "data_pub_diario" in form.errors["diario_oficial"]:
                errors.append(f"{form.errors["diario_oficial"]["data_pub_diario"][0]}")
        return False, errors