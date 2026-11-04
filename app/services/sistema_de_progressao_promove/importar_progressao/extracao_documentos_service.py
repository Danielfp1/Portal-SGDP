# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import re
import unicodedata
from datetime import datetime

# Imports de terceiros
from bs4 import BeautifulSoup

# Imports locais
from ....forms.sistema_de_progressao_promove._campos_calcular_progressao_page import (
    AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS, ISSN, ISBN, EVENTOS_CIENTIFICOS, PATENTE_CULTIVAR, POS_DOUTORAL_NO_ORGAO,
)
from ..calcular_progressao.mapping_calculo_progressao import FAIXAS as FAIXAS_AGENTE_CONTRATACAO

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

NIVEIS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S")

# Tipo do acelerador (como gravado em Acelerador.tipo) -> (trecho normalizado do nome do documento, papéis em ordem de prioridade)
# Titulação Acadêmica e Atuações Únicas são validadas pela Comissão; o restante pela Chefia.
DOCUMENTOS_PRIORITARIOS = {
    "Titulação Acadêmica": ("TITULACAOACADEMICA", ("Comissao", "Chefia")),
    "Atuações Únicas": ("ATUACOESUNICAS", ("Comissao", "Chefia")),
    "Aperfeiçoamento": ("APERFEICOAMENTO", ("Chefia",)),
    "Mensais - Geral": ("ATUACOESMENSAISGERAL", ("Chefia",)),
    "Mensais - Contratos": ("CONTRATOSOUCONVENIOS", ("Chefia",)),
}

# Aceleradores cuja montagem a partir do formulário já está mapeada
TIPOS_MAPEADOS = ("Aperfeiçoamento", "Titulação Acadêmica", "Mensais - Geral", "Atuações Únicas", "Mensais - Contratos")

PAPEIS = {"SERVIDOR": "Servidor", "CHEFIA": "Chefia", "COMISSAO": "Comissao"}

TIPOS_APERFEICOAMENTO = (
    "Alinhamento", "Conferência", "Congresso", "Curso", "Encontro", "Exposição", "Fórum", "Mediação", "Oficina",
    "Palestra", "Roda de conversa", "Seminário", "Simpósio", "Treinamento", "Viagem de estudo", "Workshop",
)

# Faixas de FCS_GRATS (forms/_campos_calcular_progressao_page.py): (limite superior, descrição)
FAIXAS_FCS_GRATS = (
    (750.99, "até R$ 750,00"),
    (1200.99, "R$ 751,00 a R$ 1.200,00"),
    (1650.99, "R$ 1.201,00 a R$ 1.650,00"),
    (2250.99, "R$ 1.651,00 a R$ 2.250,00"),
    (float("inf"), "acima de R$ 2.250,00"),
)

# Atuações Únicas: grupo -> nome da lista no dados_documento
LISTAS_ATUACOES_UNICAS = {
    "publicacoes_issn": "publicacoes",
    "publicacoes_isbn": "publicacoes",
    "publicacoes_eventos": "publicacoes",
    "publicacoes_patente_cultivar": "publicacoes",
    "estagio_pos_doutoral": "atuacoes",
}

# Atuações Únicas: grupo -> {campo do item: chave da coluna no formulário}
CAMPOS_ATUACOES_UNICAS = {
    "publicacoes_issn": {"titulo": "titulo", "periodico": "periodico", "numero": "numero", "relacao": "relacao_atribuicoes"},
    "publicacoes_isbn": {"titulo": "titulo", "editora": "editora", "numero": "numero", "relacao": "relacao_atribuicoes"},
    "publicacoes_eventos": {"titulo": "titulo", "nome": "nome_evento", "relacao": "relacao_atribuicoes"},
    "publicacoes_patente_cultivar": {"descricao": "descricao", "orgao_registrador": "orgao_registrador", "registro": "registro", "relacao": "relacao_atribuicoes"},
    "estagio_pos_doutoral": {"titulo": "titulo", "descricao": "descricao", "edital": "edital"},
}

# Atuações Únicas: grupo -> (coluna com o tipo/abrangência, regras (trecho normalizado, faixa) na ordem de verificação)
# A faixa do estágio pós-doutoral é definida pela duração (faixa_pos_doutoral)
FAIXAS_ATUACOES_UNICAS = {
    "publicacoes_issn": ("tipo", (("NAOINDEXAD", ISSN[0]), ("INDEXAD", ISSN[1]))),
    "publicacoes_isbn": ("tipo", (("ORGANIZ", ISBN[0]), ("CAPITULO", ISBN[1]), ("LIVRO", ISBN[2]))),
    "publicacoes_eventos": ("abrangencia", (("INTERNACIONAL", EVENTOS_CIENTIFICOS[3]), ("NACIONAL", EVENTOS_CIENTIFICOS[2]), ("REGIONAL", EVENTOS_CIENTIFICOS[1]), ("ESTADUAL", EVENTOS_CIENTIFICOS[0]))),
    "publicacoes_patente_cultivar": ("tipo", (("PATENTE", PATENTE_CULTIVAR[0]), ("CULTIVAR", PATENTE_CULTIVAR[1]))),
}

# Atuações Únicas: grupo -> datas do item
DATAS_ATUACOES_UNICAS = {
    "publicacoes_issn": ("dt_publicacao",),
    "publicacoes_isbn": ("dt_publicacao",),
    "publicacoes_eventos": ("dt_aprovacao",),
    "publicacoes_patente_cultivar": ("dt_registro",),
    "estagio_pos_doutoral": ("dt_inicio", "dt_fim"),
}

# Níveis de complexidade/quantidade aceitos pela tela de controle (Mensais - Contratos)
NIVEIS_CONTRATOS = ("I", "II", "III")

MESES = {
    "JANEIRO": 1, "FEVEREIRO": 2, "MARCO": 3, "ABRIL": 4, "MAIO": 5, "JUNHO": 6,
    "JULHO": 7, "AGOSTO": 8, "SETEMBRO": 9, "OUTUBRO": 10, "NOVEMBRO": 11, "DEZEMBRO": 12,
}

# =================================================================================================================================================================
# Funções auxiliares - Identificação dos documentos
# =================================================================================================================================================================

def identificar_documento(nome: str) -> tuple:
    """
    Identifica o tipo de acelerador e o papel (Servidor, Chefia ou Comissao) pelo nome do documento na árvore do SEI
    (ex.: "PROMOVE - Titulação Acadêmica - Geral - Comissão"). Retorna (None, None) quando não reconhece.
    """
    partes = [normalizar(p) for p in (nome or "").split(" - ")]
    if len(partes) < 3 or partes[0] != "PROMOVE":
        return None, None
    papel = PAPEIS.get(partes[-1])
    texto = "".join(partes[1:-1])
    tipo = next((t for t, (trecho, _) in DOCUMENTOS_PRIORITARIOS.items() if trecho in texto), None)
    return (tipo, papel) if tipo and papel else (None, None)

# =================================================================================================================================================================
# Funções auxiliares - Leitura do HTML
# =================================================================================================================================================================

