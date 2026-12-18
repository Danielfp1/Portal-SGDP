# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Buscar Modulações PGE"

ICONE = "bi-file-earmark-plus"

MENU_PAGINAS = [
    {
        "nome": "Buscar Modulações",
        "endpoint": "sistema_de_buscar_modulacoes_pge.buscar_modulacoes_pge",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Criar Declarações PGE",
        "endpoint": "sistema_de_buscar_modulacoes_pge.criar_declaracao",
        "nivel_acesso": 1,
        "manter_query_args": True
    }
]
