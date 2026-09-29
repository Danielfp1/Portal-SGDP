ICONE = "bi-file-medical"

MENU_PAGINAS = [
    {
        "nome": "Minhas Solicitações de Atestado",
        "endpoint": "sistema_de_atestados.solicitacao_page",
        "nivel_acesso": [1, 2, 3, 4, 10],
    },
    {
        "nome": "Analisar Solicitações",
        "endpoint": "sistema_de_atestados.solicitacao_analise_page",
        "nivel_acesso": [3, 10],
    },
    {
        "nome": "Analisar Solicitações Folha",
        "endpoint": "sistema_de_atestados.solicitacao_analise_folha_page",
        "nivel_acesso": [4, 10],
    },
    {
        "nome": "Lançar Solicitações no RHNet",
        "endpoint": "sistema_de_atestados.aguardando_lancamento_folha_page",
        "nivel_acesso": [4, 10],
    },
    {
        "nome": "Encaminhamentos",
        "endpoint": "sistema_de_atestados.encaminhamento_page",
        "nivel_acesso": [10],
    },
    {
        "nome": "Encaminhamentos Especiais",
        "endpoint": "sistema_de_atestados.encaminhamento_excecao_page",
        "nivel_acesso": [10],
    }
]
