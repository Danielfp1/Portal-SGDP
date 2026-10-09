# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import html
import os
import logging
import traceback

# Imports locais
from app.config.requests import requests_session
from app.utils.sei_API_utils import requisicao_consultar_processo

# =================================================================================================================================================================
# Auxiliares
# =================================================================================================================================================================

def _resposta_da_api(response, acao):
    """
    A resposta da API como veio, também nos erros 4xx/5xx, porque a `message` dela é o que o usuário precisa ver. Sem o
    campo `status` (token recusado, resposta vazia), devolve o erro pronto, com a `msg` do JWT quando houver.
    """

    data = response.json() if response.content else {}

    if data.get("status"):
        return data

    return {"status": "error", "message": data.get("msg") or f"A API não respondeu {acao} (erro {response.status_code})."}

# =================================================================================================================================================================
# Abrir o processo no SEI (Processos SEI e consulta de férias)
# =================================================================================================================================================================

def buscar_link_processo_service(processo):
    """LinkAcesso do processo no SEI, que a tela abre numa janela pop-up."""

    try:
        # Consulta o processo na API do SEI para pegar o link de acesso
        response = requisicao_consultar_processo("06630", processo)
        dados = response.json() if response.content else {}

        if dados.get("status") != "success":
            logging.error(f"A API do SEI não retornou sucesso ao consultar o protocolo {processo}: {dados.get('message')}")
            return {"status": "error", "message": "Não foi possível consultar o protocolo no SEI."}

        link = (dados.get("data") or {}).get("LinkAcesso")

        if not link:
            return {"status": "error", "message": "Link do processo não encontrado."}

        return {"status": "success", "link": link}

    except Exception as e:
        logging.error(f"Erro ao recuperar o link do processo: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao recuperar o link do processo."}

# =================================================================================================================================================================
# Processos SEI e vínculos
# =================================================================================================================================================================

def buscar_processos_sei_service(page=1, page_size=10, query="", atribuicao="", ordenar="", direcao=""):
    """Processos SEI da SUFOP, com a busca, o filtro de atribuição, a ordem e a paginação resolvidos pela API."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_processos_sei",
            params={
                "page": page,
                "page_size": page_size,
                "query": query,
                "atribuicao": atribuicao,
                "ordenar": ordenar,
                "direcao": direcao,
            },
        )

        return _resposta_da_api(response, "à busca dos processos SEI")

    except Exception as e:
        logging.error(f"Erro ao buscar processos SEI: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar os processos SEI."}

def verificar_vinculos_por_cpf_service(cpf):
    """Vínculos do servidor pelo CPF, com o processo de férias de cada um. Modais "Criar processo" e de cadastro."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/verificar_vinculos_por_cpf",
            params={"cpf": cpf},
        )

        return _resposta_da_api(response, "à verificação dos vínculos")

    except Exception as e:
        logging.error(f"Erro ao verificar vínculos por CPF: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao verificar os vínculos do servidor."}