def normalizar(texto: str) -> str:
    """
    Remove acentos, espaços e pontuação e deixa o texto em maiúsculas, para comparar rótulos e cabeçalhos.
    """
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def normalizar_com_espacos(texto: str) -> str:
    """
    Igual a normalizar(), mas mantém os espaços entre as palavras.
    """
    return " ".join(normalizar(palavra) for palavra in (texto or "").split())


def limpar(texto: str) -> str:
    """
    Junta as quebras de linha de uma célula num texto corrido.
    """
    return re.sub(r"\s+", " ", (texto or "").replace("\xa0", " ")).strip()


def texto_celula(celula) -> str:
    """
    Retorna o texto de uma célula <td>/<th>, com uma linha por parágrafo.
    Caixas de seleção <input type="checkbox"> viram "( X )" ou "(   )", como no texto digitado no SEI.
    """
    for caixa in celula.find_all("input", attrs={"type": "checkbox"}):
        caixa.replace_with(" ( X ) " if caixa.has_attr("checked") else " (   ) ")
    for quebra in celula.find_all("br"):
        quebra.replace_with("\n")
    for bloco in celula.find_all(["p", "div", "li"]):
        bloco.append("\n")
    linhas = (re.sub(r"[ \t\r\f\v\xa0]+", " ", l).strip() for l in celula.get_text(" ").split("\n"))
    return "\n".join(l for l in linhas if l)


def ler_tabela(tabela) -> list:
    """
    Converte um <table> numa grade de células, expandindo colspan/rowspan.

    Cada célula é um dicionário {"texto", "x0", "x1", "links"}, em que x0/x1 são a primeira coluna e a coluna
    seguinte à última que a célula ocupa, e "links" são os id_documento dos links SEI (lnkSei<id>) da célula.
    As posições cobertas por uma célula mesclada ficam None.
    """
    grade = {}
    linhas_tr = [tr for tr in tabela.find_all("tr") if tr.find_parent("table") is tabela]
    for i, tr in enumerate(linhas_tr):
        j = 0
        for td in tr.find_all(["td", "th"], recursive=False):
            while (i, j) in grade:
                j += 1
            colspan = int(td.get("colspan") or 1) if str(td.get("colspan") or 1).isdigit() else 1
            rowspan = int(td.get("rowspan") or 1) if str(td.get("rowspan") or 1).isdigit() else 1
            links = [a["id"][len("lnkSei"):] for a in td.find_all("a", id=re.compile(r"^lnkSei\d+$"))]
            for di in range(max(rowspan, 1)):
                for dj in range(max(colspan, 1)):
                    grade[(i + di, j + dj)] = None
            grade[(i, j)] = {"texto": texto_celula(td), "x0": j, "x1": j + colspan, "links": links}
            j += colspan

    if not grade:
        return []
    total_linhas = len(linhas_tr)
    total_colunas = max(j for _, j in grade) + 1
    return [[grade.get((i, j)) for j in range(total_colunas)] for i in range(total_linhas)]


def ler_documento(html: str) -> dict:
    """
    Lê o HTML de um documento do SEI.
    Retorna {"tabelas": [grade, ...], "texto": texto corrido do documento}.
    """
    soup = BeautifulSoup(html or "", "lxml")
    texto = limpar(soup.get_text(" "))
    tabelas = [ler_tabela(tabela) for tabela in soup.find_all("table")]
    return {"tabelas": [t for t in tabelas if t], "texto": texto}


def extrair_data_assinatura(texto: str) -> str:
    """
    Busca a data da primeira assinatura eletrônica do documento. Retorna "" se o documento não estiver assinado.
    """
    achado = re.search(r"assinado eletronicamente por .+? em (\d{2}/\d{2}/\d{4})", texto)
    return converter_data(achado.group(1))[0] if achado else ""

# =================================================================================================================================================================
# Funções auxiliares - Conversão de valores
# =================================================================================================================================================================

def converter_data(texto: str) -> tuple:
    """
    Converte datas como "21/12/2021", "21/12/21" ou "29 de maio de 2024" para "AAAA-MM-DD".
    Retorna (data, ok); quando não reconhece, devolve o texto original e ok=False.
    """
    bruto = limpar(texto)
    achado = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", bruto)
    if achado:
        dia, mes, ano = (int(g) for g in achado.groups())
        ano = ano + 2000 if ano < 100 else ano
    else:
        achado = re.search(r"(\d{1,2})\s*DE\s*([A-Z]+)\s*DE\s*(\d{4})", normalizar_com_espacos(bruto))
        if not achado or achado.group(2) not in MESES:
            return bruto, False
        dia, mes, ano = int(achado.group(1)), MESES[achado.group(2)], int(achado.group(3))
    try:
        return datetime(ano, mes, dia).strftime("%Y-%m-%d"), True
    except ValueError:
        return bruto, False


def converter_numero(texto: str) -> float | None:
    """
    Converte cargas horárias e valores monetários ("3.180h", "25 horas", "1.202,66", "2383,33") para float.
    """
    achado = re.search(r"\d[\d.,]*", texto or "")
    if not achado:
        return None
    numero = achado.group().rstrip(".,")
    if "," in numero:
        inteiro, _, decimal = numero.rpartition(",")
        numero = inteiro.replace(".", "").replace(",", "") + "." + decimal
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", numero):
        numero = numero.replace(".", "")
    try:
        return float(numero)
    except ValueError:
        return None


def extrair_evento(texto: str) -> str:
    """
    Retorna o primeiro número de evento SEI (8 ou 9 dígitos) encontrado no texto.
    """
    achado = re.search(r"\d{8,9}", re.sub(r"\s", "", texto or ""))
    return achado.group() if achado else ""


def caixas_selecao(textos: list) -> list:
    """
    Lê as caixas de seleção "( X ) Rótulo" dos textos. Uma mesma célula pode ter várias caixas
    (ex.: "( X ) Validado (   ) Invalidado"). Retorna [(marcada, palavras normalizadas do rótulo)].
    """
    caixas = []
    for texto in textos:
        for marca, rotulo in re.findall(r"\(\s*([xX✓✔]?)\s*\)\s*([^()]*)", texto or ""):
            caixas.append((bool(marca), normalizar_com_espacos(rotulo).split()))
    return caixas

# =================================================================================================================================================================
# Funções auxiliares - Interpretação das tabelas
# =================================================================================================================================================================

def classificar_cabecalho(cabecalho: str) -> str | None:
    """
    Identifica o tipo de tabela pelo texto normalizado do cabeçalho.
    """
    if "JUSTIFICATIVA" in cabecalho or cabecalho == "ITEMPREENCHIMENTOPELACHEFIA":
        return "justificativas"
    if "ACAOEDUCACIONAL" in cabecalho:
        return "aperfeicoamentos"
    if "TIPODOTITULO" in cabecalho:
        return "titulacoes"
    if "SIMBOLOOUVALOR" in cabecalho:
        return "funcoes"
    # Contratos ou convênios: verificados antes de "OBJETO", que também aparece nos dois cabeçalhos
    if "NIVELDECOMPLEXIDADE" in cabecalho:
        return "gestor_fiscal"
    if "PROCESSOSEI" in cabecalho:
        return "agente_contratacao"
    if "ISSN" in cabecalho:
        return "publicacoes_issn"
    if "ISBN" in cabecalho:
        return "publicacoes_isbn"
    if "NOMEDOEVENTO" in cabecalho:
        return "publicacoes_eventos"
    if "ORGAOREGISTRADOR" in cabecalho:
        return "publicacoes_patente_cultivar"
    if "POSDOUTORAL" in cabecalho:
        return "estagio_pos_doutoral"
    if "OBJETO" in cabecalho:
        return "conselhos_comites"
    if "DESCRICAO" in cabecalho and "PORTARIA" in cabecalho:
        return "prioritarias"
    return None


