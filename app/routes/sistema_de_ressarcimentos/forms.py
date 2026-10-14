from re import match

from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, validators, SelectField


_LISTA_MESES = {
    0: "Todos os meses",
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro"
}


class Query_filters(FlaskForm):

    opcao_mes = SelectField(
        choices=[
            (str(k), v)
            for k, v in _LISTA_MESES.items()
        ],
        validators=[validators.DataRequired()]
    )

    opcao_ano = SelectField(
        choices=[],
        validators=[validators.DataRequired()]
    )

    query = StringField(
        validators=[
            validators.Optional()
        ]
    )

    submit = SubmitField(
        label="Buscar"
    )

    def validate_query(self, field):

        if not field.data:
            return

        _data = field.data.strip()

        if match(r"^[\w\d\s*\-./]+$", _data):
            field.data = _data
            return

        raise validators.ValidationError(
            f"O dado de busca digitado é inválido. "
            f"Dado digitado: {_data}"
        )

    def __init__(self, anos=None, *args, **kwargs):

        super().__init__(*args, **kwargs)

        anos = anos or []

        self.opcao_ano.choices = [
            ("0", "Todos os anos")
        ] + [
            (str(ano), str(ano))
            for ano in anos
        ]