def criar_processo_sei_service(dados, usuario_id):
    """
    Abre no SEI, na SUFOP, o processo de férias do vínculo escolhido, inclui nele o ofício de férias regulamentares e o
    liga ao vínculo na API. Botão "Criar" do modal "Criar processo".
    """

    try:
        cpf = dados["cpf"]
        vinculo = dados["vinculo"]
        nome = dados["nome"]
        cargo = dados["cargo"]
        lotacao = dados["lotacao"]

        # Abre o processo na SUFOP
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sei_api/gerar_procedimento",
            json={
                "IdUnidade": "06630",
                "Procedimento": {
                    "IdTipoProcedimento": "217",
                    "Especificacao": f"FÉRIAS - {nome} - VÍNCULO {vinculo}".strip(),
                    "Assuntos": [],
                    "NivelAcesso": "0",
                },
            },
        )
        resposta = response.json() if response.content else {}

        if resposta.get("status") != "success":
            logging.error(
                f"A API do SEI não gerou o processo de férias do vínculo {vinculo}: {resposta.get('message')} {resposta.get('traceback')}"
            )
            return {"status": "error", "message": "Não foi possível criar o processo no SEI."}

        processo = (resposta.get("data") or {}).get("ProcedimentoFormatado")

        if not processo:
            return {"status": "error", "message": "O SEI não devolveu o número do processo criado."}

        # Ofício de férias regulamentares, nas seções do modelo de ofício da SUFOP: o SEI casa o conteúdo pelo nome da
        # seção. O conteúdo vai como HTML, então os dados do servidor são escapados para um apóstrofo ou "&" não quebrar
        # a marcação do documento.
        servidor = html.escape(nome or "")
        documento_cpf = html.escape(cpf or "")
        cargo_servidor = html.escape(cargo or "")
        unidade = html.escape(lotacao or "")

        data_documento = """<br><p class="Tabela_Texto_Alinhado_Direita">Goiânia, data da assinatura eletrônica.</p><br>"""

        endereco_assunto = f"""
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">À Sua Senhoria</p>
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">Sr.(ª) <b>{servidor}</b></p>
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">CPF <b>{documento_cpf}</b>, cargo <b>{cargo_servidor}</b></p>
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">{unidade}</p>
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">Secretaria de Estado da Educação</p>
        <p class="Texto_Alinhado_Esquerda_Espaçamento_Simples">5ª Avenida, n.º 212, Quadra 71, Lote 10, S/C - Setor Leste Vila Nova - Goiânia - GO - CEP 74643-030.</p>
        <br>
        <p class="Tabela_Texto_Alinhado_Esquerda"><b>Assunto: Férias regulamentares - SEDUC Centralizada.</b></p>
        """

        vocativo = """<p class="Texto_Justificado_Recuo_Primeira_Linha">Prezado(a) Servidor(a),</p>"""

        corpo_texto = """
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Com cordiais cumprimentos, a Superintendência de Gestão e Desenvolvimento de Pessoas informa sobre a alteração na autuação e trâmite de processo administrativo comum que trata da concessão de férias regulamentadas pela Lei n.º 13.909, de 25 de setembro de 2001, Lei n.º 20.756, de 28 de janeiro de 2020 e Lei n.º 20.918, de 21 de dezembro de 2020, bem como Decreto n.º 9.802, de 26 de janeiro de 2021.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">A partir do mês de agosto de 2024, os servidores lotados na unidade centralizada da Secretaria de Estado da Educação são responsáveis pela tramitação do seu próprio processo administrativo comum, com o objetivo de requerer férias. Isso significa que cada servidor é responsável pelo seu próprio requerimento de férias, devendo seguir as orientações apresentadas neste ofício.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Esclarece que o servidor detentor de cargo efetivo ou comissionado deve, obrigatoriamente, requerer férias com um período mínimo de 60 (sessenta) dias, tendo em vista que a natureza do cargo ocupado por este servidor obriga que a Gerência de Folha de Pagamento e Registros Funcionais lance a ocorrência de férias no contracheque do servidor um mês antes, conforme disciplina o art. 17, do Decreto n.º 9.802, de 26 de janeiro de 2021, sendo que os requerimentos recebidos em desacordo com o prazo instituído no caput do art. 17 serão retornados à unidade requisitante para adequação.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Já o servidor detentor de cargo temporário poderá requerer férias com um período mínimo de 60 (sessenta) dias, contudo, a ocorrência de férias será lançada apenas no mês de usufruto das férias regulamentadas, portanto, o servidor contratado temporariamente terá até o prazo no calendário de fechamento da folha de pagamento para tramitar seu processo administrativo comum em que requer o usufruto de férias.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Nesse viés, compete a cada servidor lotado na unidade centralizada da Secretaria de Estado da Educação solicitar, mediante requerimento administrativo, autorização da chefia imediata para o usufruto das férias; após a autorização formal da chefia no requerimento, enviar os autos à Supervisão de Folha de Pagamento da Gerência de Folha de Pagamento e Registros Funcionais, unidade SEI SEDUC/SUFOP-06630, para trâmites finais de lançamento da ocorrência de afastamento no Sistema de Recursos Humanos do Estado de Goiás - RHNet, bem como lançamento da rubrica no contracheque do servidor.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Assim, de forma a facilitar o procedimento de autuação de processo administrativo comum, a Superintendência de Gestão e Desenvolvimento de Pessoas informa que irá autuar um processo individual para cada servidor, ficando a cargo desta unidade administrativa informar a cada unidade administrativa da Centralizada os números de processos gerados.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Salienta que o servidor deverá salvar o número do processo administrativo comum, tendo em vista que deverá usar o mesmo processo para os requerimentos de férias no futuro.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Dito isso, as chefias imediatas dos servidores deverão manter o controle e fiscalização dos requerimentos administrativos de férias, visando evitar transtornos causados por vários afastamentos ao mesmo tempo, sendo que a Superintendência de Gestão e Desenvolvimento de Pessoas sugere que em período de usufruto de férias, sempre tenha um servidor apto a substituir o servidor afastado.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Essa medida será adotada, visando otimizar o serviço e análise dos processos administrativos que tratam de férias, de forma a evitar transtornos para o servidor e para este departamento, portanto, informa que a partir da assinatura da carta de férias pelas chefias e departamento responsáveis, o período de usufruto de férias não poderá ser alterado, sendo de total responsabilidade do servidor a análise e escolha do período correto de afastamento para férias.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Nesse segmento, apenas em caso de <u>emergência pública, calamidade pública, comoção interna, convocação para júri, serviço militar ou eleitoral, licença para tratamento da saúde prejudicada, licença-maternidade ou licença-paternidade</u> poderá ensejar a suspensão das férias em usufruto, ou seja, qualquer outro tipo de afastamento que não esteja no rol mencionado anteriormente, não configura suspensão de férias já concedida.</p>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">A Superintendência de Gestão e Desenvolvimento de Pessoas conta com a compreensão de todos e informa que se encontra disponível para sanar toda e qualquer dúvida que surja, sendo que seu atendimento pode ser presencial das 8h às 18h, e por telefone pelo número (62) 3220-9588.</p>
        <br>
        <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15">Respeitosamente,</p>
        <br><br><br>
        <p class="Tabela_Texto_Centralizado"><b>HUDSON AMARAU DE OLIVEIRA</b></p>
        <p class="Tabela_Texto_Centralizado">Superintendente de Gestão e Desenvolvimento de Pessoas</p>
        <br><br>
        """

        # Falha no ofício não desfaz o processo já criado: vira pendência na mensagem.
        try:
            # A mesma base do gerar_procedimento: com bases diferentes, o documento seria criado num SEI que não tem o
            # processo recém-gerado.
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento",
                json={
                    "IdUnidade": "06630",
                    "Documento": {
                        "Interessados": [{"Nome": nome}],
                        "IdProcedimento": str(processo),
                        "Tipo": "G",
                        "IdSerie": "290",
                        "Descricao": "",
                        "NivelAcesso": "0",
                        "Remetente": {"Nome": "PSGDP"},
                        "ConteudoSecoes": [
                            {"Nome": "Data do Documento", "Conteudo": data_documento},
                            {"Nome": "Endereçamento-Vocativo-Destinatario", "Conteudo": ""},
                            {"Nome": "Endereçamento-assunto", "Conteudo": endereco_assunto},
                            {"Nome": "Vocativo", "Conteudo": vocativo},
                            {"Nome": "Corpo do Texto", "Conteudo": corpo_texto},
                        ],
                    },
                },
            )
            resposta = response.json() if response.content else {}
            documento = (resposta.get("data") or {}).get("DocumentoFormatado") if resposta.get("status") == "success" else None

            if resposta.get("status") != "success":
                logging.error(
                    f"A API do SEI não incluiu o ofício no processo {processo}: {resposta.get('message')} {resposta.get('traceback')}"
                )

        except Exception as e:
            documento = None
            logging.error(f"Erro ao incluir o ofício de férias no processo {processo}: {e}\n{traceback.format_exc()}")

        # Liga o processo ao vínculo do servidor na API; reenviar o mesmo processo devolve sucesso. A falha também vira
        # pendência, porque o processo já existe no SEI.
        try:
            response = requests_session.post(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/vincular_processo",
                json={"processo": processo, "cpf": cpf, "vinculo": vinculo, "usuario_id": usuario_id},
            )
            vinculado = _resposta_da_api(response, "à vinculação do processo")

        except Exception as e:
            vinculado = {"status": "error", "message": "Erro ao vincular o processo ao servidor."}
            logging.error(f"Erro ao vincular o processo ao servidor: {e}\n{traceback.format_exc()}")

        pendencias = []

        if not documento:
            pendencias.append("o ofício não pôde ser incluído")

        if vinculado.get("status") != "success":
            pendencias.append(f"o servidor não foi vinculado ({vinculado.get('message')})")

        return {
            "status": "success",
            "processo": processo,
            "documento": documento,
            "message": (
                f"Processo {processo} criado no SEI, mas {' e '.join(pendencias)}. "
                "Resolva a pendência antes de cadastrar as férias."
            ) if pendencias else (
                f"Processo {processo} criado no SEI com o ofício {documento} "
                "e vinculado ao servidor. Ele entra na lista no próximo \"Atualizar\"."
            ),
        }

    except Exception as e:
        logging.error(f"Erro ao criar o processo no SEI: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro no servidor ao criar o processo."}

