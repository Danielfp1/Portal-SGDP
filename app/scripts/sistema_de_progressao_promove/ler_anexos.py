# ==================================================================================================================== #
# Imports
# ==================================================================================================================== #

# Imports padrões
import json
import logging
import re
import sys
from pathlib import Path

# Imports de terceiros
import pandas as pd
import pdfplumber
import pytesseract


# ==================================================================================================================== #
# Configurações
# ==================================================================================================================== #

PASTA_DESTINO = Path(r"C:\Users\06343161171\Documents\IMPORTACAO_PROMOVE")
NOME_ARQUIVO_JSON = "dados_extraidos.json"
ARQUIVO_EXCEL = PASTA_DESTINO / "RESULTADO_ANEXOS_PROMOVE.xlsx"

pytesseract.pytesseract.tesseract_cmd = r"C:\Users\06343161171\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"

NUMERO = r"-?\d+(?:[.,]\d+)?"

# Modelo 1 (tela do simulador): cabeçalho "Próximo Nível Pontuação Pts Excedentes [Interstício ...]" e, na linha
# seguinte, "K 100.62 52.62 ...". O campo "Pontos Excedentes" da 1ª página é o valor de entrada do simulador,
# por isso a âncora é o cabeçalho completo.
PADRAO_RESULTADO_TABELA = re.compile(
    r"Pr[óo]ximo\s+N[íi]vel\s+Pontua[çc][ãa]o\s+Pts\.?\s+Excedentes[^\n]*\n\s*"
    rf"\S+\s+(?P<pontuacao>{NUMERO})\s+(?P<pontuacao_excedente>{NUMERO})",
    re.IGNORECASE,
)

# Modelo 2 (relatório): um campo por linha, "Pontuação Alcançada 63.55" e depois "Pontos Excedentes 15.55"
PADRAO_PONTUACAO_ALCANCADA = re.compile(rf"Pontua[çc][ãa]o\s+Alcan[çc]ada\s+(?P<pontuacao>{NUMERO})", re.IGNORECASE)
PADRAO_PONTOS_EXCEDENTES = re.compile(rf"Pontos\s+Excedentes\s+(?P<pontuacao_excedente>{NUMERO})", re.IGNORECASE)


# ==================================================================================================================== #
# Funções auxiliares
# ==================================================================================================================== #

def extrair_texto_pdf(arquivo: Path) -> str:
    """
    Extrai o texto de todas as páginas do PDF. Páginas sem camada de texto (PDF escaneado)
    passam por OCR com o Tesseract.
    """
    textos = []
    with pdfplumber.open(arquivo) as pdf:
        for pagina in pdf.pages:
            texto = (pagina.extract_text() or "").strip()
            if not texto:
                imagem = pagina.to_image(resolution=300).original
                texto = pytesseract.image_to_string(imagem, lang="por")
            textos.append(texto)
    return "\n".join(textos)


def extrair_pontuacao_anexo(texto: str) -> dict | None:
    """
    Extrai a pontuação e a pontuação excedente do bloco "Resultado" do simulador PROMOVE, nos dois modelos
    de PDF conhecidos. Retorna None se o texto não tiver esse bloco. Se houver mais de um, fica com o último.
    """
    def numero(valor: str) -> float:
        return float(valor.replace(",", "."))

    achados = list(PADRAO_RESULTADO_TABELA.finditer(texto))
    if achados:
        achado = achados[-1]
        return {"pontuacao": numero(achado["pontuacao"]), "pontuacao_excedente": numero(achado["pontuacao_excedente"])}

    achados = list(PADRAO_PONTUACAO_ALCANCADA.finditer(texto))
    if achados:
        # Os pontos excedentes do resultado vêm depois da pontuação alcançada
        excedentes = PADRAO_PONTOS_EXCEDENTES.search(texto, achados[-1].end())
        if excedentes:
            return {"pontuacao": numero(achados[-1]["pontuacao"]), "pontuacao_excedente": numero(excedentes["pontuacao_excedente"])}

    return None


