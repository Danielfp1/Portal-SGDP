# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Aposentadoria"

ICONE = "bi-hourglass-split"

# Rota da API que devolve os cartões liberados para o usuário: cada página só aparece com o seu "cartao" liberado
ROTA_CARTOES = "/api/sistema_de_cadastro_de_processos/verificar_acesso_cartoes"

MENU_PAGINAS = [
    {
        "nome": "Processos SEI",
        "endpoint": "sistema_de_cadastro_de_processos.aposentadoria_page",
        "cartao": "aposentadoria",
    },
    {
        "nome": "GEFOP",
        "endpoint": "sistema_de_cadastro_de_processos.gefop_page",
        "cartao": "gefop",
    },
    {
        "nome": "GEMOS",
        "endpoint": "sistema_de_cadastro_de_processos.gemos_page",
        "cartao": "gemos",
    },
    {
        "nome": "SUSPE",
        "endpoint": "sistema_de_cadastro_de_processos.suspe_page",
        "cartao": "suspe",
    },
    {
        "nome": "SUAP",
        "endpoint": "sistema_de_cadastro_de_processos.suap_page",
        "cartao": "suap",
    }
]
