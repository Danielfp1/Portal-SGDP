# ========================================================================================
############################
#### REQ. OBRIGATÓRIOS #####
############################

PONTUACAO_CARREIRA_LIMITE_TITULACOES = 144
PONTUACAO_CARREIRA_LIMITE_ASSUNCOES = 144

NIVEIS = {"A": 0, "B": 48, "C": 96,"D": 144, "E": 192, "F": 240, "G": 288, "H": 336, "I": 384, "J": 432, "K": 480, "L": 528, "M": 576, "N": 624, "O": 672, "P": 720, "Q": 768, "R": 816, "S": 864}

DT_ENQUADRAMENTO = "2024-01-01"

REQ_OBRIGATORIOS = {
    "pontos": {
        "regular": 48,
        "acumulo": 96
    },
    "intervalo": {
        # em meses
        "regular": 18,
        "aposentadoria_especial": 15,
        "acumulo": 12,
        "mes": 15 # Quantos dias mínimo deve ser considerado como um mês em efetivo exercício para o cálculo de pontuações mensais
    },
    "pontuacao": {
        "pontuacao_efetivo_exercicio_minima": 2.4,
        # ==============================================================
        # Por ciclo semestral
        "pontuacao_desempenho_atribuicoes_minima": 7,
        "pontuacao_desempenho_atribuicoes_maxima": 10.7,

        # ==============================================================
        "pontuacao_aperfeicoamentos_minima": 5.4,
        "pontuacao_aperfeicoamentos_maxima": 9
    },
    "aperfeicoamentos": {
        # Mínima de 60 horas por ciclo de evolução
        # Máxima de 100 horas por ciclo de evolução
        # CARGA HORÁRIA MÍNIMA DE 4 (QUATRO) HORAS POR APERFEIÇOAMENTO
        "ch_aperfeicoamentos_ciclo_minima": 60,
        "ch_aperfeicoamentos_ciclo_maxima": 100,
        "ch_aperfeicoamentos_unico_minima": 4
    }
}

# ========================================================================================

EFETIVO_EXERCICIO = {
    "diario": 0.0067,
    "mensal": 0.2
}

DESEMPENHO_ATRIBUICOES = {
    "ciclo": 9.0,
    "mensal": 1.5,
    "diaria": 0.05
}

APERFEICOAMENTOS = {
    # ========== Pontuação por hora: 0,09 ==========
    "pontos": 0.09
}

# ========================================================================================
############################
####### TITULAÇÕES #########
############################

TITULACOES = {
    "Graduação de nível superior": 6,
    "Pós-graduação lato sensu - Especialização": 8,
    "Pós-graduação stricto sensu - Mestrado": 24,
    "Pós-graduação stricto sensu - Doutorado": 48
}

# ========================================================================================
############################
######## ASSUNÇÕES #########
############################

############################
######### MENSAIS ##########
############################

# TABELA 1 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR EXERCÍCIO EM CARGOS EM COMISSÃO
CARGO_EM_COMISSAO = {
    # Os cargos em comissão em específico requer que quaisquer alterações também sejam feitas em "app/templates/sistema_de_progressao_promove/calcular_progressao_page/tooltips.py" para refletir na página de cálculo.
    # ========== Pontuação Mensal: 0,5 ==========
    "DAI-2": 0.5,
    "DAI-3": 0.5,
    "DAID-3": 0.5,
    "DAID-4": 0.5,
    "DAID-5": 0.5,
    "DAID-6": 0.5,
    "DAID-7": 0.5,
    "DAID-8": 0.5,
    "DAID-9": 0.5,
    "DAID-10": 0.5,
    "DAID-11": 0.5,
    "DAID-12": 0.5,
    "DAID-13": 0.5,
    "DAID-14": 0.5,

    # ========== Pontuação Mensal: 0,667 ==========
    "DAI-1": 0.667,
    "DAID-1": 0.667,
    "DAID-1B": 0.667,
    "DAID-2": 0.667,
    "AE-1": 0.667,
    "AE-2": 0.667,

    # ========== Pontuação Mensal: 0,8 ==========
    "DAS-5": 0.8,
    "DAS-6": 0.8,
    "DAS-7": 0.8,
    "DAID-1A": 0.8,
    "AEG": 0.8,

    # ========== Pontuação Mensal: 0,889 ==========
    "DAS-3": 0.889,
    "DAS-4": 0.889,

    # ========== Pontuação Mensal: 1 ==========
    "DAS-1": 1.0,
    "DAS-2": 1.0
}

