# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""
Script para migrar dados do MS Access para o SQL Server, usando arquivos .xlsx
exportados do Access como etapa intermediária.

Como usar:
    1. Ajuste a conexão em "CONEXÃO COM O BANCO" (ou defina DATABASE_URI no .env).
    2. Para cada tabela que você quer migrar, crie um `TabelaConfig` na lista
       CONFIGURACOES_TABELAS, seguindo os exemplos já prontos.
    3. Se a tabela precisar resolver um ID a partir de outro valor (ex.: achar o
       `servidor_id` a partir do `cpf`), adicione um `BuscaRelacionamento` na
       lista `buscas_relacionamento` do TabelaConfig (ver EXEMPLO 1 abaixo).
    4. Rode primeiro com SIMULACAO = True para conferir o que seria inserido,
       sem gravar nada no banco.
    5. Quando estiver tudo certo, mude SIMULACAO = False e rode de novo.

Dependências (instalar com pip):
    pip install pandas sqlalchemy pyodbc openpyxl python-dotenv

Também é necessário ter instalado no Windows o "ODBC Driver 17 (ou 18) for
SQL Server" da Microsoft — é o driver usado pelo pyodbc para conversar com o
SQL Server.
"""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Union

# Imports de terceiros
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.engine import Engine

# =================================================================================================================================================================
# Logging
# =================================================================================================================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("migracao")


# ===================================================================================================================================================================================================
#
#   1) CONFIGURAÇÃO  ->  é essa seção que você edita ao trocar/adicionar uma tabela.
#      A execução (mais abaixo) não precisa ser tocada.
#
# ===================================================================================================================================================================================================

# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.1) Controle geral
# -------------------------------------------------------------------------------------------------------------------------------------------------------------

# Se True, o script faz todo o processamento (lê, limpa, converte, busca IDs) mas
# NÃO grava nada no SQL Server — só mostra quantas linhas seriam inseridas.
# Ótimo para conferir antes de rodar de verdade.
SIMULACAO = False

# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.2) Conexão com o banco
# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# Por padrão o script tenta reaproveitar a mesma variável de ambiente DATABASE_URI
# usada pela aplicação Flask (ver app/config/config.py). Se ela não existir, ele
# monta a string de conexão a partir das variáveis abaixo (defina-as no .env).
#
#   DB_SERVER=meuservidor\INSTANCIA   (ou apenas "meuservidor")
#   DB_NAME=NomeDoBanco
#   DB_DRIVER=ODBC Driver 17 for SQL Server
#   DB_USER=usuario         (deixe em branco para usar autenticação do Windows)
#   DB_PASSWORD=senha

# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.3) Estrutura de configuração de uma BUSCA DE RELACIONAMENTO (lookup)
# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# Usado quando uma coluna do destino não vem pronta do Excel, e sim precisa ser
# "descoberta" consultando outra tabela do banco — o caso do enunciado: o Excel
# traz o CPF do servidor, e o script precisa achar o `id` correspondente na
# tabela de servidores para gravar como `servidor_id`.
#
# Importante: a busca NÃO é feita linha a linha (isso seria lento). O script pega
# todos os valores únicos da coluna de origem (ex.: todos os CPFs da planilha) e
# faz UMA única consulta ao banco trazendo o mapeamento completo de uma vez.

@dataclass
class BuscaRelacionamento:
    """Descreve uma busca no banco para resolver um ID a partir de outro valor
    que veio no Excel (ex.: cpf -> servidor_id)."""

    # Nome da coluna no DataFrame (já renomeada pelo `mapeamento_colunas`) que
    # contém o valor usado para buscar (ex.: "cpf").
    coluna_origem: str

    # Nome da coluna de destino que vai receber o resultado da busca
    # (ex.: "servidor_id"). Se ainda não existir no DataFrame, é criada.
    coluna_destino: str

    # Tabela do SQL Server onde a busca será feita (ex.: "SGDP_SERVIDORES").
    tabela_busca: str

    # Coluna dessa tabela usada como CHAVE de busca (ex.: "cpf").
    coluna_chave_busca: str

    # Coluna dessa tabela cujo valor será devolvido (ex.: "id"). Default: "id".
    coluna_valor_busca: str = "id"

    # Função opcional para normalizar o valor ANTES de comparar — aplicada tanto
    # no valor vindo do Excel quanto no valor vindo do banco. Muito útil para CPF,
    # que costuma vir com ou sem pontuação dependendo da origem:
    #   normalizador=lambda v: re.sub(r"\D", "", str(v)) if pd.notna(v) else v
    normalizador: Optional[Callable[[Any], Any]] = None

    # Se True (padrão), remove a coluna_origem do DataFrame depois da busca —
    # geralmente ela é só um "meio de campo" para achar o ID (o CPF em si não é
    # uma coluna da tabela de destino). Coloque False se quiser manter a coluna.
    remover_coluna_origem: bool = True

    # Se True (padrão), descarta linhas cujo valor não foi encontrado no banco
    # (ex.: CPF que não existe em SGDP_SERVIDORES) — e reporta no resumo final.
    # Se False, deixa a coluna_destino nula (None) nessas linhas e segue.
    obrigatorio: bool = True


# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.4) Estrutura de configuração de cada tabela
# -------------------------------------------------------------------------------------------------------------------------------------------------------------

@dataclass
class TabelaConfig:
    """Tudo que descreve a migração de UMA tabela: de qual Excel, para qual tabela,
    quais colunas entram, como se chamam no destino, que tipo cada uma tem e quais
    IDs precisam ser buscados por relacionamento."""

    # Nome da tabela de destino no SQL Server
    nome_tabela: str

    # Caminho do arquivo .xlsx exportado do Access
    arquivo_excel: str

    # Nome (str) ou índice (int, 0 = primeira) da aba a ler. Default: primeira aba.
    aba: Union[str, int] = 0

    # Quantas linhas pular no topo do Excel antes do cabeçalho (raramente necessário)
    linhas_pular: int = 0

    # (1) QUAIS COLUNAS IMPORTAR + RENOMEAR
    # chave = nome da coluna no Excel  |  valor = nome da coluna no SQL Server.
    # Qualquer coluna do Excel que NÃO aparecer aqui é automaticamente ignorada/dropada.
    # Dica: inclua aqui também colunas que servem só de "apoio" para uma busca de
    # relacionamento (ex.: "CPF": "cpf") — elas podem ser removidas depois
    # automaticamente (ver BuscaRelacionamento.remover_coluna_origem).
    mapeamento_colunas: Dict[str, str] = field(default_factory=dict)

    # (2) TIPOS DE DADOS
    # chave = nome da coluna já renomeada (destino) | valor = uma das chaves de CONVERSORES_TIPO
    tipos_colunas: Dict[str, str] = field(default_factory=dict)

    # (3) COLUNAS COM VALOR FIXO/CALCULADO, que não existem no Excel
    # (ex.: data de importação, origem do dado). Aceita valor literal ou uma função sem argumentos.
    valores_fixos: Dict[str, Any] = field(default_factory=dict)

    # (4) BUSCAS DE RELACIONAMENTO (lookups) — ver seção 1.3 acima.
    # Ex.: resolver "servidor_id" a partir do "cpf" consultando SGDP_SERVIDORES.
    buscas_relacionamento: List[BuscaRelacionamento] = field(default_factory=list)

    # Colunas de destino que não podem ficar vazias. Linha com nulo nelas é descartada
    # (e reportada no resumo final), em vez de gerar erro no banco.
    colunas_obrigatorias: List[str] = field(default_factory=list)

    # Evita duplicar registros já migrados: informe a(s) coluna(s) que formam uma
    # "chave de negócio" (ex.: ["processo"]). Antes de inserir, o script consulta
    # o que já existe na tabela de destino e pula linhas repetidas.
    # Deixe None para não fazer essa checagem (insere tudo, mais rápido).
    colunas_chave_duplicidade: Optional[List[str]] = None

    # Comportamento do pandas ao gravar: "append" (padrão, adiciona linhas) ou
    # "replace" (apaga e recria a tabela — cuidado, derruba constraints/índices existentes)
    modo_insercao: str = "append"

    # Tamanho do lote de inserção (linhas por INSERT). Ajuste para baixo se a tabela
    # tiver muitas colunas e o SQL Server reclamar de limite de parâmetros.
    tamanho_lote: int = 500


# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.5) Conversores de tipo disponíveis para usar em `tipos_colunas`
# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# Cada um recebe uma coluna inteira (pd.Series) e devolve a coluna já convertida.
# Adicione novas chaves aqui se precisar de outro tipo de conversão específico.

def _converter_texto(serie: pd.Series) -> pd.Series:
    """Remove espaços nas pontas e converte vazios/'nan' em nulo de verdade."""
    serie = serie.astype(str).str.strip()
    return serie.replace({"nan": None, "None": None, "": None})


def _converter_inteiro(serie: pd.Series) -> pd.Series:
    """Converte para inteiro, aceitando nulos (Int64 do pandas, não o int nativo)."""
    return pd.to_numeric(serie, errors="coerce").astype("Int64")


def _converter_decimal(serie: pd.Series) -> pd.Series:
    """Converte para número decimal. Lida com valores já numéricos e com texto no
    formato brasileiro (ex.: '1.234,56')."""
    def _limpar(valor):
        if pd.isna(valor):
            return None
        if isinstance(valor, (int, float)):
            return valor
        texto = str(valor).strip()
        if "," in texto and "." in texto:
            texto = texto.replace(".", "").replace(",", ".")
        elif "," in texto:
            texto = texto.replace(",", ".")
        return texto
    return pd.to_numeric(serie.map(_limpar), errors="coerce")


def _converter_data(serie: pd.Series) -> pd.Series:
    """Converte para data (sem hora). dayfirst=True porque o Access/Excel no Brasil
    normalmente exporta como dd/mm/aaaa."""
    return pd.to_datetime(serie, dayfirst=True, errors="coerce").dt.date


def _converter_data_hora(serie: pd.Series) -> pd.Series:
    """Converte para data + hora."""
    return pd.to_datetime(serie, dayfirst=True, errors="coerce")


def _converter_booleano(serie: pd.Series) -> pd.Series:
    """Converte representações comuns de sim/não para True/False."""
    mapa = {
        "sim": True, "s": True, "true": True, "verdadeiro": True, "1": True, 1: True, 1.0: True,
        "não": False, "nao": False, "n": False, "false": False, "falso": False, "0": False, 0: False, 0.0: False,
    }
    def _mapear(valor):
        if pd.isna(valor):
            return None
        chave = str(valor).strip().lower() if not isinstance(valor, (int, float)) else valor
        return mapa.get(chave, None)
    return serie.map(_mapear)


def _converter_cpf(serie: pd.Series) -> pd.Series:
    """Deixa só os dígitos do CPF (remove pontos, traço, espaços). Útil tanto para
    gravar quanto para usar como chave de busca por relacionamento."""
    def _limpar(valor):
        if pd.isna(valor):
            return None
        digitos = re.sub(r"\D", "", str(valor))
        return digitos or None
    return serie.map(_limpar)


CONVERSORES_TIPO: Dict[str, Callable[[pd.Series], pd.Series]] = {
    "texto": _converter_texto,
    "inteiro": _converter_inteiro,
    "decimal": _converter_decimal,
    "data": _converter_data,
    "data_hora": _converter_data_hora,
    "booleano": _converter_booleano,
    "cpf": _converter_cpf,
}


# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.6) Configuração de cada tabela a migrar — EDITE/DUPLIQUE ESTA LISTA
# -------------------------------------------------------------------------------------------------------------------------------------------------------------

CONFIGURACOES_TABELAS: List[TabelaConfig] = [

    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    # EXEMPLO 1 — Processos de Férias (baseado no model ProcessosFerias / tabela
    # SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS), com busca do servidor_id por CPF.
    #
    # ATENÇÃO — confira antes de rodar:
    #   - O model ProcessosFerias.py define a coluna como "processo" (minúsculo).
    #     Você mencionou que a coluna de destino se chama "Processos" — ajustei o
    #     mapeamento abaixo para "Processos" como você descreveu, mas confirme o
    #     nome exato da coluna no SQL Server (maiúsculas/minúsculas podem importar
    #     dependendo da collation do banco) e corrija se necessário.
    #   - Ajuste "coluna_chave_busca" (abaixo, "cpf") para o nome real da coluna
    #     de CPF na tabela SGDP_SERVIDORES — não tenho o model Servidor.py para
    #     confirmar esse nome.
    #   - Ajuste os nomes das colunas do Excel ("Processo", "CPF") do lado
    #     esquerdo do mapeamento para bater com o que realmente sai do Access.
    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    TabelaConfig(
        nome_tabela="SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS",
        arquivo_excel=r"C:\Users\04252235154\Desktop\PROCESSOS_FERIAS_CENTRALIZADA.xlsx",
        aba=0,

        mapeamento_colunas={
                    "PROCESSO":                "processo",
                    "VINCULO":                 "vinculo",
                    "CÓDIGO LOTAÇÃO":          "codigo_lotacao",
                    "LOTAÇÃO":                 "lotacao",
                    "CODIGO BLOCO":            "codigo_bloco",
                    "NOME BLOCO":              "nome_bloco",
                },
        
        tipos_colunas={
            "processo":             "texto",
            "vinculo":              "texto",
            "codigo_lotacao":       "texto",
            "lotacao":              "texto",
            "codigo_bloco":         "texto",
            "nome_bloco":           "texto"
        },

        # Busca QUERY para inserir os dados relacionados no banco. Exemplo: CPF ---> Servidor_ID ou Vinculo ---> Vinculo_ID
        # que veio do Excel, ANTES de inserir o registro.
        buscas_relacionamento=[
            BuscaRelacionamento(
                coluna_origem="vinculo",                # Nome da coluna no DataFrame (renomeada pelo mapeamento_colunas) que contém o valor usado para buscar
                coluna_destino="vinculo_id",            # Nome da coluna de destino que vai receber o resultado da busca
                tabela_busca="SGDP_VINCULOS",           # tabela onde a busca será feita
                coluna_chave_busca="vinculo",           # coluna dessa tabela usada como CHAVE de busca
                coluna_valor_busca="id",                # coluna dessa tabela cujo valor será devolvido
                normalizador=lambda v: re.sub(r"\D", "", str(v)) if pd.notna(v) else v,
                remover_coluna_origem=True,             # não grava o valor da coluna_origem no banco, só usa para achar o ID
                obrigatorio=True,                       # sem servidor encontrado, descarta a linha (reportado no resumo)
            ),
        ],

        valores_fixos={},

        colunas_obrigatorias=["Processos", "vinculo_id"],

        colunas_chave_duplicidade=["Processos"],  # evita duplicar o mesmo processo se rodar 2x

        modo_insercao="append",
        tamanho_lote=500,
    ),

    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    # EXEMPLO 2 — modelo em branco para copiar ao migrar a próxima tabela.
    # Apague ou comente este bloco, ou preencha com a próxima tabela.
    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    # TabelaConfig(
    #     nome_tabela="NOME_DA_TABELA_DESTINO",
    #     arquivo_excel=r"C:\caminho\para\arquivo.xlsx",
    #     aba=0,
    #     mapeamento_colunas={
    #         "Coluna no Excel": "coluna_no_banco",
    #     },
    #     tipos_colunas={
    #         "coluna_no_banco": "texto",  # texto | inteiro | decimal | data | data_hora | booleano | cpf
    #     },
    #     buscas_relacionamento=[
    #         # BuscaRelacionamento(
    #         #     coluna_origem="cpf",
    #         #     coluna_destino="algum_id",
    #         #     tabela_busca="NOME_DA_TABELA_DE_BUSCA",
    #         #     coluna_chave_busca="cpf",
    #         #     coluna_valor_busca="id",
    #         # ),
    #     ],
    #     valores_fixos={},
    #     colunas_obrigatorias=[],
    #     colunas_chave_duplicidade=None,
    #     modo_insercao="append",
    #     tamanho_lote=500,
    # ),
]


# ===================================================================================================================================================================================================
#
#   2) EXECUÇÃO  ->  lógica genérica, não precisa mexer aqui ao trocar de tabela.
#
# ===================================================================================================================================================================================================

def criar_engine() -> Engine:
    """Cria a engine de conexão com o SQL Server, reaproveitando DATABASE_URI do
    projeto quando existir, ou montando a partir de variáveis separadas."""

    load_dotenv()

    uri = os.getenv("DATABASE_URI")

    if not uri:
        servidor = os.getenv("DB_SERVER", "localhost")
        banco = os.getenv("DB_NAME", "")
        driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server").replace(" ", "+")
        usuario = os.getenv("DB_USER")
        senha = os.getenv("DB_PASSWORD")

        if usuario and senha:
            uri = f"mssql+pyodbc://{usuario}:{senha}@{servidor}/{banco}?driver={driver}"
        else:
            uri = f"mssql+pyodbc://@{servidor}/{banco}?driver={driver}&trusted_connection=yes"

    logger.info("Conectando ao SQL Server...")
    # fast_executemany acelera muito a inserção em lote via pyodbc
    return create_engine(uri, fast_executemany=True)


def carregar_planilha(config: TabelaConfig) -> pd.DataFrame:
    """Lê o arquivo Excel indicado na configuração."""
    logger.info(f"  Lendo arquivo: {config.arquivo_excel}")
    df = pd.read_excel(config.arquivo_excel, sheet_name=config.aba, skiprows=config.linhas_pular)
    logger.info(f"  {len(df)} linha(s) lida(s) | colunas no Excel: {list(df.columns)}")
    return df


def selecionar_e_renomear_colunas(df: pd.DataFrame, config: TabelaConfig) -> pd.DataFrame:
    """Mantém só as colunas listadas em `mapeamento_colunas` (dropa o resto) e as
    renomeia para o nome usado no SQL Server (ou o nome de apoio usado numa busca)."""
    colunas_presentes = [c for c in config.mapeamento_colunas if c in df.columns]
    colunas_ausentes = [c for c in config.mapeamento_colunas if c not in df.columns]

    if colunas_ausentes:
        logger.warning(f"  Colunas do mapeamento não encontradas no Excel (ignoradas): {colunas_ausentes}")

    df = df[colunas_presentes].rename(columns=config.mapeamento_colunas)
    return df


def aplicar_conversoes_tipo(df: pd.DataFrame, config: TabelaConfig) -> pd.DataFrame:
    """Aplica, coluna a coluna, o conversor de tipo indicado em `tipos_colunas`."""
    for coluna, tipo in config.tipos_colunas.items():
        if coluna not in df.columns:
            continue
        conversor = CONVERSORES_TIPO.get(tipo)
        if conversor is None:
            logger.warning(f"  Tipo desconhecido '{tipo}' para a coluna '{coluna}' — deixando sem conversão")
            continue
        df[coluna] = conversor(df[coluna])
    return df


def resolver_relacionamentos(df: pd.DataFrame, config: TabelaConfig, engine: Engine) -> pd.DataFrame:
    """Executa as buscas configuradas em `buscas_relacionamento`, resolvendo cada
    valor de origem (ex.: CPF) no ID correspondente (ex.: servidor_id).

    Faz UMA única consulta por relacionamento (busca todos os valores únicos de
    uma vez, com IN (...)), em vez de uma consulta por linha — importante para
    não deixar a migração lenta em planilhas grandes.
    """
    for busca in config.buscas_relacionamento:
        if busca.coluna_origem not in df.columns:
            logger.warning(
                f"  Coluna '{busca.coluna_origem}' não encontrada — pulando busca de '{busca.coluna_destino}'"
            )
            continue

        logger.info(
            f"  Buscando '{busca.coluna_destino}' em {busca.tabela_busca} "
            f"a partir de '{busca.coluna_origem}' (chave: {busca.coluna_chave_busca})..."
        )

        # Valores únicos e não nulos que precisam ser buscados
        valores_origem = [v for v in df[busca.coluna_origem].dropna().unique().tolist()]

        if not valores_origem:
            df[busca.coluna_destino] = None
        else:
            query = (
                text(
                    f"SELECT {busca.coluna_chave_busca} AS chave, {busca.coluna_valor_busca} AS valor "
                    f"FROM {busca.tabela_busca} "
                    f"WHERE {busca.coluna_chave_busca} IN :valores"
                )
                .bindparams(bindparam("valores", expanding=True))
            )

            resultado = pd.read_sql(query, engine, params={"valores": valores_origem})

            # Normaliza tanto o valor vindo do Excel quanto o vindo do banco antes
            # de comparar (ex.: CPF com/sem pontuação em cada lado)
            if busca.normalizador:
                resultado["chave"] = resultado["chave"].map(busca.normalizador)
                chave_para_mapear = df[busca.coluna_origem].map(busca.normalizador)
            else:
                chave_para_mapear = df[busca.coluna_origem]

            mapa = dict(zip(resultado["chave"], resultado["valor"]))
            df[busca.coluna_destino] = chave_para_mapear.map(mapa)

        nao_encontrados = df[busca.coluna_destino].isna() & df[busca.coluna_origem].notna()
        qtd_nao_encontrados = int(nao_encontrados.sum())

        if qtd_nao_encontrados:
            if busca.obrigatorio:
                logger.warning(
                    f"  {qtd_nao_encontrados} linha(s) descartada(s): "
                    f"'{busca.coluna_origem}' não encontrado em {busca.tabela_busca}.{busca.coluna_chave_busca}"
                )
                df = df[~nao_encontrados]
            else:
                logger.warning(
                    f"  {qtd_nao_encontrados} linha(s) com '{busca.coluna_destino}' nulo "
                    f"(não encontrado em {busca.tabela_busca}, mas busca não é obrigatória)"
                )

        if busca.remover_coluna_origem and busca.coluna_origem in df.columns:
            df = df.drop(columns=[busca.coluna_origem])

    return df


def aplicar_valores_fixos(df: pd.DataFrame, config: TabelaConfig) -> pd.DataFrame:
    """Preenche colunas de destino que não vêm do Excel (valor fixo ou calculado)."""
    for coluna, valor in config.valores_fixos.items():
        df[coluna] = valor() if callable(valor) else valor
    return df


def validar_obrigatorias(df: pd.DataFrame, config: TabelaConfig):
    """Separa as linhas que têm todas as colunas obrigatórias preenchidas das que não têm."""
    if not config.colunas_obrigatorias:
        return df, df.iloc[0:0]

    colunas_existentes = [c for c in config.colunas_obrigatorias if c in df.columns]
    mask_validas = df[colunas_existentes].notna().all(axis=1)

    df_invalidas = df[~mask_validas]
    df_validas = df[mask_validas]

    if len(df_invalidas):
        logger.warning(f"  {len(df_invalidas)} linha(s) descartada(s) por falta de dado obrigatório {colunas_existentes}")

    return df_validas, df_invalidas


def remover_ja_migrados(df: pd.DataFrame, config: TabelaConfig, engine: Engine) -> pd.DataFrame:
    """Se `colunas_chave_duplicidade` estiver definida, consulta o que já existe na
    tabela de destino e remove do DataFrame as linhas já migradas."""
    if not config.colunas_chave_duplicidade or df.empty:
        return df

    colunas = config.colunas_chave_duplicidade
    colunas_sql = ", ".join(colunas)
    query = text(f"SELECT DISTINCT {colunas_sql} FROM {config.nome_tabela}")

    try:
        existentes = pd.read_sql(query, engine)
    except Exception as e:
        logger.warning(f"  Não foi possível checar duplicidade (tabela pode ainda não existir): {e}")
        return df

    if existentes.empty:
        return df

    antes = len(df)
    df = df.merge(existentes, on=colunas, how="left", indicator=True)
    df = df[df["_merge"] == "left_only"].drop(columns=["_merge"])
    removidos = antes - len(df)

    if removidos:
        logger.info(f"  {removidos} linha(s) já existiam no destino e foram ignoradas")

    return df


def inserir_dados(df: pd.DataFrame, config: TabelaConfig, engine: Engine, simular: bool) -> int:
    """Grava o DataFrame na tabela de destino (ou apenas simula, se SIMULACAO=True)."""
    if df.empty:
        logger.info("  Nenhuma linha para inserir.")
        return 0

    if simular:
        logger.info(f"  [SIMULAÇÃO] {len(df)} linha(s) seriam inseridas em '{config.nome_tabela}'. Amostra:")
        with pd.option_context("display.max_columns", None, "display.width", 160):
            logger.info(f"\n{df.head(5)}")
        return len(df)

    df.to_sql(
        config.nome_tabela,
        con=engine,
        if_exists=config.modo_insercao,
        index=False,
        chunksize=config.tamanho_lote,
        method="multi",
    )
    logger.info(f"  {len(df)} linha(s) inseridas em '{config.nome_tabela}'.")
    return len(df)


def migrar_tabela(config: TabelaConfig, engine: Engine, simular: bool) -> Dict[str, Any]:
    """Executa o pipeline completo:
    ler -> selecionar/renomear -> converter tipos -> resolver relacionamentos (IDs)
    -> aplicar valores fixos -> validar obrigatórias -> remover já migrados -> inserir
    para uma tabela."""
    logger.info(f"\n=== MIGRANDO: {config.nome_tabela} ===")
    try:
        df = carregar_planilha(config)
        df = selecionar_e_renomear_colunas(df, config)
        df = aplicar_conversoes_tipo(df, config)
        df = resolver_relacionamentos(df, config, engine)
        df = aplicar_valores_fixos(df, config)
        df, df_invalidas = validar_obrigatorias(df, config)
        df = remover_ja_migrados(df, config, engine)
        total_inserido = inserir_dados(df, config, engine, simular=simular)

        return {
            "tabela": config.nome_tabela,
            "sucesso": True,
            "inseridos": total_inserido,
            "descartados": len(df_invalidas),
        }

    except Exception as e:
        logger.error(f"  ERRO ao migrar '{config.nome_tabela}': {e}")
        import traceback
        traceback.print_exc()
        return {"tabela": config.nome_tabela, "sucesso": False, "erro": str(e)}


def imprimir_resumo(resultados: List[Dict[str, Any]]) -> None:
    logger.info("\n=== RESUMO DA MIGRAÇÃO ===")
    for r in resultados:
        if r["sucesso"]:
            logger.info(f"  {r['tabela']}: {r['inseridos']} inseridas | {r['descartados']} descartadas")
        else:
            logger.info(f"  {r['tabela']}: FALHOU -> {r['erro']}")


def main() -> None:
    modo = "SIMULAÇÃO (nada será gravado)" if SIMULACAO else "REAL (vai gravar no banco)"
    logger.info(f"=== MIGRAÇÃO ACCESS -> SQL SERVER (via Excel) | modo: {modo} ===")

    if not CONFIGURACOES_TABELAS:
        logger.warning("Nenhuma tabela configurada em CONFIGURACOES_TABELAS. Nada a fazer.")
        return

    engine = criar_engine()

    resultados = [migrar_tabela(config, engine, simular=SIMULACAO) for config in CONFIGURACOES_TABELAS]

    imprimir_resumo(resultados)


# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)