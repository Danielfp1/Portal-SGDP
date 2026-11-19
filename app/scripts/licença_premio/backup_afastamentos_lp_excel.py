"""
Copia SGDP_SISTEMA_LP_AFASTAMENTOS para um Excel.

Com --apagar, remove em seguida as linhas com sujeito_confirmacao = 1
que não são Licença-Prêmio nem MANUAL_GEVAN. Sem a flag, só gera o arquivo.

A cópia fica ao lado deste script, em .xlsx. Não cria tabela no banco:
migration derruba tabela que não está nos modelos.

Exemplo:
    python app/scripts/licença_premio/backup_afastamentos_lp_excel.py
    python app/scripts/licença_premio/backup_afastamentos_lp_excel.py --apagar
"""

import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import bindparam, text

sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

RAIZ_PROJETO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
os.chdir(RAIZ_PROJETO)

from app.config.config import create_context
from app.config.db import db

ABA_TABELA = "Afastamentos"
ABA_APAGAR = "A apagar"
TAMANHO_LOTE = 500
LIMITE_CELULA = 32000

CONSULTA_TABELA = "SELECT * FROM dbo.SGDP_SISTEMA_LP_AFASTAMENTOS ORDER BY id"
APAGAR_LOTE = text(
    "DELETE FROM dbo.SGDP_SISTEMA_LP_AFASTAMENTOS WHERE id IN :ids"
).bindparams(bindparam("ids", expanding=True))


def sem_acento(valor) -> str:
    """Minúsculas, sem acento, para comparar o nome da licença."""
    texto = "" if valor is None else str(valor)
    sem_marca = unicodedata.normalize("NFD", texto)
    sem_marca = "".join(caractere for caractere in sem_marca if unicodedata.category(caractere) != "Mn")
    return sem_marca.lower()


def sigla_afastamento(tipo_afastamento) -> str:
    """Sigla sem espaço, em maiúsculas. Vazio quando a célula não tem texto."""
    if tipo_afastamento is None:
        return ""
    try:
        if pd.isna(tipo_afastamento):
            return ""
    except TypeError:
        pass
    return str(tipo_afastamento).strip().upper()


def eh_licenca_premio(tipo_afastamento, tipo_de_ocorrencia) -> bool:
    """
    Licença-Prêmio fica na tabela.
    Vale a sigla LP ou o nome da licença no tipo de ocorrência.
    """
    if sigla_afastamento(tipo_afastamento) == "LP":
        return True
    nome = sem_acento(tipo_de_ocorrencia)
    return "licenca-premio" in nome or "licenca premio" in nome


def permanece_na_tabela(tipo_afastamento, tipo_de_ocorrencia) -> bool:
    """Licença-Prêmio e MANUAL_GEVAN não entram na exclusão."""
    if sigla_afastamento(tipo_afastamento) == "MANUAL_GEVAN":
        return True
    return eh_licenca_premio(tipo_afastamento, tipo_de_ocorrencia)


def esta_confirmado(valor) -> bool:
    """sujeito_confirmacao ligado. Vazio e 0 ficam de fora."""
    if valor is None:
        return False
    try:
        if pd.isna(valor):
            return False
    except TypeError:
        pass
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return valor == 1
    return str(valor).strip().lower() in {"1", "true", "sim"}


def texto_para_excel(valor):
    """JSON vira texto. Tira caractere que o Excel recusa e corta no limite da célula."""
    if isinstance(valor, (dict, list)):
        valor = json.dumps(valor, ensure_ascii=False, default=str)
    if not isinstance(valor, str):
        return valor
    limpo = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", valor)
    if len(limpo) > LIMITE_CELULA:
        return limpo[:LIMITE_CELULA]
    return limpo


def preparar_planilha(tabela: pd.DataFrame) -> pd.DataFrame:
    """Deixa a cópia gravável no Excel sem mudar o que veio do banco."""
    planilha = tabela.copy()
    for coluna in planilha.columns:
        if planilha[coluna].dtype == object:
            planilha[coluna] = planilha[coluna].map(texto_para_excel)
    return planilha


def ler_tabela() -> pd.DataFrame:
    """Lê a tabela inteira. A conexão fecha ao terminar a leitura."""
    return pd.read_sql(CONSULTA_TABELA, db.engine)


def linhas_a_apagar(tabela: pd.DataFrame) -> pd.DataFrame:
    """Confirmadas que não são Licença-Prêmio nem MANUAL_GEVAN."""
    if tabela.empty:
        return tabela
    confirmada = tabela["sujeito_confirmacao"].map(esta_confirmado)
    fica = [
        permanece_na_tabela(tipo, ocorrencia)
        for tipo, ocorrencia in zip(tabela["tipo_afastamento"], tabela["tipo_de_ocorrencia"])
    ]
    return tabela[confirmada & ~pd.Series(fica, index=tabela.index)].copy()


