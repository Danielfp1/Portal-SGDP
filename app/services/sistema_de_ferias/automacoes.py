# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import logging
import os
import re
import traceback
from datetime import datetime

# Imports de terceiros
from markupsafe import Markup
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, Side

# Imports locais
from app.services.sistema_de_ferias.sistema_de_ferias import (
    editar_ferias_service,
    listar_automacoes_service,
    salvar_automacao_service,
)
from app.utils.exceptions import ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.rhnet_utils import acessar_rhnet, lancar_gozo_ferias
from app.utils.sei_API_utils import (
    requisicao_atribuir_processo,
    requisicao_cancelar_disponibilizacao_bloco,
    requisicao_cancelar_documento,
    requisicao_concluir_processo,
    requisicao_consultar_bloco,
    requisicao_consultar_documento,
    requisicao_consultar_processo,
    requisicao_disponibilizar_bloco,
    requisicao_enviar_processo,
    requisicao_excluir_documento,
    requisicao_incluir_despacho,
    requisicao_incluir_documento_bloco,
    requisicao_incluir_documento_generico_sei,
    requisicao_reabrir_processo,
    requisicao_retirar_documento_bloco,
)
from app.utils.selenium_utils import iniciar_chrome

# =================================================================================================================================================================
# Auxiliares gerais
# =================================================================================================================================================================

def _dados_do_sei(response, acao):
    """
    Valida a resposta da API do SEI, ou o JSON já lido (o do atribuir vem assim), e devolve o `data`. Na falha, a mensagem
    diz a ação e o motivo do SEI.
    """

    if isinstance(response, dict):
        resposta = response

    else:
        try:
            resposta = response.json() if response.content else {}

        except ValueError as erro:
            # Página de erro em HTML (rota fora do ar, proxy) no lugar do JSON da API.
            raise RuntimeError(f"A API do SEI não respondeu à {acao} (erro {response.status_code}).") from erro

    if str(resposta.get("status", "")).lower() not in ("success", "sucesso"):
        # O motivo do SEI fica no fim do `traceback`, na linha da falha do zeep, que pode ocupar mais de uma linha; sem ela,
        # na última linha. A `message` da sei_api é genérica e às vezes de outra operação: só vale quando não há motivo.
        linhas = [linha.strip() for linha in str(resposta.get("traceback") or "").splitlines() if linha.strip()]
        falha = next((indice for indice in range(len(linhas) - 1, -1, -1) if "Fault:" in linhas[indice]), None)

        if falha is not None:
            motivo = " ".join(linhas[falha:]).split("Fault:", 1)[1].strip()
        else:
            motivo = linhas[-1] if linhas else ""

        raise RuntimeError(f"Falha na {acao}: {motivo or resposta.get('message') or resposta.get('msg') or 'sem resposta do SEI'}")

    return resposta.get("data") or {}

def rotulo_da_etapa(status):
    """Texto do status da esteira como a tela mostra, no badge de cada linha."""

    if status == "aguardando_concessao":
        return "aguardando concessão"

    elif status == "aguardando_assinatura_concessao":
        return "aguardando assinatura concessão"

    elif status == "aguardando_despacho":
        return "aguardando despacho"

    elif status == "aguardando_assinatura_despacho":
        return "aguardando assinatura despacho"

    elif status == "aguardando_atribuicao":
        return "aguardando atribuição"

    elif status == "aguardando_sead":
        return "aguardando SEAD"

    elif status == "aguardando_encaminhamento_e_rhnet":
        return "aguardando encaminhamento e RHNet"

    elif status == "aguardando_encaminhamento":
        return "aguardando encaminhamento"

    elif status == "aguardando_rhnet":
        return "aguardando RHNet"

    elif status == "concluido":
        return "concluído"

    return status

def documento_da_etapa(campo):
    """Nome, artigo, bloco de assinatura e assinaturas mínimas do documento da etapa ("concessao" ou "despacho")."""

    # Cada documento tem o seu bloco, gerado pela SUFOP. A concessão passa pelas unidades superiores, e o despacho só pela
    # Gerente de Folha. O artigo concorda as mensagens ("gerada a concessão", "gerado o despacho").
    if campo == "concessao":
        return {"nome": "concessão", "artigo": "a", "bloco": 1927078, "minimo": 2}

    return {"nome": "despacho", "artigo": "o", "bloco": 1544038, "minimo": 1}

def _retirar_do_bloco(id_bloco, documentos):
    """
    Retira os documentos do bloco e devolve ({documento: motivo} das retiradas que falharam, aviso do bloco que não voltou a
    ser disponibilizado). Levanta erro quando nada chegou a ser retirado.
    """

    # O SEI não deixa retirar documento de bloco disponibilizado: a disponibilização é cancelada antes e, terminada a
    # retirada, o bloco volta a ser disponibilizado se ainda tiver documento esperando assinatura.

    disponibilizado = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco), "consulta do bloco").get("Estado") == "D"

    if disponibilizado:
        _dados_do_sei(requisicao_cancelar_disponibilizacao_bloco("06630", id_bloco), "operação de cancelar a disponibilização")

    falhas = {}

    for documento in documentos:
        try:
            _dados_do_sei(requisicao_retirar_documento_bloco("06630", id_bloco, documento), "retirada do bloco")

        except Exception as e:
            logging.warning(f"Documento {documento} não saiu do bloco {id_bloco}: {e}")
            falhas[documento] = str(e)

    if not disponibilizado:
        return falhas, None

    # Bloco aberto que devia estar disponibilizado deixa as unidades superiores sem os documentos: o aviso diz isso.
    try:
        restantes = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco").get("Protocolos") or []
        minimo = documento_da_etapa("concessao" if int(id_bloco) == 1927078 else "despacho")["minimo"]

        if any(len(protocolo.get("Assinaturas") or []) < minimo for protocolo in restantes):
            _dados_do_sei(requisicao_disponibilizar_bloco("06630", id_bloco), "disponibilização do bloco")

    except Exception as e:
        logging.error(f"O bloco {id_bloco} não foi disponibilizado de novo depois da retirada: {e}\n{traceback.format_exc()}")
        return falhas, f"O bloco {id_bloco} ficou aberto: disponibilize de novo pelo \"Ver bloco\". {e}"

    return falhas, None

