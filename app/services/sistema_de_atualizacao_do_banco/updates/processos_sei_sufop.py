# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime

# Imports de terceiros
import pandas as pd
import numpy as np

# Imports locais
from app.utils.sei_API_utils import requisicao_consultar_processo, requisicao_listar_processos_unidade
from app.utils.db_utils import set_ultima_atualizacao
from app.models.base.ProcessosSEI import ProcessosSEI
from app.config.db import db

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

# Unidade única que este script mantém atualizada. A gravação é a de `updates/processos_sei.py`, que percorre
# todas as unidades a partir de um Excel diário; aqui ela fica restrita a esta sigla, e a extração é pelo
# webservice do SEI.
UNIDADE_SUFOP = "SEDUC/SUFOP-06630"

# Código da SUFOP nas chamadas ao webservice do SEI. No IdUnidade que o SEI devolve, ele vem sem o 0 inicial.
ID_UNIDADE_SUFOP = "06630"

# Colunas que _atualizar_dados grava em SGDP_PROCESSOS_SEI. O webservice preenche o processo, a atribuição, o tipo,
# a especificação e os interessados; as demais só existiam na tela do SEI e ficam vazias. A página de Processos SEI
# usa só o processo e a atribuição.
COLUNAS = [
    "processo", "atribuicao", "anotacao", "tipo", "especificacao", "prioridade", "interessados", "observacao",
    "controle_de_prazo", "para_devolver", "aguardando_retorno", "ultima_movimentacao", "marcadores",
]

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def _listar_processos_sufop():
    """
    Números dos processos da SUFOP, pelo webservice do SEI (a listagem complementar de Goiás, a mesma do
    Cadastro de Processos), sem repetição.
    """

    resposta = requisicao_listar_processos_unidade(ID_UNIDADE_SUFOP)

    if resposta.get("status") != "success":
        logging.error(f"O SEI não listou os processos da SUFOP: {resposta.get('message')}\n{resposta.get('traceback') or ''}")
        raise RuntimeError(f"O SEI não listou os processos da SUFOP: {resposta.get('message') or 'sem resposta'}")

    return list(dict.fromkeys(str(numero).strip() for numero in resposta.get("data") or [] if str(numero or "").strip()))


def _dados_do_processo(numero):
    """
    Consulta o processo no webservice do SEI e devolve a linha da tabela: a atribuição na SUFOP, o tipo, a
    especificação e os interessados. Devolve None quando o processo não está aberto na SUFOP, porque a listagem
    do webservice traz também processos que só passaram por ela.
    """

    linha = dict.fromkeys(COLUNAS)
    linha["processo"] = numero

    try:
        resposta = requisicao_consultar_processo(
            ID_UNIDADE_SUFOP, numero, SinRetornarInteressados="S", SinRetornarUnidadesProcedimentoAberto="S"
        )
        corpo = resposta.json() if resposta.content else {}

        if corpo.get("status") != "success":
            raise RuntimeError(corpo.get("message") or f"erro {resposta.status_code}")

        dados = corpo.get("data") or {}

    except Exception as e:
        # Faltar processo na lista é pior do que mostrar um sem atribuição: ele entra mesmo assim.
        logging.warning(f"O processo {numero} da SUFOP não foi consultado no SEI e entra sem atribuição: {e}")
        return linha

    unidades = dados.get("UnidadesProcedimentoAberto") or []
    unidades = [unidades] if isinstance(unidades, dict) else unidades

    # O SEI devolve o IdUnidade como texto e sem o 0 inicial: a comparação é por número.
    sufop = next(
        (
            item for item in unidades
            if str(((item or {}).get("Unidade") or {}).get("IdUnidade") or "").strip().isdigit()
            and int(item["Unidade"]["IdUnidade"]) == int(ID_UNIDADE_SUFOP)
        ),
        None,
    )

    if sufop is None:
        return None

    nomes = [
        str(interessado["Nome"]).strip()
        for interessado in dados.get("Interessados") or []
        if isinstance(interessado, dict) and str(interessado.get("Nome") or "").strip()
    ]

    linha.update(
        # Processo ainda não atribuído vem sem UsuarioAtribuicao: a página o mostra como "Sem atribuição".
        atribuicao=(sufop.get("UsuarioAtribuicao") or {}).get("Sigla") or None,
        tipo=(dados.get("TipoProcedimento") or {}).get("Nome"),
        especificacao=dados.get("Especificacao"),
        interessados="\n".join(f"\t{nome}" for nome in nomes) or None,
    )

    return linha