# TABELA 2 + 3 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR EXERCÍCIO DE FUNÇÃO COMISSIONADA OU PONTUAÇÃO POR EXERCÍCIO DE FUNÇÃO GRATIFICADA
FCS_GRATS = {
    # ========== Pontuação Mensal: 0,333 ==========
    "até R$ 750,00": 0.333,

    # ========== Pontuação Mensal: 0,364 ==========
    "R$ 751,00 a R$ 1.200,00": 0.364,

    # ========== Pontuação Mensal: 0,4 ==========
    "R$ 1.201,00 a R$ 1.650,00": 0.4,

    # ========== Pontuação Mensal: 0,444 ==========
    "R$ 1.651,00 a R$ 2.250,00": 0.444,

    # ========== Pontuação Mensal: 0,5 ==========
    "acima de R$ 2.250,00": 0.5
}

# TABELA 4 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR EXERCÍCIO DE FUNÇÃO DESIGNADA
FUNCAO_DESIGNADA = {
    # ========== Pontuação Mensal: 0,333 ==========
    "Houve exercício": 0.333
}

# TABELA 5 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR ATUAÇÃO COMO AGENTE DE CONTRATAÇÃO, GESTOR OU FISCAL DE CONTRATOS OU CONVÊNIOS
FAIXAS = {1: "V",2: "IV",3: "IV",4: "III",5: "III",6: "III",7: "II",8: "II",9: "II"}
MAIOR_FAIXA = "10 ou mais" # Usado nas tooltips (representa o "V"); adicionar ao mapping acima quebra o cálculo

AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS = {
    # ========== Pontuação Mensal: 0,333 ==========
    "V": 0.333,
    # ========== Pontuação Mensal: 0,364 ==========
    "IV": 0.364,
    # ========== Pontuação Mensal: 0,4 ==========
    "III": 0.4,
    # ========== Pontuação Mensal: 0,444 ==========
    "II": 0.444,
    # ========== Pontuação Mensal: 0,5 ==========
    "I": 0.5
}

# TABELA 6 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR ATUAÇÃO EM CONSELHO, COMITÊ, CÂMARA TÉCNICA, COMISSÃO OU GRUPO DE TRABALHO
CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO = {
    # ========== Pontuação Mensal: 0,333 ==========
    "Houve exercício": 0.333
}

# TABELA 7 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR EXERCÍCIO EM ATUAÇÃO PRIORITÁRIA
PRIORITARIA = {
    # ========== Pontuação Mensal: 0,333 ==========
    "Houve exercício": 0.333
}

############################
##### PONTUAÇÃO ÚNICA ######
############################

# TABELA 8 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR PUBLICAÇÃO DE ARTIGOS OU PESQUISAS CIENTÍFICOS COM ISSN
ISSN = {
    # ========== Pontuação por publicação: 0,5 ==========
    "Artigo científico completo publicado em periódico com ISSN e não indexado em base de dados": 0.5,
    # ========== Pontuação por publicação: 3 ==========
    "Artigo científico completo publicado em periódicos indexados em base de dados reconhecidos nacional ou internacionalmente com ISSN": 3
}

# TABELA 9 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR PUBLICAÇÃO DE LIVROS COM CORPO EDITORIAL E ISBN
ISBN = {
    # ========== Pontuação por publicação: 1 ==========
    "Organizador de livro": 1,
    # ========== Pontuação por publicação: 3 ==========
    "Capítulo de livro": 3,
    # ========== Pontuação por publicação: 6 ==========
    "Livro completo": 6
}

# TABELA 10 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR ARTIGOS OU PESQUISAS CIENTÍFICAS APROVADOS EM EVENTOS CIENTÍFICOS
EVENTOS_CIENTIFICOS = {
    # ========== Pontuação por publicação: 1 ==========
    "Estadual": 1,
    # ========== Pontuação por publicação: 2 ==========
    "Regional": 2,
    # ========== Pontuação por publicação: 3 ==========
    "Nacional": 3,
    # ========== Pontuação por publicação: 4 ==========
    "Internacional": 4
}

# TABELA 11 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR REGISTRO DE PATENTE OU DE CULTIVAR
PATENTE_CULTIVAR = {
    # ========== Pontuação por publicação: 6 ==========
    "Registro de patente": 6,
    # ========== Pontuação por publicação: 6 ==========
    "Registro de cultivar": 6
}

# TABELA 12 - ASSUNÇÃO DE RESPONSABILIDADES - PONTUAÇÃO POR ESTÁGIO PÓS-DOUTORAL DESENVOLVIDO NO ÓRGÃO
POS_DOUTORAL_NO_ORGAO = {
    # ========== Pontuação ==========
    "Pós-doutorado — igual a 6 (seis) meses": 6,
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 6 (seis) meses e menor ou igual a 12 (doze) meses": 8,
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 12 (doze) meses e menor ou igual a 24 (vinte e quatro) meses": 12,
    # ========== Pontuação ==========
    "Pós-doutorado — maior que 24 (vinte e quatro) meses e menor que 48 (quarenta e oito meses)": 24,
    # ========== Pontuação ==========
    "Pós-doutorado — maior ou igual a 48 (quarenta e oito meses)": 48
}