# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Gratificação de Formação Avançada"

ICONE = "bi-mortarboard"

MENU_PAGINAS = [
    {
        "nome": "Consultar Processos",
        "endpoint": 'sistema_de_gratificacao_de_formacao_avancada.consultar_processos_page',
        "nivel_acesso": [5, 6, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Analisar Processos",
        "endpoint": 'sistema_de_gratificacao_de_formacao_avancada.analisar_processos_page',
        "nivel_acesso": [9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Gerar Despachos",
        "endpoint": 'sistema_de_gratificacao_de_formacao_avancada.automatizar_gevan_page',
        "nivel_acesso": [5, 10],
        "manter_query_args": True
    },
    {
        "nome": "Inserir RHNet/SEI",
        "endpoint": 'sistema_de_gratificacao_de_formacao_avancada.automatizar_sgdp_page',
        "nivel_acesso": [6, 9, 10],
        "manter_query_args": True
    }
]
