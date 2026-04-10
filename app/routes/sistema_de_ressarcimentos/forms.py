from re import match
from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, validators, SelectField
# ===================================================================================================================================================
# ===================================================================================================================================================
_LISTA_MESES = {1: "Todos os meses", 2: "Janeiro", 3: "Fevereiro", 4: "Março", 5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto", 9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"}
_LISTA_ANOS = {0: "Todos os anos"}
_LISTA_ANOS.update({
    ano: str(ano)
    for ano in range(datetime.today().year, datetime.today().year - 100, -1
)})

class Query_filters(FlaskForm):
    def validate_query(self, field):
        _data = field.data.strip()
        if match("^[\w\d\s-]*$", _data):
            field.data = _data
            return
        raise validators.ValidationError(rf"O dado de busca digitado é inválido. Dado digitado: {_data}")

    opcao_meses = SelectField(
        choices=[_LISTA_MESES[i] for i in range(1, 13)],
        validators=[validators.DataRequired()]
    )
    opcao_anos = SelectField(
        choices=[_LISTA_ANOS[ano] for ano in _LISTA_ANOS],
        validators=[validators.DataRequired()]
    )
    query = StringField(
        validators=[
            validators.Optional()]
    )
    submit = SubmitField(
        label="Buscar"
    )


# class visualizar_cessao(FlaskForm):
#    pass

