from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField
from wtforms.validators import ValidationError


class Servidor_section(FlaskForm):
    nome_servidor = StringField(
        validators=[
            validators.DataRequired()
        ]
    )
    cpf_servidor = StringField(
        validators=[
            validators.DataRequired()
        ]
    )
    vinculo_servidor = SelectField(
        choices=("vinculo_01", "vinculo_02", "vinculo_03"), # To-do: Colocar um get para buscar os vínculos e atrelar as choices
        validators=[                                            # ref: https://wtforms.readthedocs.io/en/2.3.x/fields/
            validators.DataRequired()
        ]
    )


class Dados_servidor(FlaskForm):
    nivel_atual_servidor = SelectField(
        label="Nível Atual",
        choices=("A", "B", "C", "D", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S"),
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
            validators.Optional()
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
        choices=(                       # To-do: Ver como relacionar a tabela de afastamentos adicionados com o Form, criarum form de list
            "Licença para tratamento de saúde (Superior a 180 dias no ciclo de evolução)",
            "Afastamento por doença de notificação compulsória (Superior a 180 dias no ciclo de evolução)",
            "Licença por doença em pessoa da família",
            "Participação em competição esportiva",
            "Período cedido para órgão ou entidade que não integra o Poder Executivo estadual",
            "Período de cessão",
            "Exercício de mandato eletivo federal, estadual, distrital ou municipal",
            "Licença para o desempenho de mandato classista",
            "Desempenho de mandato diretivo em empresa pública e em sociedade de economia mista",
            "Afastamento para participação em programa de treinamento regularmente instituído ou de pós-gradução stricto sensu",
            "Período em exercício em outros cargos efetivos, empregos públicos ou funções temporárias ocupados anteriormente ao provimento no cargo atual",
            "Período em exercício em cargos comissionados não concomitantes com o cargo efetivo",
            "Período anterior ao ato de enquadramento na carreira atual ou de aproveitamento em novo cargo",
            "Período de inabilitação funcional no cumprimento de penalidade por transgressão disciplinar",
            "Período de licença para tratar de interesses particulares",
            "Período de falta injustificada"
        ),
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
        label="Pontuação Semestral",
        validators=[
            validators.DataRequired()
        ]
    )
    pontuacao_final_desempenho = FloatField(
        label="Pontuação Final por Ciclo de Evolução",
        validators=[
            validators.DataRequired()
        ]
    )


class Aperfeicoamentos(FlaskForm):
    data_validacao_aperfeicoamento = DateField(
        label="Data de Validação",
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
        choices=("Educação", "Artes e humanidades", "Ciências sociais, jornalismo e informação", "Negócios, administração e direito", "Ciências naturais, matemática e estatística", "Computação e Tecnologias da Informação e Comunicação (TIC)", "Engenharia, produção e construção", "Agricultura, silvicultura, pesca e veterinária", "Saúde e bem-estar", "Serviços", "Outros Cursos"),
        validators=[
            validators.Optional()
        ]
    )


class Titulacoes_academicas(FlaskForm):
    data_validacao_titulacoes = DateField(
        label="Data de Validação",
        format="%d-%m-%Y",
        validators=[
            validators.Optional()
        ]
    )
    tipo_titulacoes = SelectField(
        label="Tipo de Titulação",
        choices=("Gradução", "Especialização", "Mestrado", "Doutorado"),
        validators=[
            validators.Optional()
        ]
    )


class Cargo_comissao(FlaskForm):
    simbolo_cargo_comissao = SelectField(
        label="Símbolo",
        choices=(),
        render_kw={
            "aria-label": "Selecione o símbolo do cargo em comissão executado pelo servidor."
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
    valor_fcs_grats = SelectField(
        label="Valor",
        choices=(),
        render_kw={
            "aria-label": "Selecione o valor da função comissionada ou gratificada executado pelo servidor."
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
        choices=(),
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


class Atuacao_agente(FlaskForm):
    faixa_atuacao_agente = SelectField(
        label="Faixa",
        choices=(),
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
        choices=(),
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
        choices=(),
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
        choices=(),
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
        choices=(),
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
        choices=(),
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
        choices=(),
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
        choices=(),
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