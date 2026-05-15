# Níveis, também, são utilizados pelo controle_progressao_page.py
NIVEIS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S")

AFASTAMENTOS = (
    # =========================================================================================================
    # Lei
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
    "Período de falta injustificada",

    # =========================================================================================================
    "Licença para Tratamento de Saúde",
    "Licença para Tratamento de Saúde - A partir do 16 dia - Requisitado Externo - RPPS",
    "Licença para Tratamento de Saúde - Decisão Judicial",
    "Licença para Tratamento de Saúde - RGPS (INSS)",
    "Licença para Tratamento de Saúde - Requisitado Externo",
    "Licença para Tratamento de Saúde - Requisitado Externo - Ônus Compartilhado",
    "Licença para Tratamento de Saúde - Requisitado Externo RJ/TO/PE",
    "Licença para Tratamento de Saúde de Pessoa da Família - Militar",
    "Prorrogação de Licença para Tratamento de Saúde",
    "Prorrogação de Licença para Tratamento de Saúde - Decisão Judicial",
    "Prorrogação de Licença para Tratamento de Saúde - RGPS (INSS)"
)

APERFEICOAMENTOS = (
    "Educação",
    "Artes e humanidades", 
    "Ciências sociais, jornalismo e informação",
    "Negócios, administração e direito",
    "Ciências naturais, matemática e estatística",
    "Computação e Tecnologias da Informação e Comunicação (TIC)",
    "Engenharia, produção e construção",
    "Agricultura, silvicultura, pesca e veterinária",
    "Saúde e bem-estar",
    "Serviços",
    "Outros Cursos"
)

TITULACOES = (
    "Graduação de nível superior",
    "Pós-graduação lato sensu – Especialização",
    "Pós-graduação stricto sensu – Mestrado",
    "Pós-graduação stricto sensu – Doutorado"
)
############################
##### PONTUAÇÃO MENSAL #####
############################

CARGO_EM_COMISSAO = (
    # ========== Pontuação Mensal: 0,5 ==========
    "DAI-2",
    "DAI-3",
    "DAID-3",
    "DAID-4",
    "DAID-5",
    "DAID-6",
    "DAID-7",
    "DAID-8",
    "DAID-9",
    "DAID-10",
    "DAID-11",
    "DAID-12",
    "DAID-13",
    "DAID-14",

    # ========== Pontuação Mensal: 0,667 ==========
    "DAI-1",
    "DAID-1",
    "DAID-1B",
    "DAID-2",
    "AE-1",
    "AE-2",

    # ========== Pontuação Mensal: 0,8 ==========
    "DAS-5",
    "DAS-6",
    "DAS-7",
    "DAID-1A",
    "AEG",

    # ========== Pontuação Mensal: 0,889 ==========
    "DAS-3",
    "DAS-4",

    # ========== Pontuação Mensal: 1 ==========
    "DAS-1",
    "DAS-2"
)

FCS_GRATS = (
    # ========== Pontuação Mensal: 0,333 ==========
    "até R$ 750,00",
    # ========== Pontuação Mensal: 0,364 ==========
    "R$ 751,00 a R$ 1.200,00",
    # ========== Pontuação Mensal: 0,4 ==========
    "R$ 1.201,00 a R$ 1.650,00",
    # ========== Pontuação Mensal: 0,444 ==========
    "R$ 1.651,00 a R$ 2.250,00",
    # ========== Pontuação Mensal: 0,5 ==========
    "acima de R$ 2.250,00"
)

FUNCAO_DESIGNADA = (
    # ========== Pontuação Mensal: 0,333 ==========
    "Não houve",
    "Houve exercício"
)

AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS = (
    # ========== Pontuação Mensal: 0,333 ==========
    "V",
    # ========== Pontuação Mensal: 0,364 ==========
    "IV",
    # ========== Pontuação Mensal: 0,4 ==========
    "III",
    # ========== Pontuação Mensal: 0,444 ==========
    "II",
    # ========== Pontuação Mensal: 0,5 ==========
    "I"
)

CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO = (
    # ========== Pontuação Mensal: 0,333 ==========
    "Não houve",
    "Houve exercício"
)

PRIORITARIA = (
    # ========== Pontuação Mensal: 0,333 ==========
    "Não houve",
    "Houve exercício"
)

############################
##### PONTUAÇÃO ÚNICA ######
############################

ISSN = (
    # ========== Pontuação por publicação: 0,5 ==========
    "Artigo científico completo publicado em periódico com ISSN e não indexado em base de dados",
    # ========== Pontuação por publicação: 3 ==========
    "Artigo científico completo publicado em periódicos indexados em base de dados reconhecidos nacional ou internacionalmente com ISSN"
)

ISBN = (
    # ========== Pontuação por publicação: 1 ==========
    "Organizador de livro",
    # ========== Pontuação por publicação: 3 ==========
    "Capítulo de livro",
    # ========== Pontuação por publicação: 6 ==========
    "Livro completo"
)

EVENTOS_CIENTIFICOS = (
    # ========== Pontuação por publicação: 1 ==========
    "Estadual",
    # ========== Pontuação por publicação: 2 ==========
    "Regional",
    # ========== Pontuação por publicação: 3 ==========
    "Nacional",
    # ========== Pontuação por publicação: 4 ==========
    "Internacional"
)

PATENTE_CULTIVAR = (
    # ========== Pontuação por publicação: 6 ==========
    "Registro de patente",
    # ========== Pontuação por publicação: 6 ==========
    "Registro de cultivar"
)

POS_DOUTORAL_NO_ORGAO = (
    # ========== Pontuação ==========
    "Pós-doutorado — igual a 6 (seis) meses",
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 6 (seis) meses e menor ou igual a 12 (doze) meses",
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 12 (doze) meses e menor ou igual a 24 (vinte e quatro) meses",
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 24 (vinte e quatro) meses e menor que 48 (quarenta e oito meses)",
    # ========== Pontuação ==========
    "Pós-doutorado — maior ou igual a 48 (quarenta e oito meses)"
)