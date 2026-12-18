# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema do Processo Seletivo Simplificado"

ICONE = "bi-people"

# As páginas do processo só aparecem depois que um processo é selecionado (processo_id na URL)
MENU_PAGINAS = [
    {
        "nome": "Selecionar processo",
        "endpoint": "sistema_do_processo_seletivo_simplificado.selecionar_processo_page",
    },
    {
        "nome": "Consultar inscrições",
        "endpoint": "sistema_do_processo_seletivo_simplificado.consultar_inscricoes_page",
        "nivel_acesso": [1, 5, 6, 9, 10],
        "argumentos": ["processo_id"],
    },
    {
        "nome": "Criar solicitações",
        "endpoint": "sistema_do_processo_seletivo_simplificado.criar_solicitacoes_page",
        "nivel_acesso": [1, 9, 10],
        "argumentos": ["processo_id"],
    },
    {
        "nome": "Analisar solicitações",
        "endpoint": "sistema_do_processo_seletivo_simplificado.analisar_solicitacoes_page",
        "nivel_acesso": [5, 9, 10],
        "argumentos": ["processo_id"],
    },
    {
        "nome": "Entrevistar convocados",
        "endpoint": "sistema_do_processo_seletivo_simplificado.entrevistar_convocados_page",
        "nivel_acesso": [5, 9, 10],
        "argumentos": ["processo_id"],
    },
    {
        "nome": "Lançar convocações",
        "endpoint": "sistema_do_processo_seletivo_simplificado.lancar_convocacoes_page",
        "nivel_acesso": [6, 9, 10],
        "argumentos": ["processo_id"],
    },
    {
        "nome": "Retificar inscrição",
        "endpoint": "sistema_do_processo_seletivo_simplificado.retificar_inscricao_page",
        "nivel_acesso": 9,
        "argumentos": ["processo_id"],
    }
]
