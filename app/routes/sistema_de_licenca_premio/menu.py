ICONE = "bi-gift"

# Os cards da home deste sistema usam o id do nível de acesso e seguem as funções acesso_* de
# app/services/sistema_de_licenca_premio/utils.py: 2 = Analista SUPLIC, 3 = Atribuidor SUPLIC, 5 = CORSET,
# 6 = GEVAN, 7 = GEFOP, 8 = GEMOS, 9 = Analista Final, 10 = SGDP e 11 = Desenvolvedor
MENU_PAGINAS = [
    {
        "nome": "Atribuir Processo",
        "endpoint": "sistema_de_licenca_premio.atribuir_processo",
        "nivel_acesso_id": [3, 11],
    },
    {
        "nome": "Consulta de Processo",
        "endpoint": "sistema_de_licenca_premio.consulta_processo",
        "nivel_acesso_id": [2, 3, 5, 6, 8, 9, 10, 11],
    },
    {
        "nome": "Ficha de análise",
        "endpoint": "sistema_de_licenca_premio.ficha_de_analise_page",
        "nivel_acesso_id": [2, 3, 11],
    },
    {
        "nome": "Modulação GEMOS",
        "endpoint": "sistema_de_licenca_premio.modulacao_gemos_page",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Processos Atribuídos a Mim",
        "endpoint": "sistema_de_licenca_premio.processos_atribuidos_a_mim",
        "nivel_acesso_id": [2, 3, 6, 8, 11],
    },
    {
        "nome": "Cálculo",
        "endpoint": "sistema_de_licenca_premio.calculo",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Análise Final",
        "endpoint": "sistema_de_licenca_premio.analise_final",
        "nivel_acesso_id": [9, 10, 11],
    },
    {
        "nome": "Despachos Concessórios",
        "endpoint": "sistema_de_licenca_premio.despachos_concessorios",
        "nivel_acesso_id": [9, 11],
    },
    {
        "nome": "Cadastrar Ocorrência GEVAN",
        "endpoint": "sistema_de_licenca_premio.cadastrar_ocorrencia_gevan",
        "nivel_acesso_id": [2, 3, 5, 6, 8, 9, 10, 11],
    },
    {
        "nome": "Cadastrar Ocorrência GEFOP",
        "endpoint": "sistema_de_licenca_premio.cadastrar_ocorrencia_gefop",
        "nivel_acesso_id": [7, 11],
    },
    {
        "nome": "Lançar e Comunicar",
        "endpoint": "sistema_de_licenca_premio.automacoes_page",
        "nivel_acesso_id": [7, 10, 11],
    },
    {
        "nome": "Análise SGDP",
        "endpoint": "sistema_de_licenca_premio.analise_sgdp_page",
        "nivel_acesso_id": [9, 10, 11],
    }
]
