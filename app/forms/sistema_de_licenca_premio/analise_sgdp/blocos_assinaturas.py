from flask_wtf import FlaskForm
from wtforms import validators, SelectField
from wtforms.validators import ValidationError


BLOCOS_ORIGEM = [
    (0, "Selecione"),
    (1954782, "1 - Professor (Superintendente)"),
    (1954775, "2 - Professor (Superintendente)"),
    (1954778, "3 - Administrativo (Superintendente)"),
    (1954780, "4 - Administrativo (Superintendente)")
]
BLOCOS_ASSINATURAS = [
    (0, "Selecione"),
    (1954785, "5 - Professor (Gerente e Secretária)"),
    (1954786, "6 - Professor (Gerente e Secretária)"),
    (1954806, "7 - Administrativo (Gerente e Secretária)"),
    (1954788, "8 - Administrativo (Gerente e Secretária)")
]
BLOCOS_VALIDOS = (1954782, 1954775, 1954778, 1954780, 1954785, 1954786, 1954806, 1954788)

class Configs_blocos_assinaturas(FlaskForm):
    blocos_destino_administrativo = SelectField(
        label="Bloco p/ Administrativo:",
        choices=[bloco for bloco in BLOCOS_ORIGEM + [bloco for bloco in BLOCOS_ASSINATURAS if bloco[0] != 0] if "Administrativo".lower() in bloco[1].lower() or bloco[1].lower() == "Selecione".lower()],
        validators=[
            validators.optional()
        ]
    )
    blocos_destino_professor = SelectField(
        label="Bloco p/ Professor:",
        choices=[bloco for bloco in BLOCOS_ORIGEM + [bloco for bloco in BLOCOS_ASSINATURAS if bloco[0] != 0] if "Professor".lower() in bloco[1].lower() or bloco[1].lower() == "Selecione".lower()],
        validators=[
            validators.optional()
        ]
    )


class Finaliza_blocos_assinaturas(FlaskForm):
    lista_blocos = SelectField(
        label="Bloco de assinaturas:",
        choices=BLOCOS_ASSINATURAS,
        validators=[
            validators.input_required()
        ]
    )


class Encaminhar_documentos_bloco(FlaskForm):
    bloco_origem = SelectField(
        label="Documentos originários do bloco:",
        choices=BLOCOS_ORIGEM,
        validators=[
            validators.input_required()
        ]
    )
    bloco_destino = SelectField(
        label="Encaminhar para o bloco:",
        choices=BLOCOS_ASSINATURAS,
        validators=[
            validators.input_required()
        ]
    )

    def validate_bloco_origem(self, field):
        if int(field.data) not in BLOCOS_VALIDOS:
            raise ValidationError(f"Por favor, selecione um bloco de origem válido. Bloco selecionado: {field.data}")
    def validate_bloco_destino(self, field):
        if int(field.data) not in BLOCOS_VALIDOS:
            raise ValidationError(f"Por favor, selecione um bloco de destino válido. Bloco selecionado: {field.data}")