def processar_pasta(pasta: Path, salvar: bool = True) -> dict:
    """
    Lê o(s) PDF(s) da pasta do processo, extrai a pontuação e a pontuação excedente e grava esses valores
    no dados_extraidos.json da mesma pasta. Havendo mais de um PDF com o resultado, fica com o último
    (ordem alfabética). Retorna a linha do relatório do processo.
    """
    linha = {"PROCESSO": pasta.name, "SERVIDOR": None, "CPF": None, "VÍNCULO": None, "NÍVEL ATUAL": None,
             "PRÓXIMO NÍVEL": None, "PONTUAÇÃO": None, "PTS EXCEDENTES": None, "ANEXO": None, "STATUS": None}

    arquivo_json = pasta / NOME_ARQUIVO_JSON
    if not arquivo_json.exists():
        linha["STATUS"] = f"Erro: {NOME_ARQUIVO_JSON} não encontrado."
        return linha

    dados = json.loads(arquivo_json.read_text(encoding="utf-8"))
    servidor = (dados.get("dados_pessoais") or {}).get("servidor") or {}
    linha.update({
        "SERVIDOR": servidor.get("nome_servidor"),
        "CPF": servidor.get("cpf_servidor"),
        "VÍNCULO": servidor.get("vinculo_servidor"),
        "NÍVEL ATUAL": dados.get("nivel_atual"),
        "PRÓXIMO NÍVEL": dados.get("proximo_nivel"),
    })

    pdfs = sorted(p for p in pasta.iterdir() if p.suffix.lower() == ".pdf")
    if not pdfs:
        linha["STATUS"] = "Erro: nenhum PDF na pasta."
        return linha

    pontuacao, anexo = None, None
    for pdf in pdfs:
        try:
            resultado = extrair_pontuacao_anexo(extrair_texto_pdf(pdf))
        except Exception as e:
            logging.warning(f"Processo {pasta.name}: não foi possível ler {pdf.name}: {e}")
            continue
        if resultado:
            pontuacao, anexo = resultado, pdf

    if not pontuacao:
        linha["STATUS"] = "Erro: pontuação não encontrada no(s) PDF(s)."
        return linha

    dados.update(pontuacao)
    if salvar:
        arquivo_json.write_text(json.dumps(dados, ensure_ascii=False, indent=4), encoding="utf-8")

    linha.update({
        "PONTUAÇÃO": pontuacao["pontuacao"],
        "PTS EXCEDENTES": pontuacao["pontuacao_excedente"],
        "ANEXO": anexo.name,
        "STATUS": "Sucesso",
    })
    return linha


# ==================================================================================================================== #
# Execução
# ==================================================================================================================== #

def ler_anexos(salvar: bool = True):
    """
    Percorre as pastas dos processos em PASTA_DESTINO, grava a pontuação e a pontuação excedente do anexo
    no dados_extraidos.json de cada uma e gera um Excel com o resultado por processo.
    """
    linhas = []
    for pasta in sorted(p for p in PASTA_DESTINO.iterdir() if p.is_dir()):
        try:
            linha = processar_pasta(pasta, salvar)
        except Exception as e:
            logging.exception(f"Processo {pasta.name}: erro ao processar a pasta")
            linha = {"PROCESSO": pasta.name, "STATUS": f"Erro: {e}"}
        logging.info(f"Processo {pasta.name}: {linha['STATUS']}")
        linhas.append(linha)

    df = pd.DataFrame(linhas)
    if salvar:
        df.to_excel(ARQUIVO_EXCEL, index=False)
        logging.info(f"Planilha salva em {ARQUIVO_EXCEL}")

    sucesso = (df["STATUS"] == "Sucesso").sum()
    logging.info(f"{sucesso} de {len(df)} processo(s) com pontuação extraída.")
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    logging.getLogger("pdfminer").setLevel(logging.ERROR)  # silencia os avisos "CropBox missing"

    # python ler_anexos.py --simular -> só mostra o resultado, sem alterar os JSONs nem gerar o Excel
    ler_anexos(salvar="--simular" not in sys.argv)