def _extrair_processos_sufop():
    """
    Busca no SEI, pelo webservice, os processos abertos na unidade SEDUC/SUFOP-06630, com a atribuição de cada
    um. A listagem não traz a atribuição, então cada processo é consultado em seguida, um a um: o lote da SUFOP
    é de algumas dezenas de processos.
    """

    numeros = _listar_processos_sufop()
    logging.info(f"Unidade: {UNIDADE_SUFOP} - Processos listados pelo webservice: {len(numeros)}")

    linhas = [linha for linha in (_dados_do_processo(numero) for numero in numeros) if linha]
    logging.info(f"Unidade: {UNIDADE_SUFOP} - Processos abertos: {len(linhas)}")

    # Organiza os dados em um dataframe
    df_processos = pd.DataFrame(linhas, columns=COLUNAS)
    df_processos['unidade'] = UNIDADE_SUFOP

    return df_processos


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove caracteres indesejados
    df = df.replace(' ', None)
    df = df.replace(np.nan, None)

    # Retorna o DataFrame
    return df


def _ultima_movimentacao(valor):
    """Converte o campo de última movimentação para inteiro, tolerando valores vazios."""
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _atualizar_dados(df):
    """Atualiza os dados no banco de dados, restrito à unidade SEDUC/SUFOP-06630."""

    # Um horário só para o lote inteiro: a API mostra o lote pelo maior criado_em, e o datetime.now() que o model
    # usa por padrão daria um horário a cada linha, deixando parte dos processos de fora.
    agora = datetime.now()
    data = agora.date()

    # Remove os processos de hoje APENAS da unidade da SUFOP
    processos = ProcessosSEI.query.filter(
        ProcessosSEI.data == data,
        ProcessosSEI.unidade == UNIDADE_SUFOP,
    ).all()
    for processo in processos:
        db.session.delete(processo)

    # Percorre os dados e insere os processos da SUFOP
    for i in df.index:

        processo = ProcessosSEI(
            data=data,
            unidade=UNIDADE_SUFOP,
            processo=df.at[i, 'processo'],
            atribuicao=df.at[i, 'atribuicao'],
            anotacao=df.at[i, 'anotacao'],
            tipo=df.at[i, 'tipo'],
            especificacao=df.at[i, 'especificacao'],
            prioridade=df.at[i, 'prioridade'],
            interessados=df.at[i, 'interessados'],
            observacao=df.at[i, 'observacao'],
            controle_de_prazo=df.at[i, 'controle_de_prazo'],
            para_devolver=df.at[i, 'para_devolver'],
            aguardando_retorno=df.at[i, 'aguardando_retorno'],
            ultima_movimentacao=_ultima_movimentacao(df.at[i, 'ultima_movimentacao']),
            marcadores=df.at[i, 'marcadores'],
            criado_em=agora,
        )
        db.session.add(processo)

    # Confirma as alterações no banco de dados
    db.session.commit()

    return len(df.index)


def atualizar_processos_sei_sufop():
    """
    Atualiza no banco de dados os processos abertos do SEI da unidade
    SEDUC/SUFOP-06630, pelo webservice do SEI. Feito para ser acionado pelo
    botão "Atualizar" da página de Processos SEI do Sistema de Férias.

    Returns:
        dict: Mensagem de sucesso, quantidade de processos e horário da atualização.
    """

    logging.info(f"Buscando no webservice do SEI os processos abertos da unidade {UNIDADE_SUFOP}.")
    df = _extrair_processos_sufop()

    logging.info("Formatando os dados dos processos.")
    df = _formatar_dados(df)

    logging.info("Atualizando a tabela SGDP_PROCESSOS_SEI (somente SUFOP).")
    quantidade = _atualizar_dados(df)

    # Chave própria para não interferir com o marcador da atualização diária
    # completa (SGDP_PROCESSOS_SEI), que continua responsável por todas as unidades.
    set_ultima_atualizacao("SGDP_PROCESSOS_SEI_SUFOP")

    return {
        "message": "Processos da SUFOP atualizados com sucesso.",
        "quantidade": quantidade,
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S'),
    }
