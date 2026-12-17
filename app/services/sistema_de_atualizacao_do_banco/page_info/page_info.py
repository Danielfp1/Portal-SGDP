# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) 
# Imports de terceiros

# Imports locais
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

RELATIVE_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Atualização do Banco\Arquivos de Atualização"
PATH_UNIDADES = rf"{RELATIVE_PATH}\rhnet_unidades.xlsx"
PATH_RUBRICAS = rf"{RELATIVE_PATH}\rhnet_rubricas.xlsx"
PATH_RUBRICAS_GRUPOS = rf"{RELATIVE_PATH}\rhnet_rubricas_grupos.xlsx"
PATH_CARGOS = rf"{RELATIVE_PATH}\rhnet_cargos.xlsx"
PATH_CARGOS_GRUPOS = rf"{RELATIVE_PATH}\rhnet_cargos_grupos.xlsx"
PATH_FUNCOES = rf"{RELATIVE_PATH}\mdl_funcoes.xlsx"
PATH_FUNCOES_HISTORICO = rf"{RELATIVE_PATH}\mdl_funcoes_historico.xlsx"
PATH_ESCOLA_ESTRUTURA = rf"{RELATIVE_PATH}\goias_360_escolas.xlsx"
PATH_REFERENCIAS = rf"{RELATIVE_PATH}\rhnet_referencias.xlsx"
PATH_REFERENCIAS_MODULACAO = rf"{RELATIVE_PATH}\mdl_referencias.xlsx"
PATH_ANALITICO = rf"{RELATIVE_PATH}\analitico.xlsx"
PATH_FOLHA = rf"{RELATIVE_PATH}\folha.txt"
PATH_FOLHA_SEM_VINCULOS = rf"{RELATIVE_PATH}\folha_sem_vinculo.txt"
PATH_SERVIDORES_FOLHA = rf"{RELATIVE_PATH}\folha_servidores.xlsx"
PATH_CONTRATOS_SEM_VINCULOS_FOLHA = rf"{RELATIVE_PATH}\folha_sem_vinculos.xlsx"
PATH_VINCULOS_FOLHA = rf"{RELATIVE_PATH}\folha_vinculos.xlsx"
PATH_CARGAS_HORARIAS_FOLHA = rf"{RELATIVE_PATH}\folha_cargas_horarias.xlsx"
PATH_RUBRICAS_SERVIDORES = rf"{RELATIVE_PATH}\folha_rubricas_servidores.xlsx"
PATH_RUBRICAS_SEM_VINCULOS = rf"{RELATIVE_PATH}\folha_rubricas_sem_vinculos.xlsx"
PATH_SERVIDORES_ANALITICO = rf"{RELATIVE_PATH}\analitico_servidores.xlsx"
PATH_VINCULOS_ANALITICO = rf"{RELATIVE_PATH}\analitico_vinculos.xlsx"
PATH_SEM_VINCULOS_ANALITICO = rf"{RELATIVE_PATH}\analitico_sem_vinculos.xlsx"
PATH_COORDENACOES_REGIONAIS_ANALITICO = rf"{RELATIVE_PATH}\analitico_coordenacoes.xlsx"
PATH_MUNICIPIOS_ANALITICO = rf"{RELATIVE_PATH}\analitico_municipios.xlsx"
PATH_UNIDADES_ANALITICO = rf"{RELATIVE_PATH}\analitico_unidades.xlsx"
PATH_MODULACOES_ANALITICO = rf"{RELATIVE_PATH}\analitico_modulacoes.xlsx"
PATH_MODULACOES_SEM_VINCULO_ANALITICO = rf"{RELATIVE_PATH}\analitico_modulacoes_sem_vinculo.xlsx"
PATH_AULAS_ANALITICO = rf"{RELATIVE_PATH}\analitico_aulas.xlsx"
PATH_INSTITUICOES_ENSINO = rf"{RELATIVE_PATH}\rhnet_instituicoes_ensino.xlsx"
PATH_CURSOS = rf"{RELATIVE_PATH}\rhnet_cursos.xlsx"
PATH_PROCESSOS_SEI = rf"{RELATIVE_PATH}\sei_processos_abertos.xlsx"
PATH_ESTRUTURAS_SALARIAIS = rf"{RELATIVE_PATH}\rhnet_estruturas_salariais.xlsx"
PATH_SALARIO_MINIMO = rf"{RELATIVE_PATH}\rhnet_salario_minimo.xlsx"
PATH_CARGOS_COMISSAO = rf"{RELATIVE_PATH}\rhnet_cargos_comissao.xlsx"
PATH_TURMA = rf"{RELATIVE_PATH}\turma.xlsx"
PATH_ESCOLA_QUANTITATIVO = rf"{RELATIVE_PATH}\escola_quantitativo.xlsx"
PATH_FALTAS_ATRASOS = rf"{RELATIVE_PATH}\sfr_faltas_e_atrasos_consolidados.xls"

