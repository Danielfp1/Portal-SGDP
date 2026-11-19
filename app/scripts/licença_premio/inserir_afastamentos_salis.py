"""
Lê uma planilha Excel do SALIS e insere em SGDP_SISTEMA_LP_AFASTAMENTOS.

Não grava linha invalidada. sujeito_confirmacao fica 0 e origem fica SALIS.
O tipo_afastamento sai dos pares já gravados na tabela: quando o mesmo
tipo_de_ocorrencia tem mais de uma sigla, usa a mais frequente entre as que
não são MANUAL_GEVAN. MANUAL_GEVAN só entra quando é a única sigla daquele texto.
Dois textos curtos do SALIS têm sigla fixa: TRATAMENTO DE SAÚDE vira LMA e
DOENÇA EM PESSOA DA FAMÍLIA vira LMB.

Sem --inserir o script só mostra o resumo e não grava.

Exemplo:
    python app/scripts/licença_premio/inserir_afastamentos_salis.py "C:\\caminho\\salis.xlsx"
    python app/scripts/licença_premio/inserir_afastamentos_salis.py "C:\\caminho\\salis.xlsx" --inserir
    python app/scripts/licença_premio/inserir_afastamentos_salis.py --arquivo "C:\\caminho\\salis.xlsx" --inserir
"""

import argparse
import os
import sys
import unicodedata
from datetime import date, datetime

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp

ORIGEM_SALIS = "SALIS"
SUJEITO_CONFIRMACAO = False
SIGLAS_SALIS = {
    "TRATAMENTO DE SAÚDE": "LMA",
    "DOENÇA EM PESSOA DA FAMÍLIA": "LMB",
}
TAMANHO_LOTE = 500
SIGLA_SO_MANUAL = "MANUAL_GEVAN"

TEXTOS_VAZIOS = {"", "-", "nan", "nat", "none", "null", "0", "false", "nao", "não", "n"}

ALIASES = {
    "vinculo_id": "vinculo_id",
    "vinculo": "vinculo_id",
    "id_vinculo": "vinculo_id",
    "cpf": "cpf",
    "data_de_inicio": "data_de_inicio",
    "data_inicio": "data_de_inicio",
    "dt_inicio": "data_de_inicio",
    "inicio": "data_de_inicio",
    "data_inicio_prevista": "data_de_inicio",
    "data_de_inicio_prevista": "data_de_inicio",
    "data_inicio_licenca": "data_de_inicio",
    "data_de_termino": "data_de_termino",
    "data_termino": "data_de_termino",
    "data_fim": "data_de_termino",
    "data_de_fim": "data_de_termino",
    "dt_fim": "data_de_termino",
    "termino": "data_de_termino",
    "data_fim_prevista": "data_de_termino",
    "data_de_fim_prevista": "data_de_termino",
    "data_fim_licenca": "data_de_termino",
    "tipo_de_ocorrencia": "tipo_de_ocorrencia",
    "tipo_ocorrencia": "tipo_de_ocorrencia",
    "ocorrencia_a_mais": "tipo_de_ocorrencia",
    "tipo_licenca_descricao": "tipo_de_ocorrencia",
    "tipo_licenca": "tipo_de_ocorrencia",
    "data_de_invalidacao": "data_de_invalidacao",
    "data_invalidacao": "data_de_invalidacao",
    "dt_invalidacao": "data_de_invalidacao",
    "dados_da_invalidacao": "data_de_invalidacao",
    "invalidado": "data_de_invalidacao",
    "invalidacao": "data_de_invalidacao",
    "invalido": "data_de_invalidacao",
    "ocorrencia_ja_existe": "ocorrencia_ja_existe",
}


def normalizar_cabecalho(nome) -> str:
    """Deixa o título da coluna comparável, sem acento e em minúsculas."""
    texto = unicodedata.normalize("NFKD", str(nome))
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    texto = texto.strip().lower().replace(" ", "_").replace("-", "_")
    texto = texto.replace("(", "").replace(")", "")
    while "__" in texto:
        texto = texto.replace("__", "_")
    return texto


def mapear_colunas(df: pd.DataFrame) -> dict:
    """Agrupa os títulos da planilha no nome usado pelo script."""
    mapa = {}
    for coluna in df.columns:
        canonico = ALIASES.get(normalizar_cabecalho(coluna))
        if canonico:
            mapa.setdefault(canonico, []).append(coluna)
    return mapa


