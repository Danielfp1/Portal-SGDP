ICONE = "bi-person-up"

MENU_PAGINAS = [
    {
        "nome": "Simular Pontuação",
        "endpoint": "sistema_de_progressao_promove.calcular_progressao_page"
    },
    {
        "nome": "Progressões Solicitadas",
        "endpoint": "sistema_de_progressao_promove.controle_progressao_page"
    },
    {
        "nome": "Análise Comissão",
        "endpoint": "sistema_de_progressao_promove.analise_comissao_page"
    },
    {
        "nome": "Inserir Progressão",
        "endpoint": "sistema_de_progressao_promove.inserir_manual",
        "nivel_acesso": [4, 11]
    },
    {
        "nome": "Importar Progressão",
        "endpoint": "sistema_de_progressao_promove.importar_progressao",
        "nivel_acesso": [4, 11]
    },
    {
        "nome": "Controle de Portarias",
        "endpoint": "sistema_de_progressao_promove.controlar_portarias_page",
        "nivel_acesso": [4, 11]
    }
]
