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
    3. Rode primeiro com SIMULACAO = True para conferir o que seria inserido,
       sem gravar nada no banco.
    4. Quando estiver tudo certo, mude SIMULACAO = False e rode de novo.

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
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Union

# Imports de terceiros
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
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

# Se True, o script faz todo o processamento (lê, limpa, converte) mas NÃO grava nada
# no SQL Server — só mostra quantas linhas seriam inseridas. Ótimo para conferir antes.
SIMULACAO = True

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
# 1.3) Estrutura de configuração de cada tabela
# -------------------------------------------------------------------------------------------------------------------------------------------------------------

@dataclass
class TabelaConfig:
    """Tudo que descreve a migração de UMA tabela: de qual Excel, para qual tabela,
    quais colunas entram, como se chamam no destino e que tipo cada uma tem."""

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
    mapeamento_colunas: Dict[str, str] = field(default_factory=dict)

    # (2) TIPOS DE DADOS
    # chave = nome da coluna já renomeada (destino) | valor = uma das chaves de CONVERSORES_TIPO
    tipos_colunas: Dict[str, str] = field(default_factory=dict)

    # (3) COLUNAS COM VALOR FIXO/CALCULADO, que não existem no Excel
    # (ex.: data de importação, origem do dado). Aceita valor literal ou uma função sem argumentos.
    valores_fixos: Dict[str, Any] = field(default_factory=dict)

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
# 1.4) Conversores de tipo disponíveis para usar em `tipos_colunas`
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


CONVERSORES_TIPO: Dict[str, Callable[[pd.Series], pd.Series]] = {
    "texto": _converter_texto,
    "inteiro": _converter_inteiro,
    "decimal": _converter_decimal,
    "data": _converter_data,
    "data_hora": _converter_data_hora,
    "booleano": _converter_booleano,
}


# -------------------------------------------------------------------------------------------------------------------------------------------------------------
# 1.5) Configuração de cada tabela a migrar — EDITE/DUPLIQUE ESTA LISTA
# -------------------------------------------------------------------------------------------------------------------------------------------------------------

CONFIGURACOES_TABELAS: List[TabelaConfig] = [

    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    # EXEMPLO 1 — baseado no model ProcessosSEI (SGDP_PROCESSOS_SEI) que você já tem no projeto.
    # Ajuste os nomes de coluna do Excel do lado esquerdo do mapeamento para bater
    # com o que realmente sai do Access.
    # ------------------------------------------------------------------------------------------------------------------------------------------------------
    TabelaConfig(
        nome_tabela="SGDP_PROCESSOS_SEI",
        arquivo_excel=r"C:\Users\SEU_USUARIO\Documents\migracao\processos_sei.xlsx",
        aba=0,

        mapeamento_colunas={
            "Data":                    "data",
            "Unidade":                 "unidade",
            "Processo":                "processo",
            "CPF":                     "cpf"
        },

        tipos_colunas={
            "data":                "data",
            "unidade":             "texto",
            "processo":            "texto",
            "atribuicao":          "texto",
            "anotacao":            "texto",
            "tipo":                "texto",
            "especificacao":       "texto",
            "prioridade":          "texto",
            "interessados":        "texto",
            "observacao":          "texto",
            "controle_de_prazo":   "texto",
            "para_devolver":       "texto",
            "aguardando_retorno":  "texto",
            "ultima_movimentacao": "inteiro",
            "marcadores":          "texto",
            "data_autuacao":       "data",
            "data_envio":          "data",
            "unidade_envio":       "texto",
            "situacao":            "texto",
        },

        # colunas que não existem no Excel, preenchidas na hora da migração
        valores_fixos={
            "criado_em": datetime.now,       # função sem args -> chamada no momento da inserção
            "atualizado_em": datetime.now,
        },

        colunas_obrigatorias=["processo"],       # sem número de processo, a linha é descartada

        colunas_chave_duplicidade=["processo"],  # evita duplicar o mesmo processo se rodar 2x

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
    #         "coluna_no_banco": "texto",  # texto | inteiro | decimal | data | data_hora | booleano
    #     },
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
    renomeia para o nome usado no SQL Server."""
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
    """Executa o pipeline completo (ler -> selecionar -> converter -> validar -> inserir)
    para uma tabela."""
    logger.info(f"\n=== MIGRANDO: {config.nome_tabela} ===")
    try:
        df = carregar_planilha(config)
        df = selecionar_e_renomear_colunas(df, config)
        df = aplicar_conversoes_tipo(df, config)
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