def _tirar_dos_blocos_da_esteira(documento, blocos_do_documento, bloco_gravado=None):
    """
    Retira o documento dos blocos da esteira em que ele ainda está (`blocos_do_documento` é o "Blocos" da consulta dele no
    SEI). Não levanta erro: devolve um aviso, com o motivo do SEI, por retirada que falhou.
    """

    # Os dois blocos da esteira e o gravado ao gerar o documento. O SEI devolve o IdBloco como texto.
    da_esteira = {"1927078", "1544038"} | ({str(bloco_gravado)} if bloco_gravado else set())
    blocos = sorted({str(bloco.get("IdBloco")) for bloco in blocos_do_documento or []} & da_esteira)

    avisos = []

    for id_bloco in blocos:
        try:
            falhas, aviso = _retirar_do_bloco(id_bloco, [documento])
            avisos += [f"Não saiu do bloco {id_bloco}: {motivo}" for motivo in falhas.values()]
            avisos += [aviso] if aviso else []

        except Exception as e:
            logging.warning(f"Documento {documento} não saiu do bloco {id_bloco}: {e}")
            avisos.append(f"Não saiu do bloco {id_bloco}: {e}")

    return avisos

def _garantir_aberto_na_sufop(processo):
    """
    Deixa o processo aberto na SUFOP antes de incluir, apagar ou enviar documento: o envio da última parcela o fecha lá.
    Devolve as unidades (número do SEI) em que ele está aberto, já com a SUFOP.
    """

    dados = _dados_do_sei(
        requisicao_consultar_processo("06630", processo, SinRetornarUnidadesProcedimentoAberto="S"), "consulta do processo"
    )

    # O SEI devolve o IdUnidade como texto e sem o 0 inicial: a comparação é por número, e a SUFOP é 6630.
    abertas = {
        int(item["Unidade"]["IdUnidade"])
        for item in dados.get("UnidadesProcedimentoAberto") or []
        if str((item.get("Unidade") or {}).get("IdUnidade") or "").isdigit()
    }

    if 6630 not in abertas:
        _dados_do_sei(requisicao_reabrir_processo("6630", processo), "reabertura do processo na SUFOP")
        abertas.add(6630)

    return abertas

# =================================================================================================================================================================
# Documentos do SEI (concessão e despacho)
# =================================================================================================================================================================