def exigir_colunas(mapa: dict, colunas_planilha) -> None:
    """Para se faltar coluna obrigatória. Invalidação é opcional."""
    faltando = []
    for nome in ("tipo_de_ocorrencia", "data_de_inicio", "data_de_termino"):
        if nome not in mapa:
            faltando.append(nome)
    if "vinculo_id" not in mapa and "cpf" not in mapa:
        faltando.append("vinculo_id ou cpf")
    if not faltando:
        return
    titulos = ", ".join(str(coluna) for coluna in colunas_planilha)
    raise SystemExit(
        "A planilha não tem coluna reconhecida para: "
        + ", ".join(faltando)
        + f". Títulos encontrados: {titulos}"
    )


def esta_invalidado(valor) -> bool:
    """Verdadeiro quando a célula marca a ocorrência como invalidada."""
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return False
    try:
        if pd.isna(valor):
            return False
    except TypeError:
        pass
    if isinstance(valor, (int, float)):
        return valor != 0
    if isinstance(valor, (datetime, date, pd.Timestamp)):
        return True
    return str(valor).strip().lower() not in TEXTOS_VAZIOS


def resposta_nao(valor) -> bool:
    """Verdadeiro quando a célula é não, com ou sem acento."""
    if isinstance(valor, bool):
        return not valor
    if valor is None:
        return False
    try:
        if pd.isna(valor):
            return False
    except TypeError:
        pass
    if isinstance(valor, (int, float)) and valor == 0:
        return True
    texto = unicodedata.normalize("NFKD", str(valor).strip().lower())
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return texto in {"nao", "n", "false", "0"}


def limpar_tipo(valor):
    """Tira espaço nas pontas e uniformiza travessão, sem juntar espaços internos."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except TypeError:
        pass
    texto = str(valor).replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ").strip()
    if not texto or texto.lower() in TEXTOS_VAZIOS:
        return None
    return texto


def para_inteiro(valor):
    """Converte vínculo da planilha em id. '24.981' vira 24981. '104470 MATERNIDADE' vira 104470."""
    if valor is None or isinstance(valor, bool):
        return None
    try:
        if pd.isna(valor):
            return None
    except TypeError:
        pass
    if isinstance(valor, int):
        return valor if valor > 0 else None
    if isinstance(valor, float):
        if valor != int(valor) or valor <= 0:
            return None
        return int(valor)

    texto = str(valor).strip()
    if " " in texto:
        texto = texto.split()[0]
    if texto.endswith(".0"):
        texto = texto[:-2]
    partes = texto.split(".")
    grupos_de_milhar = len(partes) > 1 and all(parte.isdigit() for parte in partes)
    grupos_de_milhar = grupos_de_milhar and all(len(parte) == 3 for parte in partes[1:])
    if grupos_de_milhar:
        texto = "".join(partes)
    if not texto.isdigit():
        return None
    numero = int(texto)
    return numero if numero > 0 else None


def digitos_cpf(valor):
    """Devolve o CPF com 11 dígitos, ou None."""
    if valor is None or isinstance(valor, bool):
        return None
    try:
        if pd.isna(valor):
            return None
    except TypeError:
        pass
    if isinstance(valor, float) and valor == int(valor):
        texto = str(int(valor))
    elif isinstance(valor, int):
        texto = str(valor)
    else:
        texto = str(valor).strip()
    digitos = "".join(caractere for caractere in texto if caractere.isdigit())
    if not digitos or len(digitos) > 11:
        return None
    return digitos.zfill(11)


def montar_tabela(df: pd.DataFrame, mapa: dict) -> pd.DataFrame:
    """Monta as colunas usadas na inclusão e marca quem está invalidado."""
    tabela = pd.DataFrame(index=df.index)
    tabela["linha_planilha"] = df.index + 2
    for nome in (
        "vinculo_id",
        "cpf",
        "data_de_inicio",
        "data_de_termino",
        "tipo_de_ocorrencia",
        "ocorrencia_ja_existe",
    ):
        colunas = mapa.get(nome)
        if colunas:
            tabela[nome] = df[colunas[0]].values

    invalidado = pd.Series(False, index=df.index)
    for coluna in mapa.get("data_de_invalidacao", []):
        invalidado = invalidado | df[coluna].map(esta_invalidado)
    tabela["_invalidado"] = invalidado.to_numpy()
    return tabela


def classificar_datas(df: pd.DataFrame):
    """Separa linhas com as duas datas válidas e início até o término."""
    df = df.copy()
    df["data_de_inicio"] = pd.to_datetime(df["data_de_inicio"], dayfirst=True, errors="coerce")
    df["data_de_termino"] = pd.to_datetime(df["data_de_termino"], dayfirst=True, errors="coerce")
    tem_datas = df["data_de_inicio"].notna() & df["data_de_termino"].notna()
    sem_data = df[~tem_datas].copy()
    com_data = df[tem_datas].copy()
    invertida = com_data[com_data["data_de_inicio"] > com_data["data_de_termino"]].copy()
    ok = com_data[com_data["data_de_inicio"] <= com_data["data_de_termino"]].copy()
    if not ok.empty:
        ok["data_de_inicio"] = ok["data_de_inicio"].dt.date
        ok["data_de_termino"] = ok["data_de_termino"].dt.date
    return ok, sem_data, invertida


def escolher_sigla(opcoes: list) -> str:
    """
    Escolhe a sigla já usada na tabela para aquele texto.
    MANUAL_GEVAN fica de fora quando existe outra sigla para o mesmo tipo.
    """
    especificas = [item for item in opcoes if item[0] != SIGLA_SO_MANUAL]
    candidatas = especificas or opcoes
    candidatas.sort(key=lambda item: (-item[1], item[0]))
    return candidatas[0][0]


def carregar_mapa_tipos() -> tuple:
    """Lê os pares distintos de tipo e sigla que já estão em AfastamentosLp."""
    query = text(
        """
        SELECT
            LTRIM(RTRIM(tipo_de_ocorrencia)) AS tipo_de_ocorrencia,
            LTRIM(RTRIM(tipo_afastamento)) AS tipo_afastamento,
            COUNT(*) AS quantidade
        FROM SGDP_SISTEMA_LP_AFASTAMENTOS
        WHERE tipo_de_ocorrencia IS NOT NULL
          AND tipo_afastamento IS NOT NULL
        GROUP BY LTRIM(RTRIM(tipo_de_ocorrencia)), LTRIM(RTRIM(tipo_afastamento))
        """
    )
    df = pd.read_sql(query, db.engine)
    grupos = {}
    for _, linha in df.iterrows():
        tipo = limpar_tipo(linha["tipo_de_ocorrencia"])
        sigla = limpar_tipo(linha["tipo_afastamento"])
        if not tipo or not sigla:
            continue
        grupos.setdefault(tipo, []).append((sigla, int(linha["quantidade"])))

    mapa = {}
    avisos = []
    for tipo in sorted(grupos):
        opcoes = grupos[tipo]
        sigla = escolher_sigla(opcoes)
        mapa[tipo] = sigla
        if len(opcoes) == 1:
            continue
        detalhe = ", ".join(
            f"{nome} ({quantidade})"
            for nome, quantidade in sorted(opcoes, key=lambda item: (-item[1], item[0]))
        )
        avisos.append(f"{tipo} -> {sigla} | na tabela: {detalhe}")
    return mapa, avisos


def sigla_do_texto(texto, mapa: dict):
    """Sigla fixa do SALIS, ou a sigla já usada na tabela para o mesmo texto."""
    if texto is None:
        return None
    sigla = SIGLAS_SALIS.get(texto)
    if sigla:
        return sigla
    return mapa.get(texto)


def aplicar_tipo(df: pd.DataFrame, mapa: dict):
    """Preenche tipo_afastamento. Linha com texto desconhecido fica de fora."""
    df = df.copy()
    df["tipo_de_ocorrencia"] = df["tipo_de_ocorrencia"].map(limpar_tipo)
    df["tipo_afastamento"] = df["tipo_de_ocorrencia"].map(lambda texto: sigla_do_texto(texto, mapa))
    reconhecido = df["tipo_de_ocorrencia"].notna() & df["tipo_afastamento"].notna()
    return df[reconhecido].copy(), df[~reconhecido].copy()


def consultar_em_lotes(valores: list, sql: str) -> pd.DataFrame:
    """Roda a mesma consulta em lotes para não estourar o limite de parâmetros."""
    if not valores:
        return pd.DataFrame()
    frames = []
    for inicio in range(0, len(valores), TAMANHO_LOTE):
        lote = valores[inicio : inicio + TAMANHO_LOTE]
        placeholders = ", ".join(f":p{indice}" for indice in range(len(lote)))
        params = {f"p{indice}": valor for indice, valor in enumerate(lote)}
        frames.append(pd.read_sql(text(sql.format(placeholders=placeholders)), db.engine, params=params))
    return pd.concat(frames, ignore_index=True)


def buscar_vinculos_por_id(ids: list) -> pd.DataFrame:
    """Devolve vinculo_id e o CPF gravado no servidor."""
    sql = """
        SELECT v.id AS vinculo_id, s.cpf AS cpf
        FROM SGDP_VINCULOS v
        INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
        WHERE v.id IN ({placeholders})
    """
    return consultar_em_lotes(ids, sql)


def buscar_vinculos_por_cpf(cpfs: list) -> pd.DataFrame:
    """Localiza vínculos pelo CPF só com dígitos."""
    sql = """
        SELECT
            v.id AS vinculo_id,
            s.cpf AS cpf,
            REPLACE(REPLACE(REPLACE(s.cpf, '.', ''), '-', ''), ' ', '') AS cpf_digitos
        FROM SGDP_VINCULOS v
        INNER JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
        WHERE REPLACE(REPLACE(REPLACE(s.cpf, '.', ''), '-', ''), ' ', '') IN ({placeholders})
    """
    return consultar_em_lotes(cpfs, sql)


def resolver_por_id(df: pd.DataFrame):
    """Mantém quem tem vinculo_id que existe em SGDP_VINCULOS."""
    df = df.copy()
    df["vinculo_id"] = df["vinculo_id"].map(para_inteiro)
    com_id = df[df["vinculo_id"].notna()].copy()
    sem_id = df[df["vinculo_id"].isna()].copy()
    if com_id.empty:
        return com_id, sem_id

    ids = sorted({int(valor) for valor in com_id["vinculo_id"].tolist()})
    banco = buscar_vinculos_por_id(ids)
    if banco.empty:
        return com_id.iloc[0:0].copy(), pd.concat([sem_id, com_id], ignore_index=True)

    banco["vinculo_id"] = banco["vinculo_id"].astype(int)
    cpf_por_id = banco.drop_duplicates("vinculo_id").set_index("vinculo_id")["cpf"]
    com_id["vinculo_id"] = com_id["vinculo_id"].astype(int)
    existe = com_id["vinculo_id"].isin(set(cpf_por_id.index))
    validos = com_id[existe].copy()
    validos["cpf"] = validos["vinculo_id"].map(cpf_por_id)
    return validos, pd.concat([sem_id, com_id[~existe]], ignore_index=True)


def resolver_por_cpf(df: pd.DataFrame):
    """
    Usa o CPF quando a linha não tem vínculo.
    CPF com mais de um vínculo não é escolhido.
    """
    if df.empty or "cpf" not in df.columns:
        vazio = df.iloc[0:0].copy() if not df.empty else pd.DataFrame()
        return vazio, df, vazio

    df = df.copy()
    df["cpf_digitos"] = df["cpf"].map(digitos_cpf)
    sem_cpf = df[df["cpf_digitos"].isna()].copy()
    com_cpf = df[df["cpf_digitos"].notna()].copy()
    if com_cpf.empty:
        return com_cpf, sem_cpf, com_cpf.iloc[0:0].copy()

    cpfs = sorted(set(com_cpf["cpf_digitos"].tolist()))
    banco = buscar_vinculos_por_cpf(cpfs)
    if banco.empty:
        return com_cpf.iloc[0:0].copy(), pd.concat([sem_cpf, com_cpf], ignore_index=True), com_cpf.iloc[0:0].copy()

    banco["cpf_digitos"] = banco["cpf_digitos"].astype(str).str.replace(r"\D", "", regex=True).str.zfill(11)
    contagem = banco.groupby("cpf_digitos")["vinculo_id"].nunique()
    unicos = set(contagem[contagem == 1].index)
    varios = set(contagem[contagem > 1].index)
    escolhidos = banco[banco["cpf_digitos"].isin(unicos)].drop_duplicates("cpf_digitos")
    id_por_cpf = escolhidos.set_index("cpf_digitos")["vinculo_id"].astype(int)
    cpf_por_cpf = escolhidos.set_index("cpf_digitos")["cpf"]

    unico = com_cpf[com_cpf["cpf_digitos"].isin(unicos)].copy()
    unico["vinculo_id"] = unico["cpf_digitos"].map(id_por_cpf).astype(int)
    unico["cpf"] = unico["cpf_digitos"].map(cpf_por_cpf)
    ambiguos = com_cpf[com_cpf["cpf_digitos"].isin(varios)].copy()
    sem_cadastro = com_cpf[~com_cpf["cpf_digitos"].isin(unicos | varios)].copy()
    return unico.drop(columns=["cpf_digitos"]), pd.concat([sem_cpf, sem_cadastro], ignore_index=True), ambiguos


def resolver_vinculos(df: pd.DataFrame):
    """Resolve o vínculo pela coluna da planilha ou, na falta dela, pelo CPF."""
    if "vinculo_id" not in df.columns:
        df = df.copy()
        df["vinculo_id"] = None
    por_id, resto = resolver_por_id(df)
    por_cpf, sem_vinculo, ambiguos = resolver_por_cpf(resto)
    partes = [parte for parte in (por_id, por_cpf) if not parte.empty]
    if not partes:
        return df.iloc[0:0].copy(), sem_vinculo, ambiguos
    return pd.concat(partes, ignore_index=True), sem_vinculo, ambiguos


def como_data(valor):
    """Normaliza data vinda do SQL ou da planilha."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except TypeError:
        pass
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return None