def chave_coluna(rotulo: str) -> str:
    """
    Traduz o rótulo de uma coluna de cabeçalho para uma chave interna.
    """
    rotulo = normalizar(re.sub(r"\(\d+\)", "", rotulo))
    mapa = (
        ("ACAOEDUCACIONAL", "acao_educacional"), ("TIPODOTITULO", "tipo_titulo"), ("NOMEDOTITULO", "nome_titulo"),
        ("MODALIDADE", "modalidade"), ("CARGAHORARIA", "carga_horaria"), ("INSTITUICAO", "instituicao"),
        ("AREADOCONHECIMENTO", "area_conhecimento"), ("RELACAOCOMATRIBUICOES", "relacao_atribuicoes"),
        ("DATADECONCLUSAO", "dt_conclusao"), ("TITULOJAUTILIZADO", "usado"), ("COMPROVANTE", "comprovante"),
        ("FORMULARIODEORIGEM", "formulario_origem"), ("MANIFESTACAOPREVIA", "manifestacao_previa"),
        ("SIMBOLOOUVALOR", "simbolo_valor"), ("PORTARIA", "portaria"), ("DATADEINICIO", "dt_inicio"),
        ("DATADEFIM", "dt_fim"),
        # Atuações Únicas
        ("TITULODAOBRA", "titulo"), ("TITULODOESTAGIO", "titulo"), ("NOMEDOPERIODICO", "periodico"), ("EDITORA", "editora"),
        ("ISSN", "numero"), ("ISBN", "numero"), ("ABRANGENCIA", "abrangencia"), ("NOMEDOEVENTO", "nome_evento"),
        ("ORGAOREGISTRADOR", "orgao_registrador"), ("NUMERODOREGISTRO", "registro"), ("DATADAPUBLICACAO", "dt_publicacao"),
        ("DATADAAPROVACAO", "dt_aprovacao"), ("DATADOREGISTRO", "dt_registro"), ("EDITAL", "edital"), ("DURACAO", "duracao"),
        # Contratos ou convênios
        ("PROCESSOSEI", "processo"), ("PERIODONOMES", "periodo"), ("FAIXA", "faixa"), ("DESIGNADOCOM", "designado"),
        ("NIVELDECOMPLEXIDADE", "nivel_complexidade"), ("NIVELDEQUANTIDADE", "nivel_qtd"),
        ("OBJETO", "objeto"), ("DESCRICAO", "descricao"), ("VALIDACAO", "validacao"),
        ("JUSTIFICATIVA", "justificativa"), ("ITEM", "item"), ("TIPO", "tipo"),
    )
    for trecho, chave in mapa:
        if trecho in rotulo:
            return chave
    return rotulo.lower()


def eh_cabecalho(linha: list) -> bool:
    """
    Indica se a linha é o cabeçalho de uma tabela de itens (primeira célula "ITEM").
    """
    primeira = next((c for c in linha if c), None)
    return primeira is not None and normalizar(primeira["texto"]) == "ITEM"


def ler_blocos(tabelas: list) -> list:
    """
    Agrupa as linhas das tabelas do documento em blocos de itens ("aperfeicoamentos", "titulacoes", "funcoes",
    "conselhos_comites", "prioritarias" e "justificativas").

    Um bloco começa em cada linha de cabeçalho ("ITEM | ...") e vai até o próximo cabeçalho ou o fim da tabela.
    As colunas são mapeadas pela posição (coluna da grade) do cabeçalho.
    Cada linha do bloco é um dicionário {chave: [textos das células daquela coluna]}, mais "_links" com os
    id_documento dos links SEI de cada coluna.
    """
    blocos = []

    for linhas_tabela in tabelas:
        bloco_atual = None
        i = 0
        while i < len(linhas_tabela):
            linha = linhas_tabela[i]

            if eh_cabecalho(linha):
                # O cabeçalho pode ter a linha "PREENCHIMENTO PELO ..." antes e um subtítulo depois (justificativas da titulação)
                fim_cabecalho = i + 1
                if fim_cabecalho < len(linhas_tabela) and linhas_tabela[fim_cabecalho][0] is None:
                    fim_cabecalho += 1
                linhas_cabecalho = linhas_tabela[max(i - 1, 0):fim_cabecalho]
                texto_cabecalho = normalizar(re.sub(r"\(\d+\)", "", " ".join(c["texto"] for l in linhas_cabecalho for c in l if c)))
                tipo = classificar_cabecalho(texto_cabecalho)
                i = fim_cabecalho
                if tipo is None:
                    bloco_atual = None
                    continue

                colunas = []
                for celula in linha:
                    if celula is None:
                        continue
                    chave = chave_coluna(celula["texto"])
                    if tipo == "justificativas" and chave != "item":
                        # Na titulação há duas colunas de justificativa: a da chefia e a da CSEF
                        grupo = normalizar(" ".join(c["texto"] for l in linhas_cabecalho for c in l if c and c["x0"] <= celula["x0"] < c["x1"]))
                        chave = "justificativa_csef" if "CSEF" in grupo else "justificativa_chefia"
                    colunas.append((celula["x0"], celula["x1"], chave))

                bloco_atual = {"tipo": tipo, "colunas": colunas, "linhas": []}
                blocos.append(bloco_atual)
                continue

            i += 1
            celulas = [c for c in linha if c and c["texto"]]
            proxima_eh_cabecalho = i < len(linhas_tabela) and eh_cabecalho(linhas_tabela[i])
            if bloco_atual is None or proxima_eh_cabecalho or len(celulas) < 2:
                # Fora de bloco, título do próximo bloco ("PREENCHIMENTO PELA ...") ou linha de título/seção
                continue

            registro = {}
            links = {}
            for celula in celulas:
                centro = (celula["x0"] + celula["x1"]) / 2
                if re.fullmatch(r"(VALIDADO|INVALID[A-Z]*|FAVORAVEL|DESFAVORAVEL)+", normalizar(re.sub(r"\([^)]*\)", "", celula["texto"]))):
                    # Caixas de validação, mesmo quando a coluna ficou fora do cabeçalho
                    registro.setdefault("validacao", []).append(celula["texto"])
                    continue
                chave = next((c for x0, x1, c in bloco_atual["colunas"] if x0 <= centro < x1), None)
                if chave is None:
                    # Colunas sem rótulo à direita (ex.: "Invalidado") ficam ligadas ao último cabeçalho
                    chave = bloco_atual["colunas"][-1][2] if centro >= bloco_atual["colunas"][-1][1] else "desconhecida"
                registro.setdefault(chave, []).append(celula["texto"])
                links.setdefault(chave, []).extend(celula["links"])

            # Linha só com as caixas de validação/seleção vazias não é item preenchido
            conteudo = {k: v for k, v in registro.items() if k not in ("item", "validacao", "manifestacao_previa", "usado", "designado")}
            if conteudo and any(normalizar(t) for v in conteudo.values() for t in v):
                registro["_links"] = links
                bloco_atual["linhas"].append(registro)

    return blocos


