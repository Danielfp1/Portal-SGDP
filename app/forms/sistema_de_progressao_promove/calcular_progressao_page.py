from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField
from wtforms.validators import ValidationError

from ._campos_calcular_progressao_page import *

class Servidor_section(FlaskForm):
    nome_servidor = StringField(
        label="Nome do servidor:",
        validators=[
            validators.DataRequired()
        ]
    )
    cpf_servidor = StringField(
        label="CPF do servidor:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "placeholder": "Digite o CPF do servidor",
            "maxlength": 14
        }
    )
    vinculo_servidor = SelectField(
        label="Vínculo:",
        choices=["Nenhum vínculo encontrado"], # To-do: Colocar um get para buscar os vínculos e atrelar as choices
        validators=[                                            # ref: https://wtforms.readthedocs.io/en/2.3.x/fields/
            validators.DataRequired()
        ],
        render_kw={
            "placeholder": "Vínculo"
        }
    )
    aposentadoria_especial = SelectField(
        label="Aposentadoria especial?",
        choices=["Não possui direito", "Possui direito"],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "placeholder": "Selecione se o servidor possui direito a aposentadoria especial."
        }
    )


class Dados_servidor(FlaskForm):
    nivel_atual_servidor = SelectField(
        label="Nível Atual",
        choices=NIVEIS,
        validators=[
            validators.DataRequired()
        ]
    )
    data_enquadramento_servidor = DateField(
        label="Data do Enquadramento",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ]
    )
    data_inicio_pontos_servidor = DateField(
        label="Data de Início dos Pontos",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ]
    )
    pontos_excedentes_servidor = IntegerField(
        label="Pontuação Excedente da Última Evolução",
        validators=[
            validators.DataRequired()
        ]
    )


class Afastamentos(FlaskForm):
    data_inicio_afastamento = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        validators=[
            validators.Optional()
        ]
    )
    data_fim_afastamento = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        validators=[
            validators.Optional()
        ]
    )
    total_dias_afastamento = IntegerField(
        label="Total de Dias",
        validators=[
            validators.Optional()
        ]
    )
    tipo_afastamento = SelectField(     # ref: https://www.jusbrasil.com.br/legislacao/3012441593/lei-23241-25-go
        label="Tipo do Afastamento",        # Art. 5º
        choices=AFASTAMENTOS,           # To-do: Ver como relacionar a tabela de afastamentos adicionados com o Form, criarum form de list
        validators=[
            validators.Optional()
        ]
    )
    situacao_afastamento = StringField(
        label="Situação",
        validators=[
            validators.Optional()
        ]
    )

    def validate_data_fim_afastamento(self, field):
        if field.data > self.data_inicio_afastamento.data:
            return True
        else:
            raise ValidationError("A data fim do afastamento é menor que a data de início do mesmo.")


class Desempenho_atribuicoes(FlaskForm):
    pontuacao_mensal_desempenho = FloatField(
        label="Pontuação Mensal",
        validators=[
            validators.DataRequired()
        ]
    )
    pontuacao_semestral_desempenho = FloatField(
        label="Pontuação Diária",
        validators=[
            validators.DataRequired()
        ]
    )
    pontuacao_final_desempenho = FloatField(
        label="Ciclo de Evolução",
        validators=[
            validators.DataRequired()
        ]
    )


class Aperfeicoamentos(FlaskForm):
    data_validacao_aperfeicoamento = DateField(
        label="Data de Conclusão",
        format="%d-%m-%Y",
        validators=[
            validators.Optional()
        ]
    )
    carga_horaria_aperfeicoamento = IntegerField(
        label=Markup("Carga horária<br/>(Em horas)"),
        validators=[
            validators.Optional()
        ]
    )
    tipo_atividade_aperfeicoamento = SelectField(
        label="Tipo da Atividade de Capacitação",
        choices=APERFEICOAMENTOS,
        validators=[
            validators.Optional()
        ]
    )


class Titulacoes_academicas(FlaskForm):
    data_validacao_titulacoes = DateField(
        label="Data de Conclusão",
        format="%d-%m-%Y",
        validators=[
            validators.Optional()
        ]
    )
    tipo_titulacoes = SelectField(
        label="Tipo de Titulação",
        choices=TITULACOES,
        validators=[
            validators.Optional()
        ]
    )