# =================================================================================================================================================================
# Cadastro de férias
# =================================================================================================================================================================

def buscar_dados_ferias_por_processo_service(processo):
    """Servidor e períodos aquisitivos do vínculo ligado ao processo."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_dados_ferias_por_processo",
            params={"processo": processo},
        )

        return _resposta_da_api(response, "à busca dos dados do processo")

    except Exception as e:
        logging.error(f"Erro ao buscar dados das férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados das férias."}

def buscar_parcelas_lancadas_service(cpf, vinculo, inicio_aquisitivo, fim_aquisitivo):
    """Parcelas do período aquisitivo já lançadas no RHNet, que o modal de cadastro mostra bloqueadas."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_parcelas_lancadas",
            params={
                "cpf": cpf,
                "vinculo": vinculo,
                "inicio_aquisitivo": inicio_aquisitivo,
                "fim_aquisitivo": fim_aquisitivo,
            },
        )

        return _resposta_da_api(response, "à busca das parcelas lançadas")

    except Exception as e:
        logging.error(f"Erro ao buscar parcelas já lançadas: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as parcelas já lançadas."}

def cadastrar_ferias_service(dados, usuario_id):
    """Cadastra na API um período aquisitivo com as suas parcelas de gozo."""

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/cadastrar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        return _resposta_da_api(response, "ao cadastro das férias")

    except Exception as e:
        logging.error(f"Erro ao cadastrar férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao cadastrar férias."}