def ler_dados_pessoais(tabelas: list) -> dict:
    """
    Lê os quadros "DADOS DO SERVIDOR" e "DADOS DA CHEFIA" do formulário.
    """
    rotulos_servidor = {
        "NOMECOMPLETO": "nome_servidor", "CPF": "cpf_servidor", "CARGOEFETIVO": "cargo_efetivo",
        "CODIGODOVINCULODOCARGOEFETIVO": "vinculo_servidor", "CLASSENIVELATUAL": "nivel_atual",
        "ORGAODEORIGEM": "orgao_origem", "ORGAODELOTACAO": "orgao_lotacao", "UNIDADEDELOTACAO": "unidade_lotacao",
        "TELEFONE": "telefone", "EMAIL": "e_mail", "POSSUIDIREITOAAPOSENTADORIAESPECIAL": "aposentadoria_especial",
    }
    rotulos_chefia = {"NOMECOMPLETO": "nome_chefia", "CPF": "cpf_chefia", "TELEFONE": "telefone", "EMAIL": "e_mail"}

    servidor, chefia = {}, {}
    secao = "servidor"
    for linhas_tabela in tabelas:
        for linha in linhas_tabela:
            celulas = [c for c in linha if c]
            textos = [normalizar(c["texto"]) for c in celulas]
            if any(t.startswith("DADOSDACHEFIA") for t in textos):
                secao = "chefia"
            elif any(t.startswith("PREENCHIMENTO") for t in textos):
                secao = None
            if secao is None or len(celulas) < 2:
                continue

            rotulo, valor = textos[-2], limpar(celulas[-1]["texto"])
            if secao == "servidor" and rotulo in rotulos_servidor:
                servidor.setdefault(rotulos_servidor[rotulo], valor)
            elif secao == "chefia" and rotulo in rotulos_chefia:
                chefia.setdefault(rotulos_chefia[rotulo], valor)
        if secao is None and servidor and chefia:
            break

    if "aposentadoria_especial" in servidor:
        possui = any(marcada and palavras[:1] == ["SIM"] for marcada, palavras in caixas_selecao([servidor["aposentadoria_especial"]]))
        servidor["aposentadoria_especial"] = "Possui direito" if possui else "Não possui direito"
    if servidor.get("nivel_atual"):
        servidor["nivel_atual"] = servidor["nivel_atual"].upper()
    if servidor.get("vinculo_servidor"):
        servidor["vinculo_efetivo"] = servidor["vinculo_servidor"]

    return {"servidor": servidor, "chefia": chefia}


def campos_comuns(indice: int) -> dict:
    """
    Campos herdados de anexos_servidor_chefia (forms/sistema_de_progressao_promove/insercao_manual_page.py).
    """
    return {
        "id": indice, "situacao": "Incluso", "pontuacao": 0.0,
        "anexo": "", "documento_formatado_anexo": "", "id_documento_anexo": "", "link_acesso_anexo": "",
        "anexo_sei_criado": "True", "dt_inclusao_sei_anexo": "", "dt_inclusao_sei": "",
        "form_origem_servidor": "", "link_acesso_origem_servidor": "", "id_origem_servidor": "", "dt_inclusao_sei_servidor": "",
        "validacao_chefia": "False", "justificativa_chefia": "", "id_origem_chefia": "", "form_origem_chefia": "",
        "link_acesso_origem_chefia": "", "dt_validacao_chefia": "", "dt_inclusao_sei_chefia": "",
    }


def ler_validacao(linha: dict, rotulo: str) -> str | None:
    """
    Procura a caixa de seleção cujo rótulo começa com o texto informado (ex.: "VALIDADO", "FAVORAVEL", "SIM") e
    retorna "True"/"False" conforme a marcação. Retorna None quando nenhuma das caixas da linha está marcada.
    """
    caixas = caixas_selecao([t for chave, v in linha.items() if chave != "_links" for t in v])
    if not any(marcada for marcada, _ in caixas):
        return None
    for marcada, palavras in caixas:
        if palavras and palavras[0].startswith(rotulo):
            return "True" if marcada else "False"
    return "False"


def texto_coluna(linha: dict, chave: str) -> str:
    """
    Retorna o texto (corrido) da coluna na linha.
    """
    return limpar(" ".join(linha.get(chave, [])))


def preencher_comuns(item: dict, linha: dict, contexto: dict, avisos: list, descricao: str) -> None:
    """
    Preenche os campos de comprovante, documentos de origem (servidor/chefia) e validação da chefia de um item.
    """
    item["documento_formatado_anexo"] = extrair_evento(texto_coluna(linha, "comprovante"))
    item["id_documento_anexo"] = next(iter(linha["_links"].get("comprovante", [])), "")
    origens = linha.get("formulario_origem", [])
    item["form_origem_servidor"] = contexto["evento_servidor"] or (extrair_evento(origens[0]) if origens else "")
    item["id_origem_servidor"] = contexto["id_servidor"]
    item["dt_inclusao_sei_servidor"] = contexto["dt_assinatura_servidor"]
    item["form_origem_chefia"] = contexto["evento_chefia"]
    item["id_origem_chefia"] = contexto["id_chefia"]
    item["dt_validacao_chefia"] = contexto["dt_assinatura_chefia"]
    item["dt_inclusao_sei_chefia"] = contexto["dt_assinatura_chefia"]
    if not item["documento_formatado_anexo"]:
        avisos.append(f"{descricao}: comprovante não encontrado.")


def preencher_csef(item: dict, linha: dict, contexto: dict, avisos: list, descricao: str) -> None:
    """
    Preenche os campos de validação da CSEF de um item (Titulação Acadêmica e Atuações Únicas).
    A validação só é lida quando o documento usado é o da Comissão.
    """
    validado = ler_validacao(linha, "VALIDADO") if contexto["papel"] == "Comissao" else None
    if contexto["papel"] == "Comissao" and validado is None:
        avisos.append(f"{descricao}: validação da CSEF não marcada.")
    item.update({
        "validacao_csef": validado or "False",
        "justificativa_csef": "",
        "form_origem_csef": contexto["evento_comissao"],
        "dt_validacao_csef": contexto["dt_assinatura_comissao"],
        "id_origem_csef": contexto["id_comissao"],
        "link_acesso_origem_csef": "",
        "dt_inclusao_csef": contexto["dt_assinatura_comissao"],
        "dt_inclusao_sei_csef": contexto["dt_assinatura_comissao"],
    })


def texto_marcado(texto: str) -> str:
    """
    Quando o texto tem caixas de seleção ("( X ) Livro completo (   ) Capítulo de livro"), retorna só os rótulos das
    caixas marcadas; sem caixas, retorna o próprio texto.
    """
    caixas = caixas_selecao([texto])
    if not caixas:
        return texto
    return " ".join(" ".join(palavras) for marcada, palavras in caixas if marcada)


