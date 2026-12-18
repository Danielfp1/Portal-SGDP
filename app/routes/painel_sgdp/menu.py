# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Painel SGDP"

ICONE = "bi-clipboard-data"

MENU_PAGINAS = [
    {
        "nome": "Painel Contratos",
        "endpoint": "painel_sgdp.painel_contratos",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Disciplina X Graduação",
        "endpoint": "painel_sgdp.disciplina_graduacao",
        "nivel_acesso": 1,
        "manter_query_args": True
    }
]
