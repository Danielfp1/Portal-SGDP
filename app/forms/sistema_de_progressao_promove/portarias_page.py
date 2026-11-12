import re

from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, MonthField, FieldList, FileField
from wtforms.validators import ValidationError
from wtforms.form import FormMeta
from flask_wtf.file import FileRequired, FileAllowed



class Portaria_progressao(FlaskForm):
    nro_processo = IntegerField(
        label="Nro. do Processo:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número do processo onde a Portaria será gerada pelo sistema."
        }
    )
    id_unidade = SelectField(
        label="Unidade:",
        choices=[("23850", "SEDUC/CSEF")],
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número da unidade onde a Portaria será gerada pelo sistema."
        }
    )
    numero_portaria = IntegerField(
        label="Nro. da Portaria:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número da Portaria que será gerada pelo sistema."
        }
    )
    dt_implementacao = DateField(
        label="15 dia útil do mês atual:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Data de implementação dos efeitos financeiros das progressões inseridas na portaria."
        }
    )
    gerar_progressao = SubmitField(
        label="Gerar Portaria",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label":"Botão de geração da Portaria."
        }
    )


class Anexar_portaria(FlaskForm):
    portaria = IntegerField(
        label="Nro. da portaria",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Digite o número da portaria."
        }
    )
    dt_portaria = DateField(
        label="Data de Publicação",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Data de publicação da portaria no Diário Oficial."
        }
    )
    nro_diario_oficial = IntegerField(
        label="Nro. Diário Oficial",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número do Diário Oficial em que a portaria foi publicada."
        }
    )
    id_unidade = SelectField(
        label="Unidade:",
        choices=[("23850", "SEDUC/CSEF")],
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número da unidade onde a Portaria será gerada pelo sistema."
        }
    )
    pdf_anexar = FileField(
        label="PDF a ser anexado",
        validators=[
            FileRequired(),
            FileAllowed(["pdf"], "Apenas PDFs são permitidos.")
        ],
        render_kw={
            "aria-label": "Dê upload do arquivo PDF a ser anexado nos processos da portaria correspondente."
        }
    )
    submit_confirmar = SubmitField(
        label="Confirmar",
        render_kw={
            "aria-label": "Confirme que deseja anexar o arquivo desejado aos processos dos servidores da portaria inserida."
        }
    )