# =================================================================================================================================================================
# Consulta e edição de férias
# =================================================================================================================================================================

def buscar_ferias_cadastradas_service(page=1, page_size=10, query="", ano="", status="", ordenar="", direcao=""):
    """Férias cadastradas, com a busca, os filtros de ano e de status, a ordem e a paginação resolvidos pela API."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_ferias_cadastradas",
            params={
                "page": page,
                "page_size": page_size,
                "query": query,
                "ano": ano,
                "status": status,
                "ordenar": ordenar,
                "direcao": direcao,
            },
        )

        return _resposta_da_api(response, "à busca das férias cadastradas")

    except Exception as e:
        logging.error(f"Erro ao buscar férias cadastradas: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as férias cadastradas."}

def editar_ferias_service(dados, usuario_id):
    """
    Reescreve na API um período aquisitivo: a parcela com id é atualizada, a sem id é criada e a que não veio é excluída.
    Com "simular", a API só confere e devolve as parcelas afetadas, sem gravar.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/editar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        return _resposta_da_api(response, "à edição das férias")

    except Exception as e:
        logging.error(f"Erro ao editar o cadastro de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao editar o cadastro de férias."}

# =================================================================================================================================================================
# Automações
# =================================================================================================================================================================

def listar_automacoes_service(ids=None, referencia=""):
    """
    Parcelas na esteira, com o JSON `automacoes` e os botões de cada uma, na `referencia` pedida ("todas", "10/2026"...) ou
    na padrão. `ids` traz só essas, em qualquer referência: a etapa relê o registro antes de agir.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/listar_automacoes",
            params={"ids": ",".join(str(item) for item in ids or []), "referencia": referencia},
        )

        return _resposta_da_api(response, "à busca das automações")

    except Exception as e:
        logging.error(f"Erro ao listar as automações de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as automações de férias."}

def salvar_automacao_service(solicitacao_id, etapa, registro, usuario_id):
    """
    Grava na API o registro de uma etapa da esteira; a API calcula o status e recusa a etapa que não age no status atual,
    para dois usuários não executarem a mesma etapa.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/salvar_automacao",
            json={
                "id": solicitacao_id,
                "etapa": etapa,
                "registro": registro,
                "usuario_id": usuario_id,
            },
        )

        return _resposta_da_api(response, "à gravação da automação")

    except Exception as e:
        logging.error(f"Erro ao salvar a automação de férias: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao salvar o resultado da automação."}