def aplicar_data(item: dict, campo: str, texto: str, avisos: list, descricao: str, obrigatoria: bool = True) -> None:
    """
    Converte e grava uma data no item, registrando aviso se ela não puder ser interpretada.
    """
    data, ok = converter_data(texto)
    if not ok and (texto or obrigatoria):
        avisos.append(f"{descricao}: data '{texto}' em '{campo}' não reconhecida.")
        data = ""
    item[campo] = data

# =================================================================================================================================================================
# Funções auxiliares - Montagem dos aceleradores
# =================================================================================================================================================================

def associar_justificativas(itens: list, blocos: list, tipo_itens: str) -> None:
    """
    Associa as justificativas (tabela que vem logo depois dos itens) a cada item, pela ordem.
    O bloco de itens pode estar dividido em vários blocos; usa a tabela de justificativas após o último deles.
    """
    indices = [i for i, bloco in enumerate(blocos) if bloco["tipo"] == tipo_itens]
    if not indices or indices[-1] + 1 >= len(blocos) or blocos[indices[-1] + 1]["tipo"] != "justificativas":
        return
    for item, linha in zip(itens, blocos[indices[-1] + 1]["linhas"]):
        for chave in ("justificativa_chefia", "justificativa_csef"):
            if chave in linha:
                item[chave] = texto_coluna(linha, chave)


def montar_aperfeicoamentos(blocos: list, contexto: dict, avisos: list) -> dict:
    """
    Monta o dados_documento do acelerador "Aperfeiçoamento".
    """
    itens = []
    linhas = [l for b in blocos if b["tipo"] == "aperfeicoamentos" for l in b["linhas"]]
    for indice, linha in enumerate(linhas):
        descricao = f"Aperfeiçoamento item {indice + 1}"
        item = campos_comuns(indice)
        preencher_comuns(item, linha, contexto, avisos, descricao)

        item["acao_educacional"] = texto_coluna(linha, "acao_educacional")
        item["instituicao"] = texto_coluna(linha, "instituicao")

        tipo = texto_coluna(linha, "tipo")
        item["tipo_capacitacao"] = next((t for t in TIPOS_APERFEICOAMENTO if normalizar(tipo).startswith(normalizar(t))), tipo)
        if item["tipo_capacitacao"] not in TIPOS_APERFEICOAMENTO:
            avisos.append(f"{descricao}: tipo '{tipo}' não corresponde a nenhum tipo de capacitação.")

        modalidade = normalizar(texto_coluna(linha, "modalidade"))
        if "PRESENCIAL" in modalidade:
            item["modalidade"] = "Presencial"
        elif "HIBRID" in modalidade:
            item["modalidade"] = "Híbrido"
        elif "EAD" in modalidade or "DISTANCIA" in modalidade or modalidade.startswith(("EDUCA", "EA")):
            item["modalidade"] = "Educação à distância - EAD"
            if modalidade not in ("EAD", "EDUCACAOADISTANCIAEAD", "EDUCACAOADISTANCIA"):
                avisos.append(f"{descricao}: modalidade '{texto_coluna(linha, 'modalidade')}' interpretada como EAD.")
        else:
            item["modalidade"] = texto_coluna(linha, "modalidade")
            avisos.append(f"{descricao}: modalidade '{item['modalidade']}' não reconhecida.")

        item["carga_horaria"] = converter_numero(texto_coluna(linha, "carga_horaria"))
        if item["carga_horaria"] is None:
            avisos.append(f"{descricao}: carga horária '{texto_coluna(linha, 'carga_horaria')}' não reconhecida.")
        aplicar_data(item, "dt_conclusao", texto_coluna(linha, "dt_conclusao"), avisos, descricao)

        validacao = ler_validacao(linha, "VALIDADO")
        if validacao is None:
            avisos.append(f"{descricao}: validação da chefia não marcada.")
        item["validacao_chefia"] = validacao or "False"
        itens.append(item)

    associar_justificativas(itens, blocos, "aperfeicoamentos")
    return {"aperfeicoamentos": {"pontuacao_total": 0, "aperfeicoamentos": itens}} if itens else {}


def montar_titulacoes(blocos: list, contexto: dict, avisos: list) -> dict:
    """
    Monta o dados_documento do acelerador "Titulação Acadêmica".
    """
    itens = []
    linhas = [l for b in blocos if b["tipo"] == "titulacoes" for l in b["linhas"]]
    for indice, linha in enumerate(linhas):
        descricao = f"Titulação item {indice + 1}"
        item = campos_comuns(indice)
        preencher_comuns(item, linha, contexto, avisos, descricao)

        tipo = normalizar(texto_coluna(linha, "tipo_titulo"))
        if "DOUTOR" in tipo:
            item["tipo_titulacao"] = "Doutorado"
        elif "MESTR" in tipo:
            item["tipo_titulacao"] = "Mestrado"
        elif "POS" in tipo or "ESPECIALIZ" in tipo or "LATO" in tipo:
            item["tipo_titulacao"] = "Especialização lato sensu"
        elif "GRADUA" in tipo:
            item["tipo_titulacao"] = "Graduação de nível superior"
        else:
            item["tipo_titulacao"] = texto_coluna(linha, "tipo_titulo")
            avisos.append(f"{descricao}: tipo de titulação '{item['tipo_titulacao']}' não reconhecido.")

        item["nome_titulo"] = texto_coluna(linha, "nome_titulo")
        item["instituicao"] = texto_coluna(linha, "instituicao")
        item["area_conhecimento"] = texto_coluna(linha, "area_conhecimento")
        item["relacao_atribuicoes"] = texto_coluna(linha, "relacao_atribuicoes")
        item["carga_horaria"] = converter_numero(texto_coluna(linha, "carga_horaria"))
        if item["carga_horaria"] is None:
            avisos.append(f"{descricao}: carga horária '{texto_coluna(linha, 'carga_horaria')}' não reconhecida.")
        aplicar_data(item, "dt_conclusao", texto_coluna(linha, "dt_conclusao"), avisos, descricao)

        usado = ler_validacao(linha, "SIM")
        item["usado"] = "Utilizado previamente" if usado == "True" else "Não utilizado previamente"

        favoravel = ler_validacao(linha, "FAVORAVEL")
        if favoravel is None:
            avisos.append(f"{descricao}: manifestação prévia da chefia não marcada.")
        item["validacao_chefia"] = favoravel or "False"

        preencher_csef(item, linha, contexto, avisos, descricao)
        itens.append(item)

    associar_justificativas(itens, blocos, "titulacoes")
    return {"titulacoes_academicas": {"pontuacao_total": 0, "titulacoes": itens}} if itens else {}


def faixa_fcs_grats(valor: float | None) -> str:
    """
    Retorna a faixa de FCS_GRATS correspondente ao valor da função.
    """
    if valor is None:
        return ""
    return next(descricao for limite, descricao in FAIXAS_FCS_GRATS if valor <= limite)


