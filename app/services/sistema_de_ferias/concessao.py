# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import re
import unicodedata

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

# Modelo oficial da concessão. Fica em Z: para a equipe ajustar o texto sem passar por deploy,
# como os demais documentos do SEI gerados pelo Portal.
TEMPLATE_CONCESSAO_FERIAS = (
    r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei"
    r"\corpoTexto_Concessao-Ferias.html"
)

# Lei citada no documento, conforme o tipo do grupo de cargo (SGDP_CARGOS_GRUPOS.tipo). A coluna é
# texto livre vindo do RHNet, então a chave é um trecho já normalizado e a ordem importa: "contrato
# temporário" é testado antes de "efetivo" para um contrato não cair na regra do efetivo.
LEIS_POR_TIPO_DE_CARGO = (
    ("contrato temporario", 'art. 10, IV, alínea "c", da Lei n.º 20.918, de 21 de dezembro de 2020'),
    ("comiss", "art. 128, da Lei n.º 20.756, de 28 de janeiro de 2020"),
    ("efetivo", "art. 118, da Lei n.º 13.909, de 25 de setembro de 2001"),
)

# Campos da solicitação que o documento exige, com o nome usado na mensagem de erro.
CAMPOS_OBRIGATORIOS = (
    ("nome", "nome do servidor"),
    ("cpf", "CPF"),
    ("cargo", "cargo"),
    ("vinculo", "vínculo"),
    ("lotacao", "lotação"),
    ("dias", "quantidade de dias"),
    ("parcela", "parcela"),
    ("inicio_aquisitivo", "início do período aquisitivo"),
    ("fim_aquisitivo", "fim do período aquisitivo"),
    ("inicio_gozo", "início do usufruto"),
    ("fim_gozo", "fim do usufruto"),
)

# Sobra de placeholder é documento com buraco: o modelo pode ganhar um campo que o código ainda não
# preenche, e isso precisa parar a etapa em vez de chegar assinado no processo.
PLACEHOLDER_RESTANTE = re.compile(r"@[a-zA-Z_]+@")

class MontagemConcessaoFeriasError(Exception):
    """Erro ao montar o corpo do documento de concessão de férias."""

# =================================================================================================================================================================
# Auxiliares
# =================================================================================================================================================================

def _ler_template():
    """Lê o modelo da concessão em Z:, com erro acionável quando a rede não responde."""

    try:
        with open(TEMPLATE_CONCESSAO_FERIAS, encoding="utf-8") as arquivo:
            return arquivo.read()

    except FileNotFoundError as erro:
        raise MontagemConcessaoFeriasError(
            "Modelo da concessão não encontrado em Z:. Verifique o arquivo "
            "templates-sei\\corpoTexto_Concessao-Ferias.html."
        ) from erro

    except OSError as erro:
        raise MontagemConcessaoFeriasError(
            f"Não foi possível ler o modelo da concessão em Z:: {erro}"
        ) from erro

def _normalizar(texto):
    """Minúsculas e sem acento, para comparar com o texto livre que vem do RHNet."""

    decomposto = unicodedata.normalize("NFD", str(texto or "").strip())

    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()

def _lei_do_tipo_de_cargo(tipo_grupo_cargo):
    """Escolhe a lei citada no documento a partir do tipo do grupo de cargo do servidor."""

    tipo = _normalizar(tipo_grupo_cargo)

    for trecho, lei in LEIS_POR_TIPO_DE_CARGO:
        if trecho in tipo:
            return lei

    # Sem saber o tipo não dá para citar a lei, e citar a errada invalida a concessão.
    raise MontagemConcessaoFeriasError(
        f"Não foi possível identificar a lei aplicável: o grupo de cargo do servidor está como "
        f"\"{tipo_grupo_cargo or '—'}\". Corrija o cargo no RHNet e gere a concessão novamente."
    )

def _ordinal_da_parcela(parcela):
    """Texto da linha "Parcela" do documento: 1 vira "1ª parcela"."""

    numero = str(parcela or "").strip()

    if not numero.isdigit():
        raise MontagemConcessaoFeriasError(
            f"Parcela inválida no cadastro das férias: \"{parcela}\". Esperado o número da parcela."
        )

    return f"{int(numero)}ª parcela"

def _valores_da_solicitacao(solicitacao):
    """Valida os campos da parcela e devolve os valores já prontos para entrar no HTML."""

    faltando = [
        rotulo for campo, rotulo in CAMPOS_OBRIGATORIOS
        if solicitacao.get(campo) is None or not str(solicitacao.get(campo)).strip()
    ]

    if faltando:
        raise MontagemConcessaoFeriasError(
            f"Dados faltando para montar a concessão: {', '.join(faltando)}."
        )

    # As datas já chegam da API em dd/mm/aaaa e o CPF já vem mascarado.
    return {
        "cpf": solicitacao.get("cpf"),
        "nome_completo": solicitacao.get("nome"),
        "cargo": solicitacao.get("cargo"),
        "vinculo": solicitacao.get("vinculo"),
        "lotacao": solicitacao.get("lotacao"),
        "lei": _lei_do_tipo_de_cargo(solicitacao.get("tipo_grupo_cargo")),
        "quantia_dias": solicitacao.get("dias"),
        "inicio_aquisitivo": solicitacao.get("inicio_aquisitivo"),
        "fim_aquisitivo": solicitacao.get("fim_aquisitivo"),
        "status_parcela": _ordinal_da_parcela(solicitacao.get("parcela")),
        "inicio_usufruto": solicitacao.get("inicio_gozo"),
        "fim_usufruto": solicitacao.get("fim_gozo"),
    }

def _substituir_placeholders(modelo, valores):
    """Troca cada @placeholder@ do modelo pelo valor, escapado para não quebrar o HTML."""

    documento = modelo

    for chave, valor in valores.items():
        # quote=False porque todo valor entra como texto do documento, nunca dentro de atributo.
        documento = documento.replace(f"@{chave}@", html.escape(str(valor), quote=False))

    restantes = sorted(set(PLACEHOLDER_RESTANTE.findall(documento)))

    if restantes:
        raise MontagemConcessaoFeriasError(
            f"O modelo da concessão tem campos que o Portal não preenche: {', '.join(restantes)}."
        )

    return documento

# =================================================================================================================================================================
# Montagem do documento de concessão
# =================================================================================================================================================================

def montar_corpo_concessao_ferias(solicitacao):
    """
    Monta o corpo do documento de concessão de férias de uma parcela.

    Lê o modelo em Z:, escolhe a lei pelo tipo do grupo de cargo do servidor e preenche os dados da
    parcela. Qualquer inconsistência vira MontagemConcessaoFeriasError, que a esteira registra na
    tela sem avançar o status — assim nenhum documento incompleto entra no processo.

    Args:
        solicitacao (dict): a linha da esteira, como vem de listar_automacoes_service.

    Returns:
        str: HTML da seção "Corpo do Texto" do documento.
    """

    return _substituir_placeholders(_ler_template(), _valores_da_solicitacao(solicitacao))
