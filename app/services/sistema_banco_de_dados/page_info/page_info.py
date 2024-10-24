PATH_UNIDADES = r"tmp\unidades.xlsx"
PATH_RUBRICAS = r"tmp\rubricas.xlsx"
PATH_RUBRICAS_GRUPOS = r"tmp\rubricas_grupos.xlsx"
PATH_CARGOS = r"tmp\cargos.xlsx"
PATH_CARGOS_GRUPOS = r"tmp\cargos_grupos.xlsx"
PATH_FUNCOES = r"tmp\funcoes.xlsx"
PATH_ESCOLA_ESTRUTURA = r"tmp\escolas.xlsx"
PATH_COORDENACOES_REGIONAIS = r"tmp\coordenacoes_regionais.xlsx"
PATH_MUNICIPIOS = r"tmp\municipios.xlsx"
PATH_ANALITICO = r"tmp\analitico.xlsx"
PATH_FOLHA = r"tmp\folha.xlsx"
PATH_ESTAGIARIOS_FOLHA = r"tmp\sem_vinculo.xlsx"
PATH_SERVIDORES_ANALITICO = r"tmp\servidores_analitico.xlsx"
PATH_SERVIDORES_FOLHA = r"tmp\servidores_folha.xlsx"
PATH_CONTRATOS_ESTAGIARIOS = r"tmp\contrato_estagiarios.xlsx"
PATH_VINCULOS_ANALITICO = r"tmp\vinculos_analitico.xlsx"
PATH_VINCULOS_FOLHA = r"tmp\vinculos_folha.xlsx"
PATH_MODULACOES = r"tmp\modulacoes_analitico.xlsx"


WEBSCRAPING_INFO = [
    {"nome": "Unidades", "descricao": "Extrai as unidades visíveis no RHNet.", "id": "buscar_unidades", "action": "buscar_unidades()", "path": PATH_UNIDADES},
    {"nome": "Analítico", "descricao": "Baixa analítico de modulação no Goiás 360.", "id": "buscar_analitico", "action": "buscar_analitico()", "path": PATH_ANALITICO},
    {"nome": "Rubricas", "descricao": "Extrai as rubricas visíveis no RHNet.", "id": "buscar_rubricas", "action": "buscar_rubricas()", "path": PATH_RUBRICAS},
    {"nome": "Cargos", "descricao": "Extrai os cargos visíveis no RHNet.", "id": "buscar_cargos", "action": "buscar_cargos()", "path": PATH_CARGOS},
    {"nome": "Funções", "descricao": "Extrai as funções registradas na modulação.", "id": "buscar_funcoes", "action": "buscar_funcoes()", "path": PATH_FUNCOES},
    {"nome": "Arquivo geral", "descricao": "Baixa o arquivo completo do mês atual no RHNet.", "id": "buscar_folha", "action": "buscar_folha()", "path": PATH_FOLHA},
    {"nome": "Escola estrutura", "descricao": "Baixa Escola Estrutura.xlsx no Goiás 360.", "id": "buscar_escola_estrutura", "action": "buscar_escola_estrutura()", "path": PATH_ESCOLA_ESTRUTURA},
]

PREPROCESSING_INFO = [
    {"nome": "Analítico", "descricao": "Extrai sub-relatórios do analítico.", "id": "preprocessar_analitico", "action": "preprocessar_analitico()", "path": PATH_SERVIDORES_ANALITICO},
    {"nome": "Arquivo completo", "descricao": "Extrai sub-relatórios do arquivo completo.", "id": "preprocessar_folha", "action": "preprocessar_folha()", "path": PATH_SERVIDORES_FOLHA},
]

ATUALIZACOES_DIARIAS = [
    {"nome": "Funções", "descricao": "Atualiza a tabela SGDP_FUNCOES.", "tabela": "SGDP_FUNCOES", "id": "atualizar_funcoes", "action": "atualizar_funcoes()"},
    {"nome": "Grupos de cargos", "descricao": "Atualiza a tabela SGDP_CARGOS_GRUPOS.", "tabela": "SGDP_CARGOS_GRUPOS", "id": "atualizar_cargos_grupos", "action": "atualizar_cargos_grupos()"},
    {"nome": "Cargos", "descricao": "Atualiza a tabela SGDP_CARGOS.", "tabela": "SGDP_CARGOS", "id": "atualizar_cargos", "action": "atualizar_cargos()"},
    {"nome": "Grupos de rubricas", "descricao": "Atualiza a tabela SGDP_RUBRICAS_GRUPOS.", "tabela": "SGDP_RUBRICAS_GRUPOS", "id": "atualizar_rubricas_grupos", "action": "atualizar_rubricas_grupos()"},
    {"nome": "Rubricas", "descricao": "Atualiza a tabela SGDP_RUBRICAS.", "tabela": "SGDP_RUBRICAS", "id": "atualizar_rubricas", "action": "atualizar_rubricas()"},
    {"nome": "Coordenações regionais", "descricao": "Atualiza a tabela SGDP_COORDENACOES_REGIONAIS.", "tabela": "SGDP_COORDENACOES_REGIONAIS", "id": "atualizar_coordenacoes_regionais", "action": "atualizar_coordenacoes_regionais()"},
    {"nome": "Municípios", "descricao": "Atualiza a tabela SGDP_MUNICIPIOS.", "tabela": "SGDP_MUNICIPIOS", "id": "atualizar_municipios", "action": "atualizar_municipios()"},
    {"nome": "Unidades", "descricao": "Atualiza a tabela SGDP_UNIDADES e SGDP_UNIDADES_HISTORICO.", "tabela": "SGDP_UNIDADES", "id": "atualizar_unidades", "action": "atualizar_unidades()"},
    {"nome": "Servidores", "descricao": "Atualiza as tabelas SGDP_SERVIDORES, SGDP_CONTATOS e SGDP_ENDERECOS.", "tabela": "SGDP_SERVIDORES", "id": "atualizar_servidores", "action": "atualizar_servidores()"},
    {"nome": "Vínculos", "descricao": "Atualiza a tabela SGDP_VINCULOS.", "tabela": "SGDP_VINCULOS", "id": "atualizar_vinculos", "action": "atualizar_vinculos()"},
    {"nome": "Modulações", "descricao": "Atualiza a tabela SGDP_MODULACOES.", "tabela": "SGDP_MODULACOES", "id": "atualizar_modulacoes", "action": "atualizar_modulacoes()"},
]

ATUALIZACOES_FECHAMENTO = [
    {"nome": "Modulações Fechamento", "descricao": "Atualiza a tabela SGDP_MODULACOES_FECHAMENTO.", "tabela": "SGDP_MODULACOES_FECHAMENTO", "id": "atualizar_modulacoes_fechamento", "action": "atualizar_modulacoes_fechamento()"},
    {"nome": "Rubricas Fechamento", "descricao": "Atualiza a tabela SGDP_RUBRICAS_VINCULOS_FECHAMENTO.", "tabela": "SGDP_RUBRICAS_VINCULOS_FECHAMENTO", "id": "atualizar_rubricas_fechamento", "action": "atualizar_rubricas_fechamento()"},
]