def montar_mensais_geral(blocos: list, contexto: dict, avisos: list) -> dict:
    """
    Monta o dados_documento do acelerador "Mensais - Geral" (cargos em comissão, FCs/GRATs, função designada,
    conselhos/comitês e atuações prioritárias).
    """
    grupos = {"cargo_em_comissao": [], "fcs_grats": [], "funcao_designada": [], "conselhos_comites": [], "prioritarias": []}
    funcoes_em_ordem = [] # Itens da tabela de funções na ordem do formulário, para associar as justificativas

    def datas(item: dict, linha: dict, descricao: str) -> None:
        """Preenche as datas de início/fim e o indicador de período sem data fim."""
        aplicar_data(item, "dt_inicio", texto_coluna(linha, "dt_inicio"), avisos, descricao)
        dt_fim = texto_coluna(linha, "dt_fim")
        aplicar_data(item, "dt_fim", dt_fim, avisos, descricao, obrigatoria=False)
        item["sem_dt_fim"] = "Marcado Sem Data Fim" if not item["dt_fim"] else ""
        item["dt_inicio_considerada"] = ""
        if not item["dt_fim"] and dt_fim:
            avisos.append(f"{descricao}: data fim '{dt_fim}' tratada como sem data fim.")

    for linha in (l for b in blocos if b["tipo"] == "funcoes" for l in b["linhas"]):
        tipo = normalizar(texto_coluna(linha, "tipo"))
        simbolo_valor = texto_coluna(linha, "simbolo_valor")
        if "DESIGNAD" in tipo:
            grupo = "funcao_designada"
        elif "CARGO" in tipo or tipo.startswith(("DAI", "DAS")):
            grupo = "cargo_em_comissao"
        else:
            grupo = "fcs_grats"

        indice = len(grupos[grupo])
        descricao = f"Mensais ({grupo}) item {indice + 1}"
        item = campos_comuns(indice)
        preencher_comuns(item, linha, contexto, avisos, descricao)
        item["portaria"] = texto_coluna(linha, "portaria")
        datas(item, linha, descricao)

        if grupo == "cargo_em_comissao":
            item["simbolo"] = simbolo_valor
        elif grupo == "funcao_designada":
            item["selecione"] = "Houve exercício"
            item["valor"] = simbolo_valor
        else:
            item["tipo"] = "Função Gratificada" if "GRATIFIC" in tipo else "Função Comissionada"
            if not ("COMISSIONAD" in tipo or "GRATIFIC" in tipo or tipo.startswith("FC")):
                avisos.append(f"{descricao}: tipo '{texto_coluna(linha, 'tipo')}' interpretado como {item['tipo']}.")
            item["simbolo"] = simbolo_valor
            valor = converter_numero(simbolo_valor) if re.search(r"\d", simbolo_valor) else None
            item["valor"] = faixa_fcs_grats(valor)
            if not item["valor"]:
                avisos.append(f"{descricao}: valor da função '{simbolo_valor}' não é numérico; faixa não definida.")
            elif simbolo_valor.count(",") > 1 or simbolo_valor.count(".") > 1:
                avisos.append(f"{descricao}: valor '{simbolo_valor}' com formatação irregular, interpretado como {valor}.")

        validacao = ler_validacao(linha, "VALIDADO")
        if validacao is None:
            avisos.append(f"{descricao}: validação da chefia não marcada.")
        item["validacao_chefia"] = validacao or "False"
        grupos[grupo].append(item)
        funcoes_em_ordem.append(item)

    tipos_conselho = (("CONSELHO", "Conselho"), ("COMITE", "Comitê"), ("CAMARA", "Câmara técnica"), ("GRUPO", "Grupo de Trabalho"), ("COMISSAO", "Comissão"))
    for chave_bloco in ("conselhos_comites", "prioritarias"):
        for linha in (l for b in blocos if b["tipo"] == chave_bloco for l in b["linhas"]):
            indice = len(grupos[chave_bloco])
            descricao = f"Mensais ({chave_bloco}) item {indice + 1}"
            item = campos_comuns(indice)
            preencher_comuns(item, linha, contexto, avisos, descricao)
            item["selecione"] = "Houve exercício"
            item["portaria"] = texto_coluna(linha, "portaria")
            datas(item, linha, descricao)
            if chave_bloco == "conselhos_comites":
                tipo = normalizar(texto_coluna(linha, "tipo"))
                item["tipo"] = next((nome for trecho, nome in tipos_conselho if trecho in tipo), texto_coluna(linha, "tipo"))
                if item["tipo"] not in [nome for _, nome in tipos_conselho]:
                    avisos.append(f"{descricao}: tipo '{item['tipo']}' não reconhecido.")
                item["objeto"] = texto_coluna(linha, "objeto")
            else:
                item["descricao"] = texto_coluna(linha, "descricao")
            validacao = ler_validacao(linha, "VALIDADO")
            if validacao is None:
                avisos.append(f"{descricao}: validação da chefia não marcada.")
            item["validacao_chefia"] = validacao or "False"
            grupos[chave_bloco].append(item)

    associar_justificativas(funcoes_em_ordem, blocos, "funcoes")
    associar_justificativas(grupos["conselhos_comites"], blocos, "conselhos_comites")
    associar_justificativas(grupos["prioritarias"], blocos, "prioritarias")

    nomes_lista = {"cargo_em_comissao": "cargos_em_comissao", "fcs_grats": "fcs_grats", "funcao_designada": "funcoes_designada", "prioritarias": "atuacoes", "conselhos_comites": "atuacoes"}
    return {grupo: {"pontuacao_total": 0, nomes_lista[grupo]: itens} for grupo, itens in grupos.items() if itens}


def faixa_pos_doutoral(meses: int | None) -> str:
    """
    Retorna a faixa do estágio pós-doutoral correspondente à duração em meses. Menos de 6 meses não tem faixa.
    """
    if meses is None or meses < 6:
        return ""
    if meses == 6:
        return POS_DOUTORAL_NO_ORGAO[0]
    if meses <= 12:
        return POS_DOUTORAL_NO_ORGAO[1]
    if meses <= 24:
        return POS_DOUTORAL_NO_ORGAO[2]
    if meses < 48:
        return POS_DOUTORAL_NO_ORGAO[3]
    return POS_DOUTORAL_NO_ORGAO[4]