WEBSCRAPING_INFO = [
    {"nome": "Referências", "descricao": "Busca as referências de fechamento da folha de pagamento do RHNet.", "id": "buscar_referencias", "action": "buscar_referencias", "path": PATH_REFERENCIAS, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Escola estrutura", "descricao": "Baixa Escola Estrutura.xlsx no Goiás 360.", "id": "buscar_escola_estrutura", "action": "buscar_escola_estrutura", "path": PATH_ESCOLA_ESTRUTURA, "sistema": "Goias360", "atualizacao_automatica": True },
    {"nome": "Arquivo completo", "descricao": "Baixa o arquivo completo do mês atual no RHNet.", "id": "buscar_folha", "action": "buscar_folha", "path": PATH_FOLHA, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Salário mínimo", "descricao": "Extrai o salário mínimo vigente.", "id": "buscar_salario_minimo", "action": "buscar_salario_minimo", "path": PATH_SALARIO_MINIMO, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Analítico", "descricao": "Baixa analítico de modulação no Goiás 360.", "id": "buscar_analitico", "action": "buscar_analitico", "path": PATH_ANALITICO, "sistema": "Goias360", "atualizacao_automatica": True },
    {"nome": "Funções", "descricao": "Extrai as funções registradas na modulação.", "id": "buscar_funcoes", "action": "buscar_funcoes", "path": PATH_FUNCOES, "sistema": "Modulacao", "atualizacao_automatica": True },
    {"nome": "Cargos", "descricao": "Extrai os cargos visíveis no RHNet.", "id": "buscar_cargos", "action": "buscar_cargos", "path": PATH_CARGOS, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Estruturas Salariais", "descricao": "Extrai as estruturas salariais dos cargos efetivos (SEDUC) presentes no RHNet.", "id": "buscar_estruturas_salariais", "action": "buscar_estruturas_salariais", "path": PATH_ESTRUTURAS_SALARIAIS, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Rubricas", "descricao": "Extrai as rubricas visíveis no RHNet.", "id": "buscar_rubricas", "action": "buscar_rubricas", "path": PATH_RUBRICAS, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Unidades", "descricao": "Extrai as unidades visíveis no RHNet.", "id": "buscar_unidades", "action": "buscar_unidades", "path": PATH_UNIDADES, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Processos SEI", "descricao": "Busca os processos abertos no SEI.", "id": "buscar_processos_sei", "action": "buscar_processos_sei", "path": PATH_PROCESSOS_SEI, "sistema": "SEI", "atualizacao_automatica": True },
    {"nome": "Ocorrências - Faltas", "descricao": "Busca os detalhes das ocorrências de faltas.", "id": "buscar_ocorrencias_faltas", "action": "atualizar_detalhes_faltas", "path": "", "sistema": "Expresso", "atualizacao_automatica": False},
    {"nome": "Cargos Comissionados", "descricao": "Busca as ocorrências de cargos comissionados no RH Net", "id": "buscar_cargos_comissionados", "action": "buscar_cargos_comissionados", "path": PATH_CARGOS_COMISSAO, "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Turma", "descricao": "Baixa Turma.xlsx no Goiás 360.", "id": "buscar_turma", "action": "buscar_turma", "path": PATH_TURMA, "sistema": "Goias360", "atualizacao_automatica": True },
    {"nome": "Escola Quantitativo", "descricao": "Baixa Escola Quantitativo.xlsx no Goiás 360.", "id": "buscar_escola_quantitativo", "action": "buscar_escola_quantitativo", "path": PATH_ESCOLA_QUANTITATIVO, "sistema": "Goias360", "atualizacao_automatica": True },
    {"nome": "Faltas e Atrasos Consolidados", "descricao": "Baixa o relatório consolidado de faltas e atrasos do mês atual no SFR.", "id": "buscar_faltas_e_atrasos", "action": "buscar_faltas_e_atrasos", "path": PATH_FALTAS_ATRASOS, "sistema": "Expresso", "atualizacao_automatica": True }
]


PREPROCESSING_INFO = [
    {"nome": "Analítico", "descricao": "Extrai sub-relatórios do analítico.", "id": "preprocessar_analitico", "action": "preprocessar_analitico", "path": PATH_SERVIDORES_ANALITICO, "atualizacao_automatica": True },
    {"nome": "Arquivo completo", "descricao": "Extrai sub-relatórios do arquivo completo.", "id": "preprocessar_folha", "action": "preprocessar_folha", "path": PATH_SERVIDORES_FOLHA, "atualizacao_automatica": True },
]


ATUALIZACOES_DIARIAS = [
    {"nome": "Funções", "descricao": "Atualiza a tabela SGDP_FUNCOES.", "tabela": "SGDP_FUNCOES", "id": "atualizar_funcoes", "action": "atualizar_funcoes", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Grupos de cargos", "descricao": "Atualiza a tabela SGDP_CARGOS_GRUPOS.", "tabela": "SGDP_CARGOS_GRUPOS", "id": "atualizar_cargos_grupos", "action": "atualizar_cargos_grupos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Cargos", "descricao": "Atualiza a tabela SGDP_CARGOS.", "tabela": "SGDP_CARGOS", "id": "atualizar_cargos", "action": "atualizar_cargos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Estruturas Salariais", "descricao": "Atualiza a tabela SGDP_SISTEMA_APOSENTADORIA_ESTRUTURAS_SALARIAIS.", "tabela": "SGDP_SISTEMA_APOSENTADORIA_ESTRUTURAS_SALARIAIS", "id": "atualizar_estruturas_salariais", "action": "atualizar_estruturas_salariais", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Coordenações regionais", "descricao": "Atualiza a tabela SGDP_COORDENACOES_REGIONAIS.", "tabela": "SGDP_COORDENACOES_REGIONAIS", "id": "atualizar_coordenacoes_regionais", "action": "atualizar_coordenacoes_regionais", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Municípios", "descricao": "Atualiza a tabela SGDP_MUNICIPIOS.", "tabela": "SGDP_MUNICIPIOS", "id": "atualizar_municipios", "action": "atualizar_municipios", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Unidades", "descricao": "Atualiza a tabela SGDP_UNIDADES e SGDP_UNIDADES_HISTORICO.", "tabela": "SGDP_UNIDADES", "id": "atualizar_unidades", "action": "atualizar_unidades", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Servidores", "descricao": "Atualiza as tabelas SGDP_SERVIDORES, SGDP_CONTATOS e SGDP_ENDERECOS.", "tabela": "SGDP_SERVIDORES", "id": "atualizar_servidores", "action": "atualizar_servidores", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Vínculos (servidores)", "descricao": "Atualiza a tabela SGDP_VINCULOS.", "tabela": "SGDP_VINCULOS", "id": "atualizar_vinculos", "action": "atualizar_vinculos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Vínculos (sem vínculos)", "descricao": "Atualiza a tabela SGDP_VINCULOS com os dados dos estagiários e comandantes de CPMG.", "tabela": "SGDP_VINCULOS (sem vínculos)", "id": "atualizar_sem_vinculos", "action": "atualizar_sem_vinculos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Cargas Horárias", "descricao": "Atualiza a tabela SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS para os professores efetivos.", "tabela": "SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS", "id": "atualizar_cargas_horarias", "action": "atualizar_cargas_horarias", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Salário Mínimo", "descricao": "Atualiza a tabela SGDP_SISTEMA_APOSENTADORIA_SALARIOS_MINIMOS.", "tabela": "SGDP_SISTEMA_APOSENTADORIA_SALARIOS_MINIMOS", "id": "atualizar_salario_minimo", "action": "atualizar_salario_minimo", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Modulações (servidores)", "descricao": "Atualiza a tabela SGDP_MODULACOES.", "tabela": "SGDP_MODULACOES", "id": "atualizar_modulacoes", "action": "atualizar_modulacoes", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Modulações (sem vínculos)", "descricao": "Atualiza a tabela SGDP_MODULACOES com os dados dos servidores sem vínculo com a SEDUC (comandantes, etc).", "tabela": "SGDP_MODULACOES (sem vínculos)", "id": "atualizar_modulacoes_sem_vinculo", "action": "atualizar_modulacoes_sem_vinculo", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Referências", "descricao": "Atualiza a tabela SGDP_REFERENCIAS.", "tabela": "SGDP_REFERENCIAS", "id": "atualizar_referencias", "action": "atualizar_referencias", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Grupos de rubricas", "descricao": "Atualiza a tabela SGDP_RUBRICAS_GRUPOS.", "tabela": "SGDP_RUBRICAS_GRUPOS", "id": "atualizar_rubricas_grupos", "action": "atualizar_rubricas_grupos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Rubricas", "descricao": "Atualiza a tabela SGDP_RUBRICAS.", "tabela": "SGDP_RUBRICAS", "id": "atualizar_rubricas", "action": "atualizar_rubricas", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Rubricas (servidores)", "descricao": "Atualiza a tabela SGDP_RUBRICAS_VINCULOS.", "tabela": "SGDP_RUBRICAS_VINCULOS", "id": "atualizar_rubricas_vinculos", "action": "atualizar_rubricas_vinculos", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Rubricas (sem vínculos)", "descricao": "Atualiza a tabela SGDP_RUBRICAS_VINCULOS com as rubricas dos estagiários.", "tabela": "SGDP_RUBRICAS_VINCULOS (sem vínculos)", "id": "atualizar_rubricas_sem_vinculo", "action": "atualizar_rubricas_sem_vinculo", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Processos SEI", "descricao": "Atualiza a tabela SGDP_PROCESSOS_SEI com os processos abertos do SEI.", "tabela": "SGDP_PROCESSOS_SEI", "id": "atualizar_processos_sei", "action": "atualizar_processos_sei", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Escola Estrutura", "descricao": "Atualiza a tabela SGDP_ESCOLAS_ESTRUTURA", "tabela": "SGDP_ESCOLAS_ESTRUTURA", "id": "atualizar_escola_estrutura", "action": "atualizar_escola_estrutura", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Turma", "descricao": "Atualiza a tabela SGDP_TURMAS.", "tabela": "SGDP_TURMAS", "id": "atualizar_turma", "action": "atualizar_turma", "sistema": "Banco", "atualizacao_automatica": True },
    {"nome": "Escola Quantitativo", "descricao": "Atualiza a tabela SGDP_ESCOLAS_QUANTITATIVOS.", "tabela": "SGDP_ESCOLAS_QUANTITATIVOS", "id": "atualizar_escola_quantitativo", "action": "atualizar_escola_quantitativo", "sistema": "Banco", "atualizacao_automatica": True }
]


ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS = [
    {"nome": "Processo Seletivo", "descricao": "Verifica pela inclusão de um vínculo relacionado a uma convocação do processo seletivo.", "id": "verificar_processo_seletivo", "action": "verificar_processo_seletivo", "tabela": "SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES", "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Declarações", "descricao": "Verifica se as declarações de tempo de serviço foram assinadas pela Tânia.", "id": "verificar_declaracoes", "action": "verificar_declaracoes", "tabela": "SGDP_SISTEMA_DECLARACOES_SUPONTO_DECLARACOES", "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Sistema de Frequência", "descricao": "Verifica as alterações diárias na modulação para refletir no ponto eletrônico.", "id": "verificar_modulacoes_sfr", "action": "verificar_modulacoes_sfr", "tabela": "SGDP_SISTEMA_FREQUENCIA_PENDENCIAS_SFR", "sistema": "Modulacao", "atualizacao_automatica": True },
]


WEBSCRAPING_DEMORADO = [
    {"nome": "Ocorrências", "descricao": "Busca as ocorrências dos servidores ativos no RHNet.", "id": "buscar_ocorrencias", "action": "buscar_ocorrencias", "tabela": "SGDP_OCORRENCIAS", "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Dados SFR", "descricao": "Busca os dados dos servidores ativos no SFR.", "id": "buscar_dados_sfr", "action": "buscar_dados_sfr", "tabela": "SGDP_SISTEMA_FREQUENCIA_DADOS_SERVIDOR", "sistema": "Expresso", "atualizacao_automatica": True },
    {"nome": "Códigos de Ocorrências", "descricao": "Busca o código e a vigência dos tipos de ocorrência de cada grupo no RHNet.", "id": "buscar_codigos_ocorrencias", "action": "buscar_codigos_ocorrencias", "tabela": "SGDP_CODIGOS_OCORRENCIAS", "sistema": "Expresso", "atualizacao_automatica": True },
    # Buscar Férias está fora da página porque derrubou o banco do RHNet em 14/10/2026. O bot continua em webscraping_demorado/buscar_ferias.py: para voltar, descomente a linha. (EXTREMAMENTE MORTÍFERO)
    # {"nome": "Buscar Férias", "descricao": "Busca as férias e periodos aquisitivos dos servidores ativos no RHNet.", "id": "buscar_ferias", "action": "buscar_ferias", "tabela": "SGDP_FERIAS", "sistema": "Expresso", "atualizacao_automatica": True }
]


# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def buscar_datas_ultima_atualizacao():
    """Busca as datas da última atualização dos arquivos e tabelas."""
    
    # Procura a data da última modificação do arquivo em WEBSCRAPING_INFO e PREPROCESSING_INFO
    for info in WEBSCRAPING_INFO + PREPROCESSING_INFO:
        if os.path.exists(info["path"]):
            info["ultima_atualizacao"] = datetime.fromtimestamp(os.path.getmtime(info["path"])).strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

    # Procura a data da última atualização de cada tabela
    for info in ATUALIZACOES_DIARIAS + ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS + WEBSCRAPING_DEMORADO:
        atualizacao = Atualizacao.query.filter(Atualizacao.tabela == info["tabela"]).first()
        if atualizacao:
            info["ultima_atualizacao"] = atualizacao.atualizado_em.strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."
            
    return WEBSCRAPING_INFO, PREPROCESSING_INFO, ATUALIZACOES_DIARIAS, ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS, WEBSCRAPING_DEMORADO