def chave_afastamento(vinculo_id, inicio, fim, tipo) -> tuple:
    """Chave usada para não inserir o mesmo período duas vezes."""
    return (int(vinculo_id), como_data(inicio), como_data(fim), limpar_tipo(tipo))


def buscar_ja_existentes(vinculo_ids: list) -> set:
    """Chaves já gravadas em SGDP_SISTEMA_LP_AFASTAMENTOS para esses vínculos."""
    sql = """
        SELECT vinculo_id, data_de_inicio, data_de_termino, tipo_de_ocorrencia
        FROM SGDP_SISTEMA_LP_AFASTAMENTOS
        WHERE vinculo_id IN ({placeholders})
    """
    banco = consultar_em_lotes(vinculo_ids, sql)
    if banco.empty:
        return set()
    return {
        chave_afastamento(
            linha.vinculo_id,
            linha.data_de_inicio,
            linha.data_de_termino,
            linha.tipo_de_ocorrencia,
        )
        for linha in banco.itertuples(index=False)
    }


def tirar_ja_existentes(df: pd.DataFrame):
    """Separa o que já está na tabela com o mesmo vínculo, período e tipo."""
    if df.empty:
        return df, df
    ids = sorted({int(valor) for valor in df["vinculo_id"].tolist()})
    existentes = buscar_ja_existentes(ids)
    chaves = [
        chave_afastamento(vinculo, inicio, fim, tipo)
        for vinculo, inicio, fim, tipo in zip(
            df["vinculo_id"],
            df["data_de_inicio"],
            df["data_de_termino"],
            df["tipo_de_ocorrencia"],
        )
    ]
    mascara = pd.Series([chave in existentes for chave in chaves], index=df.index)
    return df[~mascara].copy(), df[mascara].copy()


def com_motivo(df: pd.DataFrame, motivo: str) -> pd.DataFrame:
    """Copia o recorte e grava o motivo de ter ficado de fora."""
    if df is None or df.empty:
        return pd.DataFrame()
    saida = df.copy()
    saida["motivo"] = motivo
    return saida


def gravar_nao_inseridos(arquivo: str, partes: list) -> None:
    """Grava, ao lado da planilha, as linhas que não entram na tabela."""
    frames = [parte for parte in partes if parte is not None and not parte.empty]
    if not frames:
        return
    relatorio = pd.concat(frames, ignore_index=True)
    colunas = [
        "linha_planilha",
        "vinculo_id",
        "cpf",
        "data_de_inicio",
        "data_de_termino",
        "tipo_de_ocorrencia",
        "motivo",
    ]
    relatorio = relatorio[[coluna for coluna in colunas if coluna in relatorio.columns]]
    destino = os.path.splitext(arquivo)[0] + "_nao_inseridos.xlsx"
    relatorio.to_excel(destino, index=False)
    print(f"Linhas não inseridas: {destino}")


def cpf_para_gravar(valor):
    """CPF no tamanho da coluna, ou None quando a célula está vazia."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except TypeError:
        pass
    texto = str(valor).strip()
    if not texto or texto.lower() in TEXTOS_VAZIOS:
        return None
    return texto[:14]


def montar_registros(df: pd.DataFrame) -> list:
    """Cria os objetos de AfastamentosLp prontos para gravar."""
    colunas = [
        "vinculo_id",
        "cpf",
        "data_de_inicio",
        "data_de_termino",
        "tipo_de_ocorrencia",
        "tipo_afastamento",
    ]
    registros = []
    for linha in df[colunas].itertuples(index=False):
        registros.append(
            AfastamentosLp(
                vinculo_id=int(linha.vinculo_id),
                cpf=cpf_para_gravar(linha.cpf),
                data_de_inicio=como_data(linha.data_de_inicio),
                data_de_termino=como_data(linha.data_de_termino),
                tipo_de_ocorrencia=linha.tipo_de_ocorrencia,
                sujeito_confirmacao=SUJEITO_CONFIRMACAO,
                origem=ORIGEM_SALIS,
                tipo_afastamento=linha.tipo_afastamento,
            )
        )
    return registros


def inserir_afastamentos(registros: list) -> int:
    """Grava o lote inteiro. Se falhar, não deixa inclusão pela metade."""
    if not registros:
        print("Nenhum registro para inserir.")
        return 0
    print(f"Inserindo {len(registros)} registro(s) em SGDP_SISTEMA_LP_AFASTAMENTOS...")
    try:
        db.session.add_all(registros)
        db.session.commit()
    except Exception as erro:
        db.session.rollback()
        raise RuntimeError(f"Falha ao inserir em SGDP_SISTEMA_LP_AFASTAMENTOS: {erro}") from erro
    print(f"Inserção concluída: {len(registros)} registro(s).")
    return len(registros)


def imprimir_tipos_desconhecidos(df: pd.DataFrame) -> None:
    """Lista os textos da planilha que não existem na tabela."""
    if df.empty or "tipo_de_ocorrencia" not in df.columns:
        return
    contagem = df["tipo_de_ocorrencia"].map(limpar_tipo).fillna("(vazio)").value_counts()
    print("Tipos sem correspondência na tabela:")
    for tipo, quantidade in contagem.items():
        print(f"  {quantidade} | {tipo}")


def ler_argumentos():
    """Lê o caminho da planilha. Sem --inserir nada é gravado na tabela."""
    parser = argparse.ArgumentParser(
        description="Insere afastamentos do Excel SALIS em SGDP_SISTEMA_LP_AFASTAMENTOS."
    )
    parser.add_argument(
        "arquivo",
        nargs="?",
        help="Caminho do arquivo Excel (.xlsx)",
    )
    parser.add_argument(
        "--arquivo",
        dest="arquivo_flag",
        metavar="CAMINHO",
        help="Caminho do .xlsx (alternativa ao argumento posicional)",
    )
    parser.add_argument("--aba", default=0, help="Nome ou índice da aba. Padrão: primeira aba.")
    parser.add_argument(
        "--inserir",
        action="store_true",
        help="Grava na tabela. Sem esta flag o script só mostra o resumo.",
    )
    args = parser.parse_args()
    caminho = args.arquivo or args.arquivo_flag
    if not caminho:
        parser.error("informe o caminho do arquivo Excel (.xlsx)")
    caminho = os.path.abspath(caminho)
    if not os.path.isfile(caminho):
        raise SystemExit(f"Arquivo não encontrado: {caminho}")
    if not caminho.lower().endswith(".xlsx"):
        raise SystemExit("O arquivo precisa ser .xlsx")
    aba = int(args.aba) if str(args.aba).isdigit() else args.aba
    return caminho, aba, args.inserir


def preparar_inclusao(arquivo: str, aba):
    """Lê a planilha, tira invalidado e devolve o que pode ser inserido."""
    planilha = pd.read_excel(arquivo, sheet_name=aba)
    print(f"Linhas lidas: {len(planilha)}")
    mapa = mapear_colunas(planilha)
    exigir_colunas(mapa, planilha.columns)
    tabela = montar_tabela(planilha, mapa)
    if "data_de_invalidacao" not in mapa:
        print("Sem coluna de invalidação: nenhuma linha será descartada por esse motivo.")

    invalidos = tabela[tabela["_invalidado"]].copy()
    validos = tabela[~tabela["_invalidado"]].copy()
    print(f"Invalidados (não entram): {len(invalidos)}")

    if "ocorrencia_ja_existe" in validos.columns:
        nova = validos["ocorrencia_ja_existe"].map(resposta_nao)
        ja_na_planilha = validos[~nova].copy()
        validos = validos[nova].copy()
        print(f"Ocorrência já existe na planilha (não entram): {len(ja_na_planilha)}")
    else:
        ja_na_planilha = validos.iloc[0:0].copy()

    com_data, sem_data, invertida = classificar_datas(validos)
    mapa_tipos, avisos = carregar_mapa_tipos()
    if avisos:
        print("Tipos com mais de uma sigla na tabela (usada a sigla específica mais frequente):")
        for aviso in avisos:
            print(f"  {aviso}")

    com_tipo, sem_tipo = aplicar_tipo(com_data, mapa_tipos)
    com_vinculo, sem_vinculo, ambiguos = resolver_vinculos(com_tipo)

    if not com_vinculo.empty:
        repetido = com_vinculo.duplicated(
            subset=["vinculo_id", "data_de_inicio", "data_de_termino", "tipo_de_ocorrencia"],
            keep="first",
        )
        repetidos = com_vinculo[repetido].copy()
        unicos = com_vinculo[~repetido].copy()
    else:
        repetidos = com_vinculo
        unicos = com_vinculo

    novos, ja_existentes = tirar_ja_existentes(unicos)
    return {
        "novos": novos,
        "sem_data": sem_data,
        "invertida": invertida,
        "sem_tipo": sem_tipo,
        "sem_vinculo": sem_vinculo,
        "ambiguos": ambiguos,
        "repetidos": repetidos,
        "ja_existentes": ja_existentes,
        "ja_na_planilha": ja_na_planilha,
    }


def imprimir_resumo(resultado: dict) -> None:
    """Mostra quantas linhas ficaram em cada situação."""
    print(f"Sem data válida: {len(resultado['sem_data'])}")
    print(f"Início posterior ao término: {len(resultado['invertida'])}")
    print(f"Tipo sem correspondência na tabela: {len(resultado['sem_tipo'])}")
    imprimir_tipos_desconhecidos(resultado["sem_tipo"])
    print(f"Sem vínculo: {len(resultado['sem_vinculo'])}")
    print(f"CPF com mais de um vínculo: {len(resultado['ambiguos'])}")
    print(f"Repetidos na planilha: {len(resultado['repetidos'])}")
    print(f"Ocorrência já existe na planilha: {len(resultado['ja_na_planilha'])}")
    print(f"Já existentes na tabela: {len(resultado['ja_existentes'])}")
    print(f"Prontos para inclusão: {len(resultado['novos'])}")


def main():
    load_dotenv()
    arquivo, aba, deve_inserir = ler_argumentos()
    resultado = preparar_inclusao(arquivo, aba)
    imprimir_resumo(resultado)
    gravar_nao_inseridos(
        arquivo,
        [
            com_motivo(resultado["sem_data"], "sem data válida"),
            com_motivo(resultado["invertida"], "início posterior ao término"),
            com_motivo(resultado["sem_tipo"], "tipo sem correspondência na tabela"),
            com_motivo(resultado["sem_vinculo"], "sem vínculo"),
            com_motivo(resultado["ambiguos"], "CPF com mais de um vínculo"),
            com_motivo(resultado["repetidos"], "repetido na planilha"),
            com_motivo(resultado["ja_na_planilha"], "ocorrência já existe na planilha"),
            com_motivo(resultado["ja_existentes"], "já existe na tabela"),
        ],
    )
    if not deve_inserir:
        print("Nada foi gravado. Rode de novo com --inserir para gravar.")
        return
    inserir_afastamentos(montar_registros(resultado["novos"]))


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        main()