def montar_atuacoes_unicas(blocos: list, contexto: dict, avisos: list) -> dict:
    """
    Monta o dados_documento do acelerador "Atuações Únicas" (publicações com ISSN, com ISBN e em eventos científicos,
    registros de patente/cultivar e estágio pós-doutoral).
    """
    dados = {}
    for grupo, nome_lista in LISTAS_ATUACOES_UNICAS.items():
        itens = []
        for linha in (l for b in blocos if b["tipo"] == grupo for l in b["linhas"]):
            indice = len(itens)
            descricao = f"Atuações Únicas ({grupo}) item {indice + 1}"
            item = campos_comuns(indice)
            preencher_comuns(item, linha, contexto, avisos, descricao)

            for campo, chave in CAMPOS_ATUACOES_UNICAS[grupo].items():
                item[campo] = texto_coluna(linha, chave)
            for campo in DATAS_ATUACOES_UNICAS[grupo]:
                aplicar_data(item, campo, texto_coluna(linha, campo), avisos, descricao)

            if grupo == "estagio_pos_doutoral":
                item["carga_horaria"] = converter_numero(texto_coluna(linha, "carga_horaria"))
                if item["carga_horaria"] is None:
                    avisos.append(f"{descricao}: carga horária '{texto_coluna(linha, 'carga_horaria')}' não reconhecida.")
                duracao = converter_numero(texto_coluna(linha, "duracao"))
                if duracao is None and item["dt_inicio"] and item["dt_fim"]:
                    inicio, fim = (datetime.strptime(item[campo], "%Y-%m-%d") for campo in ("dt_inicio", "dt_fim"))
                    duracao = (fim.year - inicio.year) * 12 + fim.month - inicio.month
                    avisos.append(f"{descricao}: duração não informada; calculada pelas datas ({duracao} meses).")
                item["duracao"] = int(duracao) if duracao is not None else None
                item["faixa"] = faixa_pos_doutoral(item["duracao"])
                if not item["faixa"]:
                    avisos.append(f"{descricao}: duração '{texto_coluna(linha, 'duracao')}' não corresponde a nenhuma faixa (mínimo de 6 meses).")
            else:
                coluna, regras = FAIXAS_ATUACOES_UNICAS[grupo]
                tipo = normalizar(texto_marcado(texto_coluna(linha, coluna)))
                item["faixa"] = next((faixa for trecho, faixa in regras if trecho in tipo), "")
                if not item["faixa"]:
                    avisos.append(f"{descricao}: tipo '{texto_coluna(linha, coluna)}' não corresponde a nenhuma faixa.")

            # Caixas da chefia (Favorável/Desfavorável) e da CSEF (Validado/Invalidado) lidas separadamente, para a marcação
            # de uma não ser tomada como resposta da outra (nem as caixas do tipo/abrangência)
            validacoes = linha.get("validacao", [])
            caixas_chefia = {"validacao": [t for t in validacoes if "FAVORAVEL" in normalizar(t)]}
            caixas_csef = {"validacao": [t for t in validacoes if "FAVORAVEL" not in normalizar(t)]}
            favoravel = ler_validacao(caixas_chefia, "FAVORAVEL")
            if favoravel is None:
                avisos.append(f"{descricao}: manifestação prévia da chefia não marcada.")
            item["validacao_chefia"] = favoravel or "False"
            preencher_csef(item, caixas_csef, contexto, avisos, descricao)
            itens.append(item)

        associar_justificativas(itens, blocos, grupo)
        if itens:
            dados[grupo] = {"pontuacao_total": 0, nome_lista: itens}

    return dados


def montar_mensais_contratos(blocos: list, contexto: dict, avisos: list) -> dict:
    """
    Monta o dados_documento do acelerador "Mensais - Contratos" (agente de contratação e gestor ou fiscal de contratos
    ou convênios).

    No formulário cada linha é um processo, e as colunas mescladas (faixa, nível de quantidade e designação com
    FCRG/GRG) agrupam os processos de uma mesma atuação: uma nova atuação começa na linha em que essas colunas aparecem.
    Os campos de anexo e de validação da chefia ficam em cada processo (processos_atuados), e não na atuação.
    """
    dados = {}

    def nivel(texto: str, descricao: str, campo: str) -> str:
        """Lê o nível de complexidade/quantidade (I, II ou III); fora desse formato mantém o texto e avisa."""
        valor = re.sub(r"^NIVEL", "", normalizar(texto))
        if valor in NIVEIS_CONTRATOS:
            return valor
        avisos.append(f"{descricao}: {campo} '{limpar(texto)}' não está no formato {'/'.join(NIVEIS_CONTRATOS)}; mantido como no formulário.")
        return limpar(texto)

    for grupo in ("agente_contratacao", "gestor_fiscal"):
        atuacoes = []
        periodos = [] # Períodos informados em cada linha, por atuação
        processos_em_ordem = [] # As justificativas são uma linha por processo, na ordem do formulário

        for linha in (l for b in blocos if b["tipo"] == grupo for l in b["linhas"]):
            if not atuacoes or any(chave in linha for chave in ("designado", "faixa", "nivel_qtd")):
                descricao = f"Mensais - Contratos ({grupo}) atuação {len(atuacoes) + 1}"
                caixas_designado = caixas_selecao(linha.get("designado", []))
                if not any(marcada for marcada, _ in caixas_designado):
                    avisos.append(f"{descricao}: designação com FCRG/GRG da REDECON não marcada; considerada como 'Não'.")
                origens = linha.get("formulario_origem", [])
                atuacao = {
                    "id": len(atuacoes), "situacao": "Incluso", "pontuacao": 0.0, "dt_inicio": "", "dt_fim": "",
                    "designado": "checked" if any(marcada and palavras[:1] == ["SIM"] for marcada, palavras in caixas_designado) else "",
                    "periodo": None,
                    "faixa": normalizar(texto_coluna(linha, "faixa")),
                    "form_origem_servidor": contexto["evento_servidor"] or (extrair_evento(origens[0]) if origens else ""),
                    "link_acesso_origem_servidor": "",
                    "id_origem_servidor": contexto["id_servidor"],
                    "dt_inclusao_sei_servidor": contexto["dt_assinatura_servidor"],
                    "form_origem_chefia": contexto["evento_chefia"],
                    "id_origem_chefia": contexto["id_chefia"],
                    "link_acesso_origem_chefia": "",
                    "dt_inclusao_sei_chefia": contexto["dt_assinatura_chefia"],
                }
                if grupo == "gestor_fiscal":
                    atuacao["nivel_qtd"] = nivel(texto_coluna(linha, "nivel_qtd"), descricao, "nível de quantidade")
                atuacao["processos_atuados"] = []
                atuacoes.append(atuacao)
                periodos.append([])

            atuacao = atuacoes[-1]
            descricao = f"Mensais - Contratos ({grupo}) processo {len(processos_em_ordem) + 1}"
            periodo = converter_numero(texto_coluna(linha, "periodo"))
            if periodo is not None:
                periodos[-1].append(int(periodo))

            processo = {
                "id": len(atuacao["processos_atuados"]),
                "processo": texto_coluna(linha, "processo"),
                "objeto": texto_coluna(linha, "objeto"),
                "portaria": texto_coluna(linha, "portaria"),
                "anexo": "",
                "documento_formatado_anexo": extrair_evento(texto_coluna(linha, "comprovante")),
                "id_documento_anexo": next(iter(linha["_links"].get("comprovante", [])), ""),
                "link_acesso_anexo": "",
                "anexo_sei_criado": "True",
                "dt_inclusao_sei_anexo": "",
                "justificativa_chefia": "",
                "dt_validacao_chefia": contexto["dt_assinatura_chefia"],
            }
            if grupo == "gestor_fiscal":
                processo["nivel_complexidade"] = nivel(texto_coluna(linha, "nivel_complexidade"), descricao, "nível de complexidade")
            if not processo["documento_formatado_anexo"]:
                avisos.append(f"{descricao}: comprovante não encontrado.")

            # Só as caixas de validação, para as caixas da designação com FCRG/GRG não interferirem
            validacao = ler_validacao({"validacao": linha.get("validacao", [])}, "VALIDADO")
            if validacao is None:
                avisos.append(f"{descricao}: validação da chefia não marcada.")
            processo["validacao_chefia"] = validacao or "False"
            atuacao["processos_atuados"].append(processo)
            processos_em_ordem.append(processo)

        for atuacao, periodos_atuacao in zip(atuacoes, periodos):
            descricao = f"Mensais - Contratos ({grupo}) atuação {atuacao['id'] + 1}"
            if periodos_atuacao:
                atuacao["periodo"] = periodos_atuacao[0]
                if len(set(periodos_atuacao)) > 1:
                    avisos.append(f"{descricao}: períodos no mês diferentes entre os processos ({', '.join(map(str, periodos_atuacao))}); considerado {periodos_atuacao[0]}.")
            else:
                avisos.append(f"{descricao}: período no mês não informado.")

            if grupo == "agente_contratacao":
                # A faixa do agente de contratação depende da quantidade de processos (mesma regra do cálculo)
                atuacao["qt_processos"] = len(atuacao["processos_atuados"])
                esperada = FAIXAS_AGENTE_CONTRATACAO.get(atuacao["qt_processos"], "I")
                if not atuacao["faixa"]:
                    atuacao["faixa"] = esperada
                    avisos.append(f"{descricao}: faixa não informada; definida como {esperada} pela quantidade de processos ({atuacao['qt_processos']}).")
                elif atuacao["faixa"] != esperada:
                    avisos.append(f"{descricao}: faixa {atuacao['faixa']} diferente da esperada para {atuacao['qt_processos']} processo(s) ({esperada}).")
            if atuacao["faixa"] not in AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS:
                avisos.append(f"{descricao}: faixa '{atuacao['faixa']}' não reconhecida.")

        associar_justificativas(processos_em_ordem, blocos, grupo)
        if atuacoes:
            avisos.append(f"{grupo}: o período de atuação (datas de início e fim) não consta no formulário; preencha manualmente.")
            dados[grupo] = {"pontuacao_total": 0, "atuacoes": atuacoes}

    return dados

# =================================================================================================================================================================
# Extração
# =================================================================================================================================================================

def extrair_dados_documentos_service(documentos: list) -> dict:
    """
    Extrai os dados de uma solicitação a partir dos documentos PROMOVE escolhidos.

    Cada documento é um dicionário {"evento", "id_documento", "tipo", "papel", "html"}, com no máximo um documento por
    tipo de acelerador e papel. Para montar cada acelerador é usado o documento de maior relevância (Comissão para
    Titulação Acadêmica e Atuações Únicas; Chefia para os demais).

    Retorna {"dados_pessoais", "nivel_atual", "proximo_nivel", "aceleradores", "avisos"}, em que cada acelerador tem o
    formato gravado pela inserção manual ("tipo", "dados_documento", eventos e datas de assinatura de cada papel).
    """
    avisos = []
    resultado = {"dados_pessoais": {}, "nivel_atual": "", "proximo_nivel": "", "aceleradores": [], "avisos": avisos}

    # Lê cada documento uma única vez e agrupa por tipo de acelerador e papel
    por_tipo = {}
    for documento in documentos:
        lido = ler_documento(documento["html"])
        documento = {**documento, **lido, "dt_assinatura": extrair_data_assinatura(lido["texto"])}
        por_tipo.setdefault(documento["tipo"], {})[documento["papel"]] = documento

    for tipo, (_, prioridade) in DOCUMENTOS_PRIORITARIOS.items():
        disponiveis = por_tipo.get(tipo, {})
        if not disponiveis:
            continue
        papel = next((p for p in prioridade if p in disponiveis), None)
        if papel is None:
            avisos.append(f"{tipo}: documento de {' / '.join(prioridade)} não selecionado (há apenas {', '.join(disponiveis)}); acelerador não importado.")
            continue
        if "Servidor" not in disponiveis:
            avisos.append(f"{tipo}: documento do servidor não selecionado; dados de origem do servidor ficarão em branco.")

        def campo(papel_doc: str, chave: str) -> str:
            """Valor de um campo do documento do papel informado, ou "" se ele não foi selecionado."""
            return disponiveis.get(papel_doc, {}).get(chave, "") or ""

        documento = disponiveis[papel]
        avisos_tipo = []
        try:
            contexto = {
                "papel": papel,
                "evento_servidor": campo("Servidor", "evento"),
                "evento_chefia": campo("Chefia", "evento"),
                "evento_comissao": campo("Comissao", "evento"),
                "id_servidor": campo("Servidor", "id_documento"),
                "id_chefia": campo("Chefia", "id_documento"),
                "id_comissao": campo("Comissao", "id_documento"),
                "dt_assinatura_servidor": campo("Servidor", "dt_assinatura"),
                "dt_assinatura_chefia": campo("Chefia", "dt_assinatura"),
                "dt_assinatura_comissao": campo("Comissao", "dt_assinatura"),
            }
            for papel_doc, rotulo in (("Servidor", "servidor"), ("Chefia", "chefia"), ("Comissao", "comissão")):
                if papel_doc in disponiveis and not disponiveis[papel_doc]["dt_assinatura"]:
                    avisos_tipo.append(f"documento do(a) {rotulo} sem assinatura eletrônica.")

            if not resultado["dados_pessoais"].get("servidor"):
                resultado["dados_pessoais"] = ler_dados_pessoais(documento["tabelas"])

            blocos = ler_blocos(documento["tabelas"])
            match tipo:
                case "Aperfeiçoamento":
                    dados_documento = montar_aperfeicoamentos(blocos, contexto, avisos_tipo)
                case "Titulação Acadêmica":
                    dados_documento = montar_titulacoes(blocos, contexto, avisos_tipo)
                case "Mensais - Geral":
                    dados_documento = montar_mensais_geral(blocos, contexto, avisos_tipo)
                case "Atuações Únicas":
                    dados_documento = montar_atuacoes_unicas(blocos, contexto, avisos_tipo)
                case "Mensais - Contratos":
                    dados_documento = montar_mensais_contratos(blocos, contexto, avisos_tipo)
                case _:
                    dados_documento = {}
                    avisos_tipo.append("layout do formulário ainda não mapeado; acelerador não importado, preencha manualmente.")

            if not dados_documento and tipo in TIPOS_MAPEADOS:
                avisos_tipo.append("nenhum item preenchido encontrado no formulário.")
            resultado["aceleradores"].append({
                "tipo": tipo,
                "dados_documento": dados_documento,
                "evento_servidor": contexto["evento_servidor"],
                "evento_chefia": contexto["evento_chefia"],
                "evento_comissao": contexto["evento_comissao"],
                "assinatura_servidor": contexto["dt_assinatura_servidor"],
                "assinatura_chefia": contexto["dt_assinatura_chefia"],
                "assinatura_comissao": contexto["dt_assinatura_comissao"],
            })
        except Exception as e:
            logging.exception(f"Não foi possível extrair o documento {documento['evento']}")
            avisos_tipo.append(f"erro ao ler o documento {documento['evento']}: {e}")

        avisos.extend(f"{tipo}: {aviso}" for aviso in avisos_tipo)

    nivel = resultado["dados_pessoais"].get("servidor", {}).get("nivel_atual", "")
    if nivel in NIVEIS[:-1]:
        resultado["nivel_atual"] = nivel
        resultado["proximo_nivel"] = NIVEIS[NIVEIS.index(nivel) + 1]
    else:
        avisos.append(f"Nível atual '{nivel}' inválido ou já no último nível.")

    return resultado