def preencher_modelo(arquivo, nome, valores):
    """
    Lê o `arquivo` dos modelos em Z: e troca cada @placeholder@ pelo valor escapado; o Markup (HTML pronto) entra como está.
    `nome` é o documento com a contração, para as mensagens ("da concessão", "do despacho").
    """

    # Lê o modelo em Z:, com erro acionável quando a rede não responde. Os modelos oficiais ficam em Z:
    # para a equipe ajustar o texto sem passar por deploy, como os demais documentos gerados pelo Portal.
    try:
        with open(rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\{arquivo}", encoding="utf-8") as modelo:
            documento = modelo.read()

    except FileNotFoundError as erro:
        raise RuntimeError(
            f"Modelo {nome} não encontrado em Z:. Verifique o arquivo templates-sei\\{arquivo}."
        ) from erro

    except OSError as erro:
        raise RuntimeError(
            f"Não foi possível ler o modelo {nome} em Z:: {erro}"
        ) from erro

    for chave, valor in valores.items():
        # Markup é subclasse de str, então é testado antes. quote=False porque o texto entra no corpo do
        # documento, nunca dentro de atributo; o href do link já sai escapado pelo Markup.
        texto = valor if isinstance(valor, Markup) else html.escape(str(valor), quote=False)
        documento = documento.replace(f"@{chave}@", texto)

    # Se o modelo oficial em Z: tiver algum @placeholder@ que o Portal não preenche, a esteira não gera o documento.
    # O \w aceita letra acentuada: um @lotação@ escrito no modelo não passa batido para o SEI.
    restantes = sorted(set(re.findall(r"@\w+@", documento)))

    if restantes:
        raise RuntimeError(
            f"O modelo {nome} tem campos que o Portal não preenche: {', '.join(restantes)}."
        )

    return documento

def _exigir_dados(solicitacao, campos, nome):
    """
    Barra o documento quando falta algum dado da parcela, em vez de gravar "None" ou um campo vazio no SEI. `campos` são
    pares (campo da linha, rótulo da mensagem), e `nome` é o documento já com o artigo ("a concessão", "o despacho").
    """

    faltando = [
        rotulo
        for campo, rotulo in campos
        if solicitacao.get(campo) is None or not str(solicitacao.get(campo)).strip()
    ]

    if faltando:
        raise RuntimeError(
            f"Dados faltando para montar {nome}: {', '.join(faltando)}."
        )

# =================================================================================================================================================================
# Esteira
# =================================================================================================================================================================

# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Auxiliares
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def _gerar_no_bloco(campo, solicitacao, automacoes, incluir, extras=None):
    """
    Concessão e despacho: inclui o documento no processo e o põe no bloco de assinatura dele. Devolve (resultado, mensagem,
    extras). `incluir` monta o documento e chama a API do SEI; `extras` vai para o registro junto com o número.
    """

    documento_da_tela = documento_da_etapa(campo)
    nome, artigo, id_bloco = documento_da_tela["nome"], documento_da_tela["artigo"], documento_da_tela["bloco"]

    # A nova tentativa de quem já tem o documento no processo, mas não entrou no bloco, o reaproveita em vez de gerar outro.
    anterior = automacoes.get(campo) or {}
    documento, link = anterior.get("documento"), anterior.get("link")

    if not documento:
        dados = _dados_do_sei(incluir(), f"inclusão d{artigo} {nome}")
        documento, link = dados.get("DocumentoFormatado"), dados.get("LinkAcesso")

    gerado = {"documento": documento, "link": link, **(extras or {})}

    try:
        # 06630 é o código da SUFOP na API do SEI, e a unidade que gerou os blocos de assinatura.
        _dados_do_sei(
            requisicao_incluir_documento_bloco(
                "06630", id_bloco, documento, f"{nome.capitalize()} de férias: {solicitacao.get('nome') or ''}"
            ),
            "inclusão no bloco",
        )

    except Exception as e:
        # O erro guarda o documento já gerado, de onde parte a nova tentativa.
        logging.error(f"{nome.capitalize()} {documento} não entrou no bloco {id_bloco}: {e}\n{traceback.format_exc()}")
        return "erro", f"{nome.capitalize()} {documento} gerad{artigo}, mas não entrou no bloco {id_bloco}: {e}", gerado

    return "sucesso", f"Gerad{artigo} e incluíd{artigo} no bloco {id_bloco}", {
        **gerado,
        "bloco": id_bloco,
        "incluida_no_bloco_em": datetime.now().isoformat(timespec="seconds"),
    }

def _verificar_assinaturas(campo, solicitacao, automacoes, usuario_id):
    """
    Verificar da concessão e do despacho: confere no SEI as assinaturas mínimas e, assinado, tira o documento dos blocos da
    esteira, para eles não acumularem documentos antigos. Devolve (resultado, mensagem, extras).
    """

    documento_da_tela = documento_da_etapa(campo)
    nome, artigo, minimo = documento_da_tela["nome"], documento_da_tela["artigo"], documento_da_tela["minimo"]

    registro = automacoes.get(campo) or {}
    documento = registro.get("documento")

    if not documento:
        raise RuntimeError(f"{nome.capitalize()} sem o número do documento: confira o processo no SEI.")

    # Os blocos em que o documento está vêm na mesma consulta das assinaturas, como na verificação da SUPONTO.
    dados = _dados_do_sei(
        requisicao_consultar_documento("06630", documento, sinRetornarAssinaturas="S", sinRetornarBlocos="S"),
        f"consulta d{artigo} {nome}",
    )
    assinaturas = dados.get("Assinaturas") or []

    # Sem as assinaturas mínimas não é falha: nada é gravado, e a verificação se repete depois.
    if len(assinaturas) < minimo:
        return "pendente", f"{len(assinaturas)} de {minimo} assinatura{'s' if minimo > 1 else ''}", None

    extras = {
        "assinada_em": datetime.now().isoformat(timespec="seconds"),
        "assinaturas": [assinatura.get("Nome") for assinatura in assinaturas],
        "verificada_por": usuario_id,
    }

    # A assinatura é o que importa: se a retirada falhar, a esteira segue e a célula mostra o aviso com o motivo do SEI.
    avisos = _tirar_dos_blocos_da_esteira(documento, dados.get("Blocos"), registro.get("bloco"))

    if avisos:
        extras["aviso"] = " ".join(avisos)

    if campo != "despacho" or not automacoes.get("extemporanea"):
        return "sucesso", f"Assinad{artigo}", extras

    # A extemporânea para com o despacho assinado e entra na planilha das extemporâneas, na primeira aba, na área de trabalho
    # de quem verifica. Se a planilha falhar, o despacho não é dado como verificado, e o Verificar se repete.
    caminho = os.path.join(os.path.expanduser("~"), "Desktop", "Ferias_extemporaneas.xlsx")
    cpf = solicitacao.get("cpf")
    gozo = f"{solicitacao.get('inicio_gozo')} a {solicitacao.get('fim_gozo')}"
    borda = Border(left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin"))
    centro = Alignment(horizontal="center", vertical="center")

    try:
        if os.path.exists(caminho):
            livro = load_workbook(caminho)

        # Sem a planilha, ela é criada no modelo da equipe: o título com a folha da parcela, mesclado, e o cabeçalho na linha 2.
        else:
            livro = Workbook()
            aba = livro.active
            mes, _, ano = str(solicitacao.get("referencia") or "").partition("/")
            meses = ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]

            aba["A1"] = f"FÉRIAS {meses[int(mes) - 1]} - {ano}" if mes.isdigit() else "FÉRIAS"
            aba["A1"].font = Font(bold=True, size=16)
            aba["A1"].alignment = centro
            aba.merge_cells("A1:I1")

            for coluna, (titulo, largura) in enumerate(
                [("Nº", 3.3), ("CPF", 27.4), ("SERVIDOR(A)", 24.4), ("VÍNCULO", 22), ("CARGO", 16.9), ("INI", 19.7),
                 ("FIM", 17), ("PERÍODO AQUISITIVO", 23.3), ("GOZO", 16.6)],
                start=1,
            ):
                celula = aba.cell(row=2, column=coluna, value=titulo)
                celula.border, celula.alignment = borda, centro
                aba.column_dimensions[celula.column_letter].width = largura

        aba = livro.worksheets[0]

        # A parcela que já está na planilha (mesmo CPF e gozo), de uma verificação que não chegou a ser gravada, não entra de
        # novo. As outras entram na primeira linha sem CPF depois do cabeçalho; INI e FIM ficam com "-".
        if not any(
            aba.cell(row=linha, column=2).value == cpf and aba.cell(row=linha, column=9).value == gozo
            for linha in range(3, aba.max_row + 1)
        ):
            linha = next(linha for linha in range(3, aba.max_row + 2) if not aba.cell(row=linha, column=2).value)
            valores = [
                linha - 2,
                cpf,
                solicitacao.get("nome"),
                solicitacao.get("vinculo"),
                solicitacao.get("cargo"),
                "-",
                "-",
                f"{solicitacao.get('inicio_aquisitivo')} a {solicitacao.get('fim_aquisitivo')}",
                gozo,
            ]

            for coluna, valor in enumerate(valores, start=1):
                celula = aba.cell(row=linha, column=coluna, value=valor)
                celula.border, celula.alignment = borda, centro

            livro.save(caminho)

    except Exception as e:
        raise RuntimeError(
            f"O despacho está assinado, mas a parcela não entrou na planilha de extemporâneas ({caminho}): {e}. "
            f"Confira a planilha, que não pode estar aberta no Excel, e verifique de novo."
        ) from e

    return "sucesso", "Assinado e incluído na planilha de extemporâneas", {**extras, "planilha": caminho}

def _executar_concessao(solicitacao, automacoes):
    """
    Inclui no processo a concessão das férias, pelo modelo oficial em Z:, e a põe no bloco de assinatura das unidades
    superiores. Dado inconsistente vira erro, sem avançar a esteira: nenhum documento incompleto entra no processo.
    """

    def incluir():
        # Vínculo encerrado ou sem lotação, como a API diz: nenhuma concessão entra no SEI, e a parcela, sem documento, sai
        # da esteira pela lixeira.
        if solicitacao.get("erro_vinculo"):
            raise RuntimeError(
                f"{solicitacao['erro_vinculo']}: a concessão não foi gerada. Exclua a parcela pela lixeira da barra de botões."
            )

        # Campos que o documento exige, com o nome usado na mensagem de erro.
        _exigir_dados(solicitacao, (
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
        ), "a concessão")

        # A lei citada sai do tipo do servidor, que a API classifica pelo grupo de cargo.
        if solicitacao.get("tipo_servidor") == "temporario":
            lei = 'art. 10, IV, alínea "c", da Lei n.º 20.918, de 21 de dezembro de 2020'

        # O celetista (Emprego Público) cita a mesma lei do comissionado.
        elif solicitacao.get("tipo_servidor") in ("comissionado", "celetista"):
            lei = "art. 128, da Lei n.º 20.756, de 28 de janeiro de 2020"

        elif solicitacao.get("tipo_servidor") == "efetivo":
            lei = "art. 118, da Lei n.º 13.909, de 25 de setembro de 2001"

        # Sem saber o tipo não dá para citar a lei, e citar a errada invalida a concessão.
        else:
            raise RuntimeError(
                f"Não foi possível identificar a lei aplicável: o grupo de cargo do servidor está como "
                f"\"{solicitacao.get('tipo_grupo_cargo') or '—'}\". Corrija o cargo no RHNet e gere a concessão novamente."
            )

        # A linha "Parcela" do documento: 1 vira "1ª parcela".
        parcela = str(solicitacao.get("parcela") or "").strip()

        if not parcela.isdigit():
            raise RuntimeError(
                f"Parcela inválida no cadastro das férias: \"{solicitacao.get('parcela')}\". Esperado o número da parcela."
            )

        # As datas já chegam da API em dd/mm/aaaa e o CPF já vem mascarado.
        corpo = preencher_modelo("corpoTexto_Concessao-Ferias.html", "da concessão", {
            "cpf": solicitacao.get("cpf"),
            "nome_completo": solicitacao.get("nome"),
            "cargo": solicitacao.get("cargo"),
            "vinculo": solicitacao.get("vinculo"),
            "lotacao": solicitacao.get("lotacao"),
            "lei": lei,
            "quantia_dias": solicitacao.get("dias"),
            "inicio_aquisitivo": solicitacao.get("inicio_aquisitivo"),
            "fim_aquisitivo": solicitacao.get("fim_aquisitivo"),
            "status_parcela": f"{int(parcela)}ª parcela",
            "inicio_usufruto": solicitacao.get("inicio_gozo"),
            "fim_usufruto": solicitacao.get("fim_gozo"),
        })

        # Só com o documento montado o processo é reaberto na SUFOP, se for preciso: ele pode ter saído de lá com o
        # envio de outra parcela, ou estar só na unidade do servidor.
        _garantir_aberto_na_sufop(solicitacao.get("processo"))

        return requisicao_incluir_documento_generico_sei(
            "06630",
            solicitacao.get("processo"),
            14174,  # Tipo "Concessão de Férias" no SEI.
            ConteudoSecoes=[
                {"Nome": "Corpo do Texto", "Conteudo": corpo},
                {"Nome": "Data do documento", "Conteudo": ""},
                {"Nome": "Rodapé", "Conteudo": ""},
            ],
        )

    return _gerar_no_bloco("concessao", solicitacao, automacoes, incluir)

def _executar_despacho(solicitacao, automacoes):
    """
    Inclui o despacho conclusivo do modelo em Z:, que encaminha à SUCA e à unidade do servidor (o temporário, só à unidade),
    e o põe no bloco da Gerente de Folha. A unidade fica gravada com ele: o envio vai para a que o texto cita.
    """

    # O despacho já gerado, que só não entrou no bloco, cita a unidade gravada com ele.
    anterior = automacoes.get("despacho") or {}
    unidade = anterior.get("unidade_envio") if anterior.get("documento") else solicitacao.get("unidade_envio")

    def incluir():
        if not unidade:
            raise RuntimeError(
                "A unidade do servidor não tem número no SEI: confira a modulação e a lotação do vínculo antes de gerar o despacho."
            )

        concessao = automacoes.get("concessao") or {}
        documento_concessao = concessao.get("documento")

        if not str(documento_concessao or "").strip():
            raise RuntimeError("Concessão sem o número do documento: confira o processo no SEI.")

        # A unidade citada é a do envio, que pode ser outra que a lotação do vínculo citada na concessão. O nome e o
        # cargo de quem assina já estão fixos no modelo.
        _exigir_dados({**solicitacao, "lotacao": unidade.get("nome")}, (
            ("nome", "nome do servidor"),
            ("cpf", "CPF"),
            ("cargo", "cargo"),
            ("vinculo", "vínculo"),
            ("lotacao", "unidade do servidor"),
            ("referencia", "referência da folha"),
        ), "o despacho")

        # O cargo sai com a classe, o nível e o vínculo: "Professor - Classe IV, Nível: G, Vínculo: 221669". Só o professor
        # tem classe, gravada "Professor - IV" no banco, e só quem tem nível (o efetivo) o mostra.
        cargo = solicitacao.get("cargo")

        if cargo in ("Professor - I", "Professor - II", "Professor - III", "Professor - IV"):
            cargo = cargo.replace("Professor - ", "Professor - Classe ")

        if str(solicitacao.get("nivel_salarial") or "").strip():
            cargo = f"{cargo}, Nível: {solicitacao['nivel_salarial'].strip()}"

        cargo = f"{cargo}, Vínculo: {solicitacao.get('vinculo')}"

        # O link da concessão foi gravado quando ela foi gerada. A concessão de antes disso o busca no SEI, já com o
        # processo aberto na SUFOP; nos demais casos o processo só é reaberto com o documento montado, logo abaixo.
        link_concessao = concessao.get("link")

        if not link_concessao:
            _garantir_aberto_na_sufop(solicitacao.get("processo"))
            link_concessao = _dados_do_sei(
                requisicao_consultar_documento("06630", documento_concessao), "consulta da concessão"
            ).get("LinkAcesso")

        if not link_concessao:
            raise RuntimeError(f"O SEI não devolveu o link da concessão {documento_concessao}: confira o documento no processo.")

        # Contrato temporário não passa pela SUCA: o modelo dele não tem o parágrafo que encaminha a concessão para o GED.
        if solicitacao.get("tipo_servidor") == "temporario":
            modelo = "corpoTexto_Despacho_Conclusivo-Ferias-TEMPORARIO.html"
        else:
            modelo = "corpoTexto_Despacho_Conclusivo-Ferias.html"

        # Os placeholders são os da concessão, e a referência é a folha da parcela. A concessão entra como link dentro do <b>
        # do modelo, como na Gratificação de Formação Avançada; o format do Markup escapa o link e o número.
        corpo = preencher_modelo(modelo, "do despacho", {
            "nome_completo": solicitacao.get("nome"),
            "cpf": solicitacao.get("cpf"),
            "cargo": cargo,
            "lotacao": unidade.get("nome"),
            "referencia": solicitacao.get("referencia"),
            "documento_concessao": Markup('<a target="_blank" rel="noopener noreferrer" href="{}">{}</a>').format(
                link_concessao, documento_concessao
            ),
        })

        # Só com o documento montado o processo é reaberto na SUFOP, se for preciso: ele pode ter saído de lá com o
        # envio de outra parcela, ou estar só na unidade do servidor.
        _garantir_aberto_na_sufop(solicitacao.get("processo"))

        # O 4º argumento é a seção "Endereçamento-assunto" do despacho.
        return requisicao_incluir_despacho(
            "06630",
            solicitacao.get("processo"),
            solicitacao.get("nome"),
            '<p class="Texto_Alinhado_Esquerda"><b>Assunto: Requerimento de férias.</b></p>',
            corpo,
            "",
        )

    return _gerar_no_bloco("despacho", solicitacao, automacoes, incluir, {"unidade_envio": unidade})

def _executar_atribuicao(solicitacao):
    """
    GEAPGP-16090, desativada no SEI: o processo fica aberto na SUFOP e é atribuído à Claudeane, sem envio; depois dela, a
    parcela segue para o RHNet (a extemporânea, para a SEAD). Devolve (resultado, mensagem, extras).
    """

    processo = solicitacao.get("processo")
    _garantir_aberto_na_sufop(processo)

    # 100021202 é o IdUsuario da Claudeane no SEI. A sigla vai para o registro: a lista de Processos SEI esconde o processo
    # enquanto a atribuição dele na SUFOP for essa. No atribuir, como no enviar, a SUFOP vai sem o 0 inicial.
    _dados_do_sei(requisicao_atribuir_processo("6630", processo, "100021202"), "atribuição do processo")

    return "sucesso", "Atribuído à Claudeane e aberto na SUFOP (GEAPGP)", {"id_usuario": "100021202", "sigla": "claudeane"}

def _executar_encaminhamento(solicitacao, automacoes):
    """
    Envia o processo à SUCA, que anexa a concessão no assentamento funcional, e à unidade que o despacho cita; o de contrato
    temporário vai só à unidade. O processo segue aberto na SUFOP enquanto outra parcela dele ainda vai ser enviada.
    """

    processo = solicitacao.get("processo")

    # O despacho gerado antes de a esteira gravar a unidade com ele usa a calculada agora.
    unidade = (automacoes.get("despacho") or {}).get("unidade_envio") or solicitacao.get("unidade_envio")

    if not unidade or not str(unidade.get("mdl") or "").strip():
        raise RuntimeError("A unidade do servidor não tem número no SEI: confira a modulação e a lotação do vínculo.")

    # 6627 é a SUCA, que anexa a concessão no assentamento funcional (GED); contrato temporário não passa por ela. No
    # envio, no concluir e no reabrir, a API do SEI não aceita o 0 inicial na unidade, nem na SUFOP nem nas de destino.
    suca = solicitacao.get("tipo_servidor") != "temporario"
    destinos = list(dict.fromkeys((["6627"] if suca else []) + [str(int(unidade["mdl"]))]))
    manter_aberto = (solicitacao.get("outras_antes_do_envio") or 0) > 0

    abertas = _garantir_aberto_na_sufop(processo)
    pendentes = [destino for destino in destinos if int(destino) not in abertas]

    if pendentes:
        _dados_do_sei(
            requisicao_enviar_processo(
                "6630",
                processo,
                pendentes,
                SinManterAbertoUnidade="S" if manter_aberto else "N",
                SinEnviarEmailNotificacao="N",
            ),
            "operação de enviar o processo",
        )

    # Já aberto em todos os destinos, não há para onde enviar: a última parcela só fecha o processo na SUFOP.
    elif not manter_aberto:
        _dados_do_sei(requisicao_concluir_processo("6630", processo), "operação de concluir o processo na SUFOP")

    nome = unidade.get("nome") or unidade["mdl"]

    if suca:
        mensagem = f"Enviado à SUCA e à unidade {nome}" if pendentes else f"Já estava na SUCA e na unidade {nome}"
    else:
        mensagem = f"Enviado à unidade {nome}" if pendentes else f"Já estava na unidade {nome}"

    if manter_aberto:
        mensagem += " (segue aberto na SUFOP)"

    return "sucesso", mensagem, {"unidade": unidade, "destinos": destinos, "manteve_aberto_na_sufop": manter_aberto}

def _executar_rhnet(solicitacao, driver):
    """
    Lança a parcela de gozo na programação de férias do RHNet, pelo Chrome que o lote abriu, ou, na extemporânea em aguardando
    SEAD, só confere se a SEAD já lançou. Devolve (resultado, mensagem, extras).
    """

    try:
        mensagem = lancar_gozo_ferias(
            driver,
            solicitacao.get("cpf"),
            solicitacao.get("vinculo"),
            solicitacao.get("inicio_aquisitivo"),
            solicitacao.get("fim_aquisitivo"),
            solicitacao.get("inicio_gozo"),
            solicitacao.get("dias"),
            somente_conferir=solicitacao["automacoes"]["status"] == "aguardando_sead",
        )

    # A folha bloqueada e o período aquisitivo que o RHNet ainda não abriu (o anterior não completou os 30 dias) não são
    # falha da parcela: nada é gravado, e o lançamento se repete depois.
    except (ErroFolhaBloqueada, ErroPeriodoAquisitivoNaoAberto) as e:
        return "pendente", str(e), None

    return "sucesso", mensagem, {"inicio_gozo": solicitacao.get("inicio_gozo"), "dias": solicitacao.get("dias")}

# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Services
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def listar_esteira_service(referencia=""):
    """
    Parcelas da esteira para a página de automações, na referência escolhida ("todas", "10/2026"...) ou, sem ela, na da
    folha aberta, que a API escolhe. Cada uma vai com o rótulo do status para o badge da linha.
    """

    try:
        data = listar_automacoes_service(referencia=referencia)

        if data["status"] != "success":
            return data

        return {
            "status": "success",
            "solicitacoes": [{**item, "rotulo": rotulo_da_etapa(item["automacoes"]["status"])} for item in data["solicitacoes"]],
            "referencias": data["referencias"],
            "referencia": data["referencia"],
        }

    except Exception as e:
        logging.error(f"Erro ao buscar as automações de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as automações de férias."}

def executar_etapas_service(acao, ids, bloco, usuario_id):
    """
    Botões da página de automações: executa a etapa em cada solicitação e devolve um resultado por solicitação. `bloco` é o
    bloco de assinatura escolhido na tela, exigido pela concessão e pelo despacho.
    """

    try:
        ids = [int(item) for item in ids]

        # Só os blocos da esteira recebem documentos, cada um o da sua etapa, qualquer que seja o número enviado. Sem o bloco
        # certo, nenhuma solicitação é tocada, em vez de todas registrarem o mesmo erro.
        if acao in ("concessao", "despacho"):
            if str(bloco or "") not in ("1927078", "1544038"):
                return {"status": "error", "message": "Selecione um bloco de assinatura válido."}

            if str(bloco) != str(documento_da_etapa(acao)["bloco"]):
                return {"status": "error", "message": f"O bloco {bloco} não recebe o documento desta etapa."}

        if acao != "rhnet":
            return {
                "status": "success",
                "resultados": [executar_etapa_service(acao, solicitacao_id, usuario_id) for solicitacao_id in ids],
            }

        # O lote do RHNet segue a ordem da esteira, que a API devolve, e não a da tela: o RHNet só abre o período seguinte
        # quando o anterior completa os 30 dias. Sem a releitura, fica a ordem recebida.
        dados = listar_automacoes_service(ids=ids)

        if dados.get("status") == "success":
            posicao = {item["id"]: indice for indice, item in enumerate(dados.get("solicitacoes") or [])}
            ids = sorted(ids, key=lambda solicitacao_id: posicao.get(solicitacao_id, len(posicao)))

        try:

            # Um Chrome só para o lote inteiro, porque o login no Expresso é o que mais demora. A credencial do Expresso é a
            # que o usuário cadastrou na tela de login do Portal.
            with iniciar_chrome() as driver:
                realizar_login_with_credentials(driver, os.getenv("usuario_Expresso"), os.getenv("senha_Expresso"))
                acessar_rhnet(driver)

                return {
                    "status": "success",
                    "resultados": [
                        executar_etapa_service(acao, solicitacao_id, usuario_id, driver) for solicitacao_id in ids
                    ],
                }

        except Exception as e:

            # O Chrome que não abre e o login que falha derrubam o lote inteiro, não uma parcela: todas
            # recebem o mesmo motivo, em vez de a tela mostrar só um erro genérico de servidor.
            logging.error(f"Erro ao abrir o RHNet para a esteira de férias: {e}\n{traceback.format_exc()}")

            return {
                "status": "success",
                "resultados": [
                    {"id": solicitacao_id, "resultado": "erro", "mensagem": str(e), "automacoes": None, "status": None, "rotulo": ""}
                    for solicitacao_id in ids
                ],
            }

    except Exception as e:
        logging.error(f"Erro ao executar a automação de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao executar a automação."}

def executar_etapa_service(acao, solicitacao_id, usuario_id, driver=None):
    """
    Executa a etapa do botão numa solicitação e devolve o resultado da linha: "sucesso", "erro", "pendente" (falta algo de
    fora, como as assinaturas) ou "ignorado". Relê o registro na API, que diz o que cada botão pode fazer nele.
    """

    try:
        resposta = {"id": solicitacao_id, "resultado": "erro", "mensagem": "", "automacoes": None, "status": None, "rotulo": ""}

        dados = listar_automacoes_service(ids=[solicitacao_id])

        if dados["status"] != "success":
            resposta["mensagem"] = dados.get("message") or "Não foi possível reler o registro."
            return resposta

        solicitacao = next((item for item in dados.get("solicitacoes") or [] if item.get("id") == solicitacao_id), None)

        if not solicitacao:
            return {**resposta, "resultado": "ignorado", "mensagem": "registro não está mais na esteira"}

        automacoes = solicitacao["automacoes"]
        status = automacoes["status"]
        resposta.update(
            {"automacoes": automacoes, "status": status, "rotulo": rotulo_da_etapa(status), "acoes": solicitacao["acoes"]}
        )

        if acao not in solicitacao["acoes"]:
            return {**resposta, "resultado": "ignorado", "mensagem": f"está em \"{rotulo_da_etapa(status)}\""}

        # A etapa do botão. O Verificar confere a assinatura que a parcela espera ou, na GEAPGP, refaz a atribuição.
        if acao == "verificar" and status == "aguardando_atribuicao":
            etapa = "atribuicao"
        elif acao == "verificar":
            etapa = "assinatura_concessao" if status == "aguardando_assinatura_concessao" else "assinatura_despacho"
        elif acao == "encaminhar":
            etapa = "encaminhamento"
        elif acao == "excluir":
            etapa = "exclusao"
        else:
            etapa = acao

        mensagens = []

        # O despacho assinado da GEAPGP segue para a atribuição no mesmo clique: o laço roda as duas etapas.
        while etapa:
            try:
                if etapa == "concessao":
                    resultado, mensagem, extras = _executar_concessao(solicitacao, automacoes)
                elif etapa == "despacho":
                    resultado, mensagem, extras = _executar_despacho(solicitacao, automacoes)
                elif etapa == "assinatura_concessao":
                    resultado, mensagem, extras = _verificar_assinaturas("concessao", solicitacao, automacoes, usuario_id)
                elif etapa == "assinatura_despacho":
                    resultado, mensagem, extras = _verificar_assinaturas("despacho", solicitacao, automacoes, usuario_id)
                elif etapa == "atribuicao":
                    resultado, mensagem, extras = _executar_atribuicao(solicitacao)
                elif etapa == "encaminhamento":
                    resultado, mensagem, extras = _executar_encaminhamento(solicitacao, automacoes)
                elif etapa == "exclusao":
                    # Sem documento no SEI, não há o que apagar: a API grava a parcela como "Excluído".
                    resultado, mensagem, extras = "sucesso", f"Excluída: {solicitacao.get('erro_vinculo')}", None
                else:
                    resultado, mensagem, extras = _executar_rhnet(solicitacao, driver)

            except Exception as e:
                logging.error(f"Erro na etapa {etapa} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")
                resultado, mensagem, extras = "erro", str(e), None

            mensagens.append(mensagem)

            # Ainda falta algo de fora, a assinatura, a folha do RHNet abrir ou o período anterior completar
            # os 30 dias: nada é gravado e a solicitação segue na mesma etapa, para ser repetida depois.
            if resultado == "pendente":
                return {**resposta, "resultado": "pendente", "mensagem": " · ".join(mensagens)}

            # A verificação grava a assinatura, ou o erro dela, no registro do documento. As outras etapas gravam o próprio
            # registro, que no erro guarda o que já foi feito (a concessão fora do bloco), e a nova tentativa parte dele.
            if etapa in ("assinatura_concessao", "assinatura_despacho"):
                registro = {**(extras or {}), "erro": None if resultado == "sucesso" else mensagem}
            else:
                registro = {
                    "situacao": resultado,
                    "mensagem": mensagem,
                    "executado_em": datetime.now().isoformat(timespec="seconds"),
                    "usuario_id": usuario_id,
                    **(extras or {}),
                }

            salvo = salvar_automacao_service(solicitacao_id, etapa, registro, usuario_id)

            # A etapa rodou, mas o registro não pôde ser gravado: avisa em vez de dar sucesso. O log guarda o registro inteiro
            # e a mensagem cita o documento gerado, para a nova tentativa não gerar outro sem ninguém saber do primeiro.
            if salvo["status"] != "success":
                logging.error(
                    f"A etapa {etapa} da solicitação {solicitacao_id} rodou, mas o resultado não foi salvo na API: "
                    f"{salvo.get('message')}. Registro: {registro}"
                )
                documento = (extras or {}).get("documento")
                citado = f" (documento {documento})" if documento else ""

                return {
                    **resposta,
                    "resultado": "erro",
                    "mensagem": f"{' · '.join(mensagens)}{citado}, mas o resultado não foi salvo: {salvo.get('message') or ''}".strip(),
                }

            automacoes = salvo["automacoes"]
            resposta.update({
                "resultado": resultado,
                "mensagem": " · ".join(mensagens),
                "automacoes": automacoes,
                "status": automacoes["status"],
                "rotulo": rotulo_da_etapa(automacoes["status"]),
                "acoes": salvo["acoes"],
            })

            assinado_na_geapgp = etapa == "assinatura_despacho" and automacoes["status"] == "aguardando_atribuicao"
            etapa = "atribuicao" if resultado == "sucesso" and assinado_na_geapgp else None

        return resposta

    except Exception as e:
        # A falha vira o resultado da linha, como as da própria etapa, para o lote seguir com as outras solicitações.
        logging.error(f"Erro na automação {acao} da solicitação {solicitacao_id}: {e}\n{traceback.format_exc()}")
        return {
            "id": solicitacao_id,
            "resultado": "erro",
            "mensagem": "Erro no servidor ao executar a etapa.",
            "automacoes": None,
            "status": None,
            "rotulo": "",
        }

# =================================================================================================================================================================
# Blocos de assinatura
# =================================================================================================================================================================

def bloco_service(id_bloco, operacao):
    """
    Modal "Ver bloco": consulta o bloco de assinatura no SEI ("consultar") ou faz nele uma operação ("disponibilizar",
    "cancelar_disponibilizacao" ou "retirar_assinados"). Depois da operação, o modal consulta o bloco de novo.
    """

    try:
        # Só os dois blocos da esteira, gerados pela SUFOP, são consultados e alterados por aqui.
        if id_bloco not in (1927078, 1544038):
            return {"status": "error", "message": "Bloco não disponível nesta tela."}

        minimo = documento_da_etapa("concessao" if id_bloco == 1927078 else "despacho")["minimo"]

        if operacao == "consultar":
            dados = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco")

            tipo = dados.get("Tipo") or ""
            estado = dados.get("Estado") or ""
            protocolos = dados.get("Protocolos") or []

            # Aberto e retornado recebem documento novo; disponibilizado, o SEI recusa a inclusão. O botão
            # de disponibilidade do modal segue o mesmo estado: aberto ou retornado disponibiliza, disponibilizado cancela.
            recebe_documentos = estado in ("A", "R")

            if recebe_documentos:
                operacao_do_botao = "disponibilizar"
            elif estado == "D":
                operacao_do_botao = "cancelar_disponibilizacao"
            else:
                operacao_do_botao = None

            if tipo == "A":
                tipo_rotulo = "Assinatura"
            elif tipo == "R":
                tipo_rotulo = "Reunião"
            elif tipo == "I":
                tipo_rotulo = "Interno"
            else:
                tipo_rotulo = tipo

            if estado == "A":
                estado_rotulo = "Aberto"
            elif estado == "D":
                estado_rotulo = "Disponibilizado"
            elif estado == "B":
                estado_rotulo = "Recebido"
            elif estado == "R":
                estado_rotulo = "Retornado"
            elif estado == "C":
                estado_rotulo = "Concluído"
            else:
                estado_rotulo = estado

            return {
                "status": "success",
                "bloco": {
                    "id": dados.get("IdBloco"),
                    "descricao": dados.get("Descricao") or "",
                    "tipo": tipo_rotulo,
                    "estado": estado,
                    "estado_rotulo": estado_rotulo,
                    "recebe_documentos": recebe_documentos,
                    "operacao": operacao_do_botao,
                    "unidade": (dados.get("Unidade") or {}).get("Sigla") or "",
                    "unidades_disponibilizacao": [
                        unidade.get("Sigla") for unidade in dados.get("UnidadesDisponibilizacao") or [] if unidade
                    ],
                    "usuario_atribuicao": (dados.get("UsuarioAtribuicao") or {}).get("Nome") or "",
                    "total_documentos": len(protocolos),
                    "assinados": sum(1 for protocolo in protocolos if len(protocolo.get("Assinaturas") or []) >= minimo),
                },
            }

        elif operacao == "disponibilizar":
            # Disponibiliza o bloco para as unidades configuradas nele no SEI.
            _dados_do_sei(requisicao_disponibilizar_bloco("06630", id_bloco), "disponibilização do bloco")
            return {"status": "success", "message": "Bloco disponibilizado."}

        elif operacao == "cancelar_disponibilizacao":
            # Cancela a disponibilização, para o bloco voltar a receber documentos.
            _dados_do_sei(requisicao_cancelar_disponibilizacao_bloco("06630", id_bloco), "operação de cancelar a disponibilização")
            return {"status": "success", "message": "Disponibilização cancelada."}

        elif operacao == "retirar_assinados":
            # Retira de uma vez os documentos que já têm as assinaturas mínimas, como os que ficaram presos quando a retirada
            # da verificação falhou. É a mesma conta do "assinados" da consulta, que é o número que o botão mostra.
            protocolos = _dados_do_sei(requisicao_consultar_bloco("06630", id_bloco, "S"), "consulta do bloco").get("Protocolos") or []
            assinados = [
                protocolo["ProtocoloFormatado"]
                for protocolo in protocolos
                if protocolo.get("ProtocoloFormatado") and len(protocolo.get("Assinaturas") or []) >= minimo
            ]

            if not assinados:
                return {"status": "success", "message": "Nenhum documento assinado no bloco."}

            falhas, aviso = _retirar_do_bloco(id_bloco, assinados)

            retirados = len(assinados) - len(falhas)
            partes = [f"{retirados} documento{'s' if retirados != 1 else ''} retirado{'s' if retirados != 1 else ''} do bloco."]
            partes += [f"{documento} não saiu: {motivo}" for documento, motivo in falhas.items()]
            partes += [aviso] if aviso else []

            return {"status": "error" if falhas or aviso else "success", "message": " ".join(partes)}

        return {"status": "error", "message": "Operação inválida."}

    except Exception as e:
        logging.error(f"Erro no bloco {id_bloco} ({operacao}): {e}\n{traceback.format_exc()}")

        if operacao == "consultar":
            return {"status": "error", "message": f"Não foi possível consultar o bloco {id_bloco} no SEI: {e}"}

        return {"status": "error", "message": str(e)}

# =================================================================================================================================================================
# Edição e exclusão de parcelas
# =================================================================================================================================================================

def _descrever_apagados(apagados):
    """Os documentos que saíram do SEI, como as mensagens da tela mostram: "despacho 456 excluído, concessão 123 cancelada"."""

    partes = []

    for apagado in apagados:
        documento = documento_da_etapa(apagado["tipo"])
        nome, artigo = documento["nome"], documento["artigo"]

        if apagado["operacao"] == "excluido":
            situacao = f"excluíd{artigo}"
        elif apagado["operacao"] == "cancelado":
            situacao = f"cancelad{artigo}"
        else:
            situacao = "que já não existia no SEI"

        partes.append(f"{nome} {apagado['documento']} {situacao}")

    return ", ".join(partes)

def alterar_parcelas_service(dados, usuario_id):
    """
    Edita um período pela consulta: a parcela que não volta é excluída. Antes, apaga no SEI os documentos da esteira das que
    mudam. A API confere sem gravar (`simular`), e a tela confirma a lista dos documentos.
    """

    try:
        confirmado = bool(dados.get("confirmado"))
        dados = {chave: valor for chave, valor in dados.items() if chave != "confirmado"}

        # A excluída, a que muda de data e a renumerada perdem os documentos da esteira: a concessão traz "Nª parcela".
        simulacao = editar_ferias_service({**dados, "simular": True}, usuario_id)

        if simulacao.get("status") != "success":
            return simulacao

        com_documentos = [afetada for afetada in simulacao.get("afetadas") or [] if afetada.get("documentos")]

        # Pede a confirmação com os documentos que vão sair do SEI, parcela a parcela, e o que acontece com a esteira.
        if com_documentos and not confirmado:
            linhas = [
                f"• {afetada['parcela']}ª parcela, {afetada['inicio_gozo']} a {afetada['fim_gozo']} ({afetada['motivo']}): "
                + " e ".join(f"{documento_da_etapa(documento['tipo'])['nome']} {documento['documento']}" for documento in afetada["documentos"])
                for afetada in com_documentos
            ]

            return {
                "status": "confirmar",
                "message": (
                    "Estes documentos da esteira vão sair do SEI: excluídos ou, se o SEI não deixar, cancelados.\n\n"
                    + "\n".join(linhas)
                    + "\n\nAs parcelas que continuam no período voltam ao início da esteira. Continuar?"
                ),
            }

        apagados = []

        # Na primeira falha, para: a operação não é gravada, e o que já saiu do SEI fica registrado na parcela.
        try:
            for afetada in com_documentos:
                # Excluir ou cancelar documento exige o processo aberto na SUFOP.
                _garantir_aberto_na_sufop(afetada["processo"])

                # Na ordem que a API mandou: o despacho antes da concessão, que ele cita.
                for documento in afetada["documentos"]:
                    numero = documento["documento"]

                    # O documento que o SEI já não encontra foi apagado à mão e não impede a alteração. "Unidade não
                    # encontrada" seria a SUFOP, não o documento: esse erro segue adiante.
                    try:
                        dados_do_documento = _dados_do_sei(
                            requisicao_consultar_documento("06630", numero, sinRetornarBlocos="S"), f"consulta do documento {numero}"
                        )

                    except RuntimeError as e:
                        if "não encontrad" not in str(e).lower() or "unidade" in str(e).lower():
                            raise

                        dados_do_documento = None

                    operacao_no_sei = "inexistente"

                    # O documento sai dos blocos da esteira e é excluído; o que o SEI não deixa excluir, como o assinado, é
                    # cancelado.
                    if dados_do_documento is not None:
                        avisos = _tirar_dos_blocos_da_esteira(numero, dados_do_documento.get("Blocos"))

                        try:
                            _dados_do_sei(requisicao_excluir_documento("06630", numero), f"exclusão do documento {numero}")
                            operacao_no_sei = "excluido"

                        except RuntimeError as e:
                            logging.warning(f"O SEI não excluiu o documento {numero}, que vai ser cancelado: {e}")

                            try:
                                _dados_do_sei(
                                    requisicao_cancelar_documento("06630", numero, "Parcela de férias alterada/excluída no Portal SGDP"),
                                    f"operação de cancelar o documento {numero}",
                                )
                                operacao_no_sei = "cancelado"

                            except RuntimeError as erro:
                                # Os avisos da retirada explicam a recusa quando o documento ficou preso num bloco.
                                raise RuntimeError(
                                    f"O SEI não excluiu nem cancelou o documento {numero}: {erro} {' '.join(avisos)}".strip()
                                ) from erro

                    logging.info(
                        f"Documento da esteira de férias apagado no SEI. parcela={afetada['id']}, tipo={documento['tipo']}, "
                        f"documento={numero}, operacao={operacao_no_sei}, usuario_id={usuario_id}"
                    )

                    # Grava na hora, para a esteira não apontar para um documento que não existe se o próximo falhar. A API
                    # tira o registro dele e os que dependem dele, e a parcela volta à etapa que gera o documento apagado.
                    apagado = {
                        "tipo": documento["tipo"],
                        "documento": numero,
                        "operacao": operacao_no_sei,
                        "em": datetime.now().isoformat(timespec="seconds"),
                        "usuario_id": usuario_id,
                    }
                    salvo = salvar_automacao_service(afetada["id"], "documento_apagado", apagado, usuario_id)

                    if salvo["status"] != "success":
                        raise RuntimeError(
                            f"O documento {numero} saiu do SEI, mas a parcela não foi atualizada: {salvo.get('message') or ''}".strip()
                        )

                    apagados.append(apagado)

        except Exception as e:
            logging.error(f"Erro ao apagar no SEI os documentos da esteira de férias: {e}\n{traceback.format_exc()}")
            ja_sairam = (
                f" Já saíram do SEI: {_descrever_apagados(apagados)}; a esteira dessas parcelas voltou para a etapa que gera o documento apagado."
                if apagados else ""
            )
            return {"status": "error", "message": f"{e} A alteração não foi gravada.{ja_sairam}"}

        # A API grava a edição e reinicia a esteira das parcelas afetadas.
        resultado = editar_ferias_service({**dados, "simular": False}, usuario_id)

        if apagados:
            sairam = _descrever_apagados(apagados)

            # Os documentos já saíram mesmo que a gravação falhe: as parcelas voltaram ao início da esteira.
            if resultado.get("status") == "success":
                resultado = {**resultado, "message": f"{resultado.get('message') or ''} No SEI: {sairam}.".strip()}
            else:
                resultado = {**resultado, "message": f"{resultado.get('message') or ''} Já saíram do SEI: {sairam}.".strip()}

        return resultado

    except Exception as e:
        logging.error(f"Erro ao alterar as parcelas de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao alterar as parcelas."}