def caminho_do_backup() -> str:
    """Arquivo novo ao lado do script, com data e hora no nome."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome = f"SGDP_SISTEMA_LP_AFASTAMENTOS_{marca}.xlsx"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), nome)


def gravar_excel(tabela: pd.DataFrame, apagar: pd.DataFrame, caminho: str) -> None:
    """Grava a tabela inteira e a aba do que a exclusão tiraria."""
    with pd.ExcelWriter(
        caminho,
        engine="openpyxl",
        date_format="DD/MM/YYYY",
        datetime_format="DD/MM/YYYY HH:MM:SS",
    ) as escritor:
        preparar_planilha(tabela).to_excel(escritor, index=False, sheet_name=ABA_TABELA)
        preparar_planilha(apagar).to_excel(escritor, index=False, sheet_name=ABA_APAGAR)


def conferir_excel(caminho: str, quantidade: int) -> None:
    """Recusa a exclusão se o arquivo não tiver a tabela inteira."""
    if not os.path.isfile(caminho) or os.path.getsize(caminho) == 0:
        raise RuntimeError(f"Backup não foi gravado: {caminho}")
    gravado = pd.read_excel(caminho, sheet_name=ABA_TABELA)
    if len(gravado) != quantidade:
        raise RuntimeError(
            f"Backup com {len(gravado)} linha(s); a tabela tinha {quantidade}. Nada foi apagado."
        )


def imprimir_resumo(tabela: pd.DataFrame, apagar: pd.DataFrame) -> None:
    """Mostra o total, o que sairia e o que permanece entre as confirmadas."""
    if tabela.empty:
        print("Linhas na tabela: 0")
        print("Linhas a apagar: 0")
        return
    confirmada = tabela["sujeito_confirmacao"].map(esta_confirmado)
    premio = pd.Series(
        [
            eh_licenca_premio(tipo, ocorrencia)
            for tipo, ocorrencia in zip(tabela["tipo_afastamento"], tabela["tipo_de_ocorrencia"])
        ],
        index=tabela.index,
    )
    manual = tabela["tipo_afastamento"].map(sigla_afastamento) == "MANUAL_GEVAN"
    print(f"Linhas na tabela: {len(tabela)}")
    print(f"Linhas a apagar: {len(apagar)}")
    print(f"Licença-Prêmio confirmada que permanece: {int((confirmada & premio).sum())}")
    print(f"MANUAL_GEVAN confirmada que permanece: {int((confirmada & manual & ~premio).sum())}")
    if apagar.empty or "tipo_afastamento" not in apagar.columns:
        return
    contagem = apagar["tipo_afastamento"].fillna("(vazio)").astype(str).str.strip().value_counts()
    for tipo, quantidade in contagem.items():
        print(f"  {quantidade} | {tipo}")


def apagar_ids(ids: list) -> int:
    """Apaga os ids do backup, em lotes curtos, depois que o Excel já está no disco."""
    apagados = 0
    for inicio in range(0, len(ids), TAMANHO_LOTE):
        lote = [int(item) for item in ids[inicio:inicio + TAMANHO_LOTE]]
        try:
            resultado = db.session.execute(APAGAR_LOTE, {"ids": lote})
            db.session.commit()
        except Exception as erro:
            db.session.rollback()
            raise RuntimeError(f"Falha ao apagar o lote a partir do id {lote[0]}: {erro}") from erro
        apagados += resultado.rowcount or 0
        print(f"Apagadas {apagados} de {len(ids)}")
    return apagados


def ler_argumentos() -> bool:
    """Sem --apagar o script só grava o Excel."""
    parser = argparse.ArgumentParser(
        description="Copia SGDP_SISTEMA_LP_AFASTAMENTOS para Excel e, com --apagar, tira os confirmados que não são LP nem MANUAL_GEVAN."
    )
    parser.add_argument(
        "--apagar",
        action="store_true",
        help="Apaga sujeito_confirmacao = 1 que não é Licença-Prêmio nem MANUAL_GEVAN, depois do Excel conferido.",
    )
    return parser.parse_args().apagar


def main():
    load_dotenv()
    deve_apagar = ler_argumentos()
    tabela = ler_tabela()
    apagar = linhas_a_apagar(tabela)
    imprimir_resumo(tabela, apagar)

    caminho = caminho_do_backup()
    gravar_excel(tabela, apagar, caminho)
    conferir_excel(caminho, len(tabela))
    print(f"Backup: {caminho}")

    if not deve_apagar:
        print("Nada foi apagado. Rode de novo com --apagar para excluir.")
        return

    if apagar.empty:
        print("Nenhuma linha para apagar.")
        return

    quantidade = apagar_ids(apagar["id"].tolist())
    print(f"Exclusão concluída: {quantidade} linha(s).")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        try:
            main()
        except RuntimeError as erro:
            print(f"Falha: {erro}", file=sys.stderr)
            sys.exit(1)