class Cargo_comissao(FlaskForm):
    simbolo_cargo_comissao = SelectField(
        label="Símbolo",
        choices=sorted(CARGO_EM_COMISSAO),
        render_kw={
            "aria-label": "Selecione o símbolo do cargo em comissão executado pelo servidor"
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_comissao = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início do exercício do cargo em comissão executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_comissao = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício do cargo em comissão executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_comissao = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de cargo em comissão ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


class Fcs_grats(FlaskForm):
    simbolo_fcs_grats = StringField(
        label="Símbolo",
        render_kw={
            "aria-label": "Selecione o símboloda da FC ou GRAT recebida pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    valor_fcs_grats = SelectField(
        label="Valor",
        choices=FCS_GRATS,
        render_kw={
            "aria-label": "Selecione o valor da função comissionada ou gratificada recebida pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_fcs_grats = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início do exercício da função comissionada ou gratificada executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_fcs_grats = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício da função comissionada ou gratificada executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_fcs_grats = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de função comissionada ou gratificada ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


class Funcao_designada(FlaskForm):
    selecione_funcao_designada = SelectField(
        label="Selecione",
        choices=FUNCAO_DESIGNADA,
        render_kw={
            "aria-label": "Selecione se houve exercício de funcao designada executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_funcao_designada = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início do exercício da funcao designada executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_funcao_designada = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício da funcao designada executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_funcao_designada = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de funcao designada ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


# gestor ou fiscal de contratos ou convênios
# agente de contratação
class Atuacao_gestor(FlaskForm):
    faixa_atuacao_gestor = SelectField(
        label="Faixa",
        choices=AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS,
        render_kw={
            "aria-label": "Selecione a faixa de atuação como agente de contratação do servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_atuacao_gestor = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início de atuação como agente de contratação executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_atuacao_gestor = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício de atuação como agente de contratação executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_atuacao_gestor = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de atuação como agente de contratação ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )



class Atuacao_agente(FlaskForm):
    faixa_atuacao_agente = IntegerField(
        label="Qt. Processos",
        render_kw={
            "aria-label": "Selecione a faixa de atuação como agente de contratação executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_atuacao_agente = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início de atuação como agente de contratação executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_atuacao_agente = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício de atuação como agente de contratação executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_atuacao_agente = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de atuação como agente de contratação ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


class Atuacao_conselho(FlaskForm):
    selecione_atuacao_conselho = SelectField(
        label="Selecione",
        choices=CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO,
        render_kw={
            "aria-label": "Selecione se houve exercício de atuação em conselho executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_atuacao_conselho = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início de atuação em conselho executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_atuacao_conselho = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício de atuação em conselho executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_atuacao_conselho = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de atuação em conselho ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


class Atuacao_prioritaria(FlaskForm):
    selecione_atuacao_prioritaria = SelectField(
        label="Selecione",
        choices=PRIORITARIA,
        render_kw={
            "aria-label": "Selecione se houve exercício de atuação prioritária executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_inicio_atuacao_prioritaria = DateField(
        label="Data de Início",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de início de atuação prioritária executado pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_fim_atuacao_prioritaria = DateField(
        label="Data de Fim",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de fim do exercício de atuação prioritária executado pelo servidor. Deixe em branco em caso de ainda estar em exercício."
        },
        validators=[
            validators.Optional()
        ]
    )
    sem_data_fim_atuacao_prioritaria = BooleanField(
        label="Sem Data Fim",
        render_kw={
            "aria-label": "Marque esta opção caso o exercício de atuação prioritária ainda esteja em efeito."
        },
        validators=[
            validators.Optional()
        ]
    )


class Pub_artigos_issn(FlaskForm):
    faixa_pub_artigos_issn = SelectField(
        label="Faixa",
        choices=ISSN,
        render_kw={
            "aria-label": "Selecione a faixa da publicação do artigo ou pesquisa científica com ISSN publicadas pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    quantidade_pub_artigos_issn = IntegerField(
        label="Quantidade",
        render_kw={
            "aria-label": "Digite a quantidade de publicações de artigos ou pesquisas científicas com ISSN publicadas pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_validacao_pub_artigos_issn = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de validação da publicação"
        },
        validators=[
            validators.Optional()
        ]
    )


class Pub_livros(FlaskForm):
    faixa_pub_livros = SelectField(
        label="Faixa",
        choices=ISBN,
        render_kw={
            "aria-label": "Selecione a faixa da publicação dos livros publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    quantidade_pub_livros = IntegerField(
        label="Quantidade",
        render_kw={
            "aria-label": "Digite a quantidade de publicações de livros publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_validacao_pub_livros = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de validação da publicação"
        },
        validators=[
            validators.Optional()
        ]
    )


class Pub_artigos_eventos(FlaskForm):
    faixa_pub_artigos_eventos = SelectField(
        label="Faixa",
        choices=EVENTOS_CIENTIFICOS,
        render_kw={
            "aria-label": "Selecione a faixa da publicação de artigos ou pesquisas científicas aprovadas em eventos científicos publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    quantidade_pub_artigos_eventos = IntegerField(
        label="Quantidade",
        render_kw={
            "aria-label": "Digite a quantidade de publicações de artigos ou pesquisas científicas aprovadas em eventos científicos publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_validacao_pub_artigos_eventos = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de validação da publicação"
        },
        validators=[
            validators.Optional()
        ]
    )


class Registro_patente(FlaskForm):
    faixa_registro_patente = SelectField(
        label="Faixa",
        choices=PATENTE_CULTIVAR,
        render_kw={
            "aria-label": "Selecione a faixa de registro de patente ou cultivar publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    quantidade_registro_patente = IntegerField(
        label="Quantidade",
        render_kw={
            "aria-label": "Digite a quantidade de registro de patente ou cultivar publicados pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_validacao_registro_patente = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de validação da publicação"
        },
        validators=[
            validators.Optional()
        ]
    )


class Estagio_pos_doutoral(FlaskForm):
    faixa_estagio_pos_doutoral = SelectField(
        label="Faixa",
        choices=POS_DOUTORAL_NO_ORGAO,
        render_kw={
            "aria-label": "Selecione a faixa do estágio pós-doutoral desenvolvido pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    quantidade_estagio_pos_doutoral = IntegerField(
        label="Quantidade",
        render_kw={
            "aria-label": "Digite a quantidade do estágio pós-doutoral desenvolvido pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    data_validacao_estagio_pos_doutoral = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        render_kw={
            "aria-label": "Digite a data de validação da publicação"
        },
        validators=[
            validators.Optional()
        ]
    )


class Pontuacoes_mensais(FlaskForm):
    cargo_comissao = FormField(Cargo_comissao)
    fcs_grats = FormField(Fcs_grats)
    funcao_designada = FormField(Funcao_designada)
    atuacao_agente = FormField(Atuacao_agente)
    atuacao_gestor = FormField(Atuacao_gestor)
    atuacao_conselho = FormField(Atuacao_conselho)
    atuacao_prioritaria = FormField(Atuacao_prioritaria)


class Pontuacoes_unicas(FlaskForm):
    pub_artigos_issn = FormField(Pub_artigos_issn)
    pub_livros = FormField(Pub_livros)
    pub_artigos_eventos = FormField(Pub_artigos_eventos)
    registro_patente = FormField(Registro_patente)
    estagio_pos_doutoral = FormField(Estagio_pos_doutoral)


class Requisitos_obrigatorios_section(FlaskForm):
    dados_servidor = FormField(Dados_servidor)
    afastamentos = FormField(Afastamentos)
    desempenho_atribuicoes = FormField(Desempenho_atribuicoes)
    aperfeicoamentos = FormField(Aperfeicoamentos)


class Requisitos_aceleradores_section(FlaskForm):
    titulacoes_academicas = FormField(Titulacoes_academicas)


class Assuncoes_responsabilidades_section(FlaskForm):
    pontuacoes_mensais = FormField(Pontuacoes_mensais)
    pontuacoes_unicas = FormField(Pontuacoes_unicas)


class Calcular_progressao_form(FlaskForm):
    servidor_section = FormField(Servidor_section)
    requisitos_obrigatorios_section = FormField(Requisitos_obrigatorios_section)
    requisitos_aceleradores_section = FormField(Requisitos_aceleradores_section)
    assuncoes_responsabilidades_section = FormField(Assuncoes_responsabilidades_section)