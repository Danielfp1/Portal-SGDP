# Licença Prêmio — Despacho SUPLIC

**Status:** implementado (preview editável e inclusão no SEI via **Elaborar despacho** → **Visualizar** → **Incluir no SEI**). Nos status 1 e 7 o modal recomenda o modelo e deixa o analista trocar no select. No status 8 o servidor escolhe o concessório e o analista não troca. **Visualizar** preenche os `@placeholders@` com dados do vínculo, do ranking e, no concessório do status 8, das colunas do processo.  
**Data:** 21/09/2026

Documento: **DESPACHO — Encaminhamento concomitante GEMOS e CORSET** (unidade SUPLIC, status Análise SUPLIC). Não confundir com o Despacho Concessório (quinquênios/licenças concedidos) do fluxograma.

## Fluxo implementado

Na página **Análise** (status `1` / Análise SUPLIC, `7` / Indeferido e `8` / Despacho Concessório), depois do vínculo:

1. O botão **Elaborar despacho** abre o modal **Despacho**. Nos status 1 e 7 o primeiro campo é **Modelo do despacho** (todas as opções SUPLIC). Ao abrir, o Portal chama `POST /sistema_de_licenca_premio/recomendar_template_despacho` (BFF da API) e a opção recomendada já vem selecionada. O modal não mostra o motivo da recomendação. Abaixo: **Início do gozo** (obrigatório se o modelo escolhido for concessório). No status 8 o select e o campo de data somem. O passo 1 mostra em texto o modelo recomendado, a data de `ProcessoLP.data_inicial_gozo` e a quantidade de `ProcessoLP.qtd_meses_concedido`. O que não estiver no banco aparece como “não informado”. Sem ranking a recomendação não é um concessório: **Visualizar** para e pede para corrigir o vínculo. Requerimento e ficha já gravados no JSON aparecem só com link **Abrir no SEI** (sem select). Se faltar algum, o select lista documentos deste processo — ou **Informar número…**. Na prorrogação, o concessório anterior é número digitado (outro processo). O header mostra **Processo:** e o número abaixo do título (clique abre o SEI). Não há campo editável de quantidade de meses nem de documento da CRE nem segunda busca de CPF/vínculo.
2. **Visualizar** chama `POST /sistema_de_licenca_premio/preview_despacho` (mesmo gate SUPLIC). Nos status 1 e 7 o `template_id` é o **atual** do select e o início do gozo é o do modal. No status 8 o Portal ignora o `template_id` enviado e usa o recomendado pela API; data e meses saem de `data_inicial_gozo` e `qtd_meses_concedido` em `tokens_teor_despacho`. O Portal monta o HTML a partir do mapa `id` → arquivo em Z: (`montar_conteudo_secoes_despacho_suplic`) e devolve as seções. `id` inválido → HTTP 400. O preview **não** inclui documento no SEI; só consulta `LinkAcesso` dos eventos citados. Fechar ou **Voltar** também não inclui documento.
3. O mesmo modal troca para o passo de preview: duas áreas `contenteditable` (Endereçamento e Corpo). Fora da casca de revisão, Times 12 pt e o link `#0563c1`. A casca (Inter 11 pt e cores) vale para os três concessórios e para o encaminhamento GEMOS e CORSET. O bloco de assinatura continua só nos três concessórios. O analista pode editar o HTML. Clique no número do evento abre o `LinkAcesso` em nova aba (o `contenteditable` sozinho não segue `<a>`). **Citar documento** (ícone SEI ao lado do select + **Inserir**) coloca o número como âncora com `LinkAcesso` no editor focado (senão no Corpo), sem classe de revisão. No concessório essa âncora fica só sublinhada, sem `#0563c1`. O select usa os eventos preenchidos do `eventos_json` e o requerimento do passo 1. Sem a árvore inteira do processo.
4. **Incluir no SEI** envia `salvar_dados_despacho` com `conteudo_secoes` das áreas editadas. No concessório o botão fica desabilitado enquanto existir `lp-revisao-pendente` no editor. Desligar **Cores da revisão** não libera o botão. Editar o trecho tira a classe e libera. O browser manda uma cópia sem `lp-revisao-sistema` e sem `lp-revisao-pendente`; se o envio falhar, o editor aberto fica como está. No status 8 o BFF grava no payload o `template_id` recomendado antes de chamar a API. A API LP persiste `ProcessoLP` + `RegistroInteressados`, inclui o documento no SEI e grava a chave da etapa (`evento_despacho_suplic` no status 1, `evento_despacho_indeferido` no 7, `evento_despacho_concessorio` no 8) — **transação** com os eventos mínimos gravados antes da inclusão. Status 8 recusa sem `evento_requerimento` e `evento_ficha_analise`; prorrogação também sem o concessório anterior. 409 se a chave da etapa já existir (não bloqueia por `evento_despacho_suplic` nos status 7 e 8).
5. **Não** altera `status_id`.
6. Flash de sucesso inclui **link clicável** para o documento (`link_documento` retornado pelo SEI). Volta à listagem, onde a ação passa a **Assinar despacho**.

Detalhes da tela e validação dos números de documento: [ficha-de-analise.md](ficha-de-analise.md) e [processos-atribuidos-a-mim.md](processos-atribuidos-a-mim.md). Encaminhamento: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

## Contexto técnico

| Item | Valor |
|------|--------|
| Catálogo SUPLIC (select) | `encaminhamento_gemos_corset`, `prorrogacao_sem_saldo` (rótulo **Ciência à CRE (sem saldo)**), `ciencia_sem_direito` (rótulo **Ciência à CRE (sem licença a usufruir)**), `concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao`, `indeferido_professor`, `indeferido_administrativo`. Conclusivo SGDP (`despacho_sgdp_conclusivo.html`, unidade `15916`) **não** entra neste modal |
| Recomendação | `POST /api/sistema_de_licenca_premio/recomendar_template_despacho` — spec: [`recomendar-template-despacho.md`](../../../sgdp/docs/licenca-premio/recomendar-template-despacho.md) |
| Tokens do teor | `POST /api/sistema_de_licenca_premio/tokens_teor_despacho` — spec: [`tokens-teor-despacho.md`](../../../sgdp/docs/licenca-premio/tokens-teor-despacho.md). Sem HTML. Chamado no **Visualizar**, não ao abrir o modal |
| Template (runtime) | `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\` + arquivo do `template_id` (`ARQUIVOS_TEMPLATE_DESPACHO_SUPLIC` em `despacho_suplic.py`) |
| Template (git) | [`templates/despacho_suplic_licenca_premio.html`](templates/despacho_suplic_licenca_premio.html) e os demais `templates/despacho_suplic_*.html` — cópia versionada; sincronizar com Z: ao alterar o HTML |
| Template ciência à CRE (sem saldo) | Runtime: `Z:\...\templates-sei\despacho_suplic_prorrogacao_sem_saldo.html`. Git: [`templates/despacho_suplic_prorrogacao_sem_saldo.html`](templates/despacho_suplic_prorrogacao_sem_saldo.html). `id`: `prorrogacao_sem_saldo`. Rótulo do select: **Ciência à CRE (sem saldo)**. O HTML ainda fala em “solicitando a prorrogação”. Recomendado quando já usufruiu todas (`meses_adquiridos > 0`) |
| Template ciência à CRE (sem licença a usufruir) | Runtime: `Z:\...\templates-sei\despacho_suplic_ciencia_sem_direito.html`. Git: [`templates/despacho_suplic_ciencia_sem_direito.html`](templates/despacho_suplic_ciencia_sem_direito.html). `id`: `ciencia_sem_direito`. Rótulo do select: **Ciência à CRE (sem licença a usufruir)**. Recomendado quando `meses_adquiridos = 0` |
| Template concessório professor | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_professor.html`. Git: [`templates/despacho_suplic_concessorio_professor.html`](templates/despacho_suplic_concessorio_professor.html). `id`: `concessorio_professor` |
| Template concessório administrativo | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_administrativo.html`. Git: [`templates/despacho_suplic_concessorio_administrativo.html`](templates/despacho_suplic_concessorio_administrativo.html). `id`: `concessorio_administrativo` |
| Template concessório de prorrogação | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_prorrogacao.html`. Git: [`templates/despacho_suplic_concessorio_prorrogacao.html`](templates/despacho_suplic_concessorio_prorrogacao.html). `id`: `concessorio_prorrogacao` |
| Template indeferido professor | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_professor.html`. Git: [`templates/despacho_suplic_indeferido_professor.html`](templates/despacho_suplic_indeferido_professor.html). `id`: `indeferido_professor` |
| Template indeferido administrativo | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_administrativo.html`. Git: [`templates/despacho_suplic_indeferido_administrativo.html`](templates/despacho_suplic_indeferido_administrativo.html). `id`: `indeferido_administrativo` |
| Template conclusivo SGDP (unidade `15916`; **não** é SUPLIC) | Runtime: `Z:\...\templates-sei\despacho_sgdp_conclusivo.html`. Git: [`templates/despacho_sgdp_conclusivo.html`](templates/despacho_sgdp_conclusivo.html). Spec: [despacho-sgdp.md](despacho-sgdp.md) |
| Montagem HTML | `Portal-SGDP/app/services/sistema_de_licenca_premio/despacho_suplic.py` (replace `@…@`) + `teor_despacho_suplic.py` (listas `<p>…</p>`) |
| Quem lê Z: | **Só o Portal** — a API não tem acesso à pasta Z |
| Inclusão SEI | **Só via API** (`sei_api` / namespace LP), com JWT repassado (`_headers_sei`) |
| Preview (sem SEI) | `POST /sistema_de_licenca_premio/preview_despacho` (só Portal) |
| Link do documento (citação) | `POST /sistema_de_licenca_premio/get_link_documento` com `"inline": true` (sem flash/reload) |
| Link do processo (header) | `POST /sistema_de_licenca_premio/get_link_processo` com `"inline": true` (sem flash/reload) |
| Endpoint inclusão | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` (BFF Portal correspondente) |
| `IdUnidade` | `12479` (SEDUC/SUPLIC-12479) |
| `IdSerie` | `291` (Despacho) |
| `NivelAcesso` | `0` (público) |
| `NomeArvore` | Nos três concessórios (`concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao`): `Concessório`. A série continua **Despacho**, e a árvore mostra **Despacho Concessório**. Nos demais modelos deste modal o campo fica omitido e a árvore mostra só **Despacho** |
| Seções | `Endereçamento-assunto` (placeholders) + `Corpo do Texto` (template em Z: com tokens preenchidos no Visualizar); `Data do Documento` e `Nome e cargo/função do servidor` vazios (SEI preenche assinatura) |
| Chave em `eventos_json` | Status 1: `evento_despacho_suplic`. Status 7: `evento_despacho_indeferido`. Status 8: `evento_despacho_concessorio`. Valor = `DocumentoFormatado` retornado pelo SEI |

### Placeholders do template (Endereçamento-assunto)

| Placeholder | Origem |
|-------------|--------|
| `@cpf@` | CPF formatado (`buscar_dados_do_servidor`) |
| `@cargo@` | Mesmo texto do card da ficha: descrição crua de `cargo_atual` mais a letra de `nivel_salarial`. `H-I`, `I-I` e `J-I` viram `H`, `I` e `J`. O sufixo final ` - ` com só o número da lei sai: `Agente Administrativo Educacional Técnico - 22.493` com `J` → `Agente Administrativo Educacional Técnico, Nível "J"`. `Professor - IV` com letra `G` → `Professor, Classe IV, Nível "G"`. `Professor Assistente A` com `H` → `Professor Assistente, Nível "A", Referência "H"`. Apoio com `H` termina em `Referência "H"`. Sem letra, não entra `Nível` nem `Referência` no fim. A escolha do modelo professor ou administrativo continua na descrição crua |
| `@funcao@` | `funcao` da modulação vigente, sem código. Linha `Função:` logo abaixo de `Cargo:`, com a mesma marcação daquela linha, inclusive o ponto quando a linha do cargo já tem ponto. Sem função, o parágrafo sai do HTML |
| `@lotacao@` | `lotacao` dos dados do servidor |
| `@assunto@` | fixo `Licença-prêmio` |
| `@nome_analista@` | nome do analista logado (`session["servidor"]["nome"]` no Portal), em maiúsculas na assinatura |
| `@nome_interessado@` / `@nome_servidor@` | Marcadores **do template da série Despacho no SEI** (não estão no HTML em Z:). Resolvidos enviando `Interessados: [{"Nome": "<nome do vínculo>"}]` no `incluir_documento` (API LP) |
| `@evento_requerimento@` | número do passo 1 do modal (vazio se o HTML não usar) |
| `@evento_ficha@` | `eventos_json.evento_ficha_analise` se preenchido; senão vazio para o analista completar no preview |
| `@nome_cre@` | Destino depois de "à" no indeferido e nas ciências à CRE. CRE de cidade: `Coordenação Regional de Educação de` + nome curto. Centralizada: `unidade de lotação` + nome da lotação; sem nome, só `unidade de lotação` |
| `@vinculo@` | número RH do vínculo (`Vinculo.vinculo`) |
| `@cre@` | Nome curto da regional: tira o prefixo `CRE-` ou `CRE `. Centralizada permanece `Centralizada`. Sem regional, `-`. A linha é `CRE: @cre@`, sem ponto. Entre Vínculo e Lotação no concessório e no encaminhamento GEMOS/CORSET. Na ciência sem licença a usufruir, depois de Função e antes de Lotação. No preview dos três concessórios e do encaminhamento o valor entra azul. Nos outros modelos sai como texto comum |

O modelo **Encaminhamento GEMOS e CORSET** (`despacho_suplic_licenca_premio.html`) pede manifestações prévias à Gerência de Modulação dos Servidores e à Corregedoria Setorial. O corpo tem RELATÓRIO, MANIFESTAÇÃO e ENCAMINHAMENTO, nas classes do SEI. O endereçamento segue o concessório: CPF, cargo, função, vínculo, CRE, lotação e assunto. Sem função, a linha sai. A assinatura do corpo é `@nome_analista@` (nome do analista logado, em maiúsculas) e o cargo Analista. Gerente e Superintendente não assinam este modelo. Corresponde ao documento **DESPACHO — Encaminhamento concomitante GEMOS e CORSET** do [fluxograma](fluxograma-processo.md). Os demais modelos do select usam o HTML correspondente em Z:. Não confundir com o `despacho_suplic` do **Cadastro de Processos** (fluxo distinto). Não incluir `DESPACHO Nº…` nem bloco de assinatura eletrônica no HTML — o SEI gera número e assinatura.

O perfil usa a mesma regra do concessório: `tipo_cargo` `Prof` ou `Professor`, ou a palavra `professor` no cargo, segue o magistério (Lei nº 13.909/2001, modulação, carga horária por turno, contratação de servidor substituto). Qualquer outro cargo segue o administrativo (Lei nº 10.460/1988, lotação, atribuições e turno, continuidade dos serviços). O sexo (`F`/`M`) flexiona servidor, lotado, interessado, acusado e modulado, na cor do texto. Sem sexo, fica a forma com (a). A frase “aplicável ao professor” não flexiona. No administrativo, “aplicável ao servidor administrativo” flexiona.

No relatório, a pessoa postula Licença-Prêmio e o requerimento do modal vira âncora. A ficha, quando já está no processo, vira a âncora dos documentos pessoais. Sem ficha, esse número fica vazio e **Incluir no SEI** segue habilitado. Sem nome, CPF, cargo, vínculo ou requerimento, o visualizar para e informa qual falta. Sem função, sai a oração da função. Sem lotação, sai a oração da lotação. CRE de cidade: “lotado em [lotação], da Coordenação Regional de Educação de [nome]”. CRE Centralizada: “lotado na unidade de lotação [nome]”. CRE vazia, fora a Centralizada: “da Coordenação Regional de Educação de jurisdição”. Professor com função: “modulado na função”. Administrativo com função: “em exercício da função”. A função entra sem código.

A manifestação cita o débito com o erário entre os pressupostos e não abre terceira unidade. Os itens (ii) e (iii) da GEMOS são comuns (absorção pelo quadro e déficit já existente). O (i) e o (iv) seguem o perfil e fecham a lista no (iv), com ponto. Os quatro quesitos da Corregedoria Setorial permanecem os do texto acordado, e o (iv) também fecha com ponto. A data é “Goiânia, data da assinatura eletrônica.”

Há o HTML de **ciência à CRE** (`despacho_suplic_prorrogacao_sem_saldo.html`, `id` `prorrogacao_sem_saldo`): usa-se quando já usufruiu todas (`meses_adquiridos > 0` e `meses_usufruidos >= meses_adquiridos`, ou padrão 1º usufruído + 2º e 3º `INTERROMPIDO`). O analista pode escolher outro.

Há o HTML de **ciência à CRE sem licença a usufruir** (`despacho_suplic_ciencia_sem_direito.html`, `id` `ciencia_sem_direito`): servidor que **nunca adquiriu meses** (`RankingLP.meses_adquiridos = 0`). O Elaborar despacho **recomenda** esse `id` nesse caso; não reutiliza `prorrogacao_sem_saldo` (esse teor fala em prorrogação e em “usufruiu todas”). Sem ranking no vínculo, o motor continua em GEMOS/CORSET — não dá para afirmar ausência de direito. Encaminhar à CRE continua no botão Encaminhar; incluir este despacho **não** chama `enviar_processo`.

**Prorrogação vs pedido comum.** Prorrogação é só quem **já está gozando** LP no dia do Elaborar despacho e pede para continuar o período. Quem já usufruiu no passado e abre processo novo, sem gozo em vigor, é **LP comum** — o mesmo `id` `prorrogacao_sem_saldo` entra, com `sinais.esta_gozando` falso e motivo de “já usufruiu todas”. O HTML ainda diz “Requerimento de prorrogação” / “solicitando a prorrogação”; o rótulo do select (**Ciência à CRE (sem saldo)**) e o motivo da API distinguem o caso até a SUPLIC mandar outro texto. Quem tem `meses_adquiridos = 0` não entra nesse `id`.

O teor usa placeholders preenchidos no **Visualizar** com os quinquênios e os meses **daquele** vínculo. Sem quinquênio interrompido, `@trecho_interrompidos@` fica vazio e some a oração *sendo que o(s) … foram interrompidos…*.

Placeholders extras no HTML **sem saldo** (corpo): `@link_acesso@` + `@evento_requerimento@` no requerimento (mesma âncora SEI dos concessórios), `@nome_cre@`, `@quinquenios_usufruidos_ordinais@`, `@meses_usufruidos_extenso@`, `@trecho_interrompidos@`. Rodapé: `@nome_analista@` + Analista; linhas Ciente / Data para ciência na CRE.

No HTML **sem licença a usufruir**, o primeiro parágrafo troca “usufruiu todas” por “não possui Licença-prêmio a usufruir nesta Pasta”. Tokens: `@link_acesso@`, `@evento_requerimento@`, `@nome_cre@` (nome curto da regional) e `@nome_analista@`. **Não** usa `@quinquenios_usufruidos_ordinais@`, `@meses_usufruidos_extenso@`, `@trecho_interrompidos@`, `@inicio_gozo@`, `@qtd_meses@` nem `@periodos@`. Casca, Lei nº 20.757/2020 e encaminhamento à CRE iguais à irmã. `inicio_gozo` fica oculto (não é concessório).

| Placeholder | Origem |
|-------------|--------|
| `@link_acesso@` | Mesmo `LinkAcesso` do requerimento usado nos concessórios |
| `@quinquenios_usufruidos_ordinais@` | API `tokens_teor_despacho` — ordinais com `usufruida` no estilo Access `textoCompleto` (ex.: `1º (primeiro)`). Vazio se nenhum |
| `@meses_usufruidos_extenso@` | API — `RankingLP.meses_usufruidos` (ex.: `03 (três) meses`). Vazio sem ranking |
| `@trecho_interrompidos@` | Portal: se a API trouxer ordinais interrompidos, `", sendo que o(s) … quinquênio(s) foram interrompidos … ficha de análise evento {evento_ficha}"`; senão string vazia |

Há três HTML de **despacho concessório** (unidade `12479`). Nos status 1 e 7 entram no select. No status 8 o select some e o servidor usa a recomendação: vínculo em gozo → `concessorio_prorrogacao`; senão `tipo_cargo` Prof ou cargo com `Professor` → `concessorio_professor`; senão `concessorio_administrativo`. Sem ranking a recomendação não é concessório e o Visualizar não gera HTML. `evento_despacho_concessorio` no JSON **não** escolhe o modelo — só cita o concessório anterior no teor (número de outro processo).

`concessorio_administrativo` e `concessorio_professor` usam o corpo com RELATÓRIO, MANIFESTAÇÃO, CONCLUSÃO, ENCAMINHAMENTO e DECISÃO, nas classes do SEI (`Item_Nivel1`, texto justificado, assinatura centralizada). O administrativo cita a Lei nº 10.460/1988; o professor, a Lei nº 13.909/2001. A secretária no texto é Aparecida de Fátima Gavioli Soares Pereira. O sexo do servidor (`F`/`M` em `buscar_dados_do_servidor`) flexiona servidora/servidor; sem sexo, fica servidor(a). A lista traz só quinquênio não usufruído e não interrompido. `@trecho_afastamentos@` olha os quinquênios ainda não usufruídos: só `SUSPENSO - ADQUIRIDO` fala em suspensão; só `INTERROMPIDO` fala em interrupção; os dois juntos falam em suspensão e interrupção; todos `ADQUIRIDO` dizem que não houve afastamento. Quinquênio já usufruído não muda esse trecho. `@de_interessado@` e `@trecho_restaram@` continuam no mesmo parágrafo. Meses e períodos de fruição, nos status 1 e 7, usam `qtd_meses_concedido` gravado na ficha quando o número é maior que zero; vazio ou zero segue o saldo do ranking. A data continua a do modal. No status 8, meses e data saem de `qtd_meses_concedido` e `data_inicial_gozo`. No administrativo, `gera_contrato` desmarcado escreve “não demanda contratação temporária”; marcado, “demanda”. O professor não leva essa frase. CRE vazia vira “de jurisdição”. CRE Centralizada, no encaminhamento (`@destino_cre@`) e no parágrafo de regularidade formal (`@trecho_intermedio@`), cita a unidade de lotação; sem nome, fica só “unidade de lotação”. CRE de cidade mantém “de jurisdição” nesse parágrafo. Faltando cargo, vínculo, requerimento, quinquênio pendente, meses ou início do gozo, o preview devolve erro e não deixa colchete. A prorrogação continua o HTML anterior.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_concessorio_professor.html` | `CriarDespacho` se `tipoLicenca = "Administrativo"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT; ACATO sem encaminhar à SGDP |
| `despacho_suplic_concessorio_administrativo.html` | demais casos de `CriarDespacho` | Lei nº 20.756 / Art. 290; ACATO e encaminhamento à SGDP |
| `despacho_suplic_concessorio_prorrogacao.html` | `CriarDespachoProrrogacao` (uma variante só) | Requerimento de prorrogação + despacho concessório anterior; ACATO de prorrogação e encaminhamento à SGDP |

Não confundir o concessório de prorrogação com `despacho_suplic_prorrogacao_sem_saldo.html` (ciência à CRE, sem ACATO).

Há dois HTML de **despacho indeferido**, extraídos da função Access `CriarDespachoIndeferido` (unidade `12479`, `despachoNome` vazio — na árvore só **Despacho**). Entram no select; a API recomenda no status 7 (`Indeferido`) conforme `tipo_cargo`. Destino no teor: ciência à CRE (ou Centralizada) e à Supervisão de Cadastro Ativo e Inativo; sem ACATO e sem encaminhamento à SGDP.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_indeferido_professor.html` | `tipoLicenca = "Indeferido"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT (§ 1º a 4º); concurso 2022 / estágio probatório; substituição em regência; Lei 20.918; manifesta-se desfavorável |
| `despacho_suplic_indeferido_administrativo.html` | demais casos da mesma função | Lei nº 20.756 / Art. 290º (§ 1º a 3º, sem § 4º); PSS não vigente / contratações emergenciais; manifesta-se desfavorável |

Não confundir o indeferido com o concessório (ACATO/CONCEDO) nem com a prorrogação sem saldo (ciência à CRE sem indeferimento).

Não confundir nenhum HTML desta spec com o **despacho conclusivo SGDP** (`despacho_sgdp_conclusivo.html`, Access `CriarDespachoFinal`, unidade `15916`, encaminhamento CRE e SUCA). Detalhe: [despacho-sgdp.md](despacho-sgdp.md).

O `@cargo@` do endereçamento e das frases “cargo efetivo de” usa o mesmo texto do card da ficha. Endereçamento inclui `@vinculo@`, a linha `CRE: @cre@` e, quando há função na modulação, a linha `Função:` abaixo do cargo. Corpo do concessório simples: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@inicio_gozo@`; `@quinquenios@` (lista HTML dos períodos **aquisitivos**, `inicio`/`fim` da tabela); bloco ACATO/CONCEDO com `@nome_servidor@`, `@cpf@`, `@qtd_meses@`, `@periodos@` (lista HTML a partir do início do gozo; a primeira fatia fecha o quinquênio já aberto, quando houver; o fim é o mesmo dia somando os meses da fatia, e a seguinte começa no dia seguinte). Nomes da Gerente, Superintendente e Secretária vão literais no HTML, em maiúsculas. Linhas Ciente / Data no final.

`@quinquenios@` e `@periodos@` entram como blocos HTML (parágrafos `- …;` / `; e` / `.`), não como texto simples.

Placeholders extras do concessório (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@nome_servidor@`):

| Placeholder | Origem |
|-------------|------------------|
| `@vinculo@` | `buscar_dados_do_servidor` (`Vinculo.vinculo`) |
| `@trecho_afastamentos@` | Portal: quinquênios não usufruídos. Suspensão, interrupção, as duas, ou nenhum afastamento (`ADQUIRIDO`) |
| `@link_acesso@` | Portal `get_link_documento` / `consultar_documento` no requerimento do modal (`LinkAcesso`), com `&` escapado no `href`. Sem número → `href` vazio. Falha SOAP com número informado → Visualizar devolve erro (não deixa âncora morta). O replace usa o token mais longo primeiro, para não quebrar `@link_acesso_concessorio@` |
| `@evento_requerimento@` | modal (passo 1); fallback API `eventos_json` |
| `@inicio_gozo@` | Status 1 e 7: campo **Início do gozo** do modal, obrigatório no concessório, em `DD/MM/YYYY`. Status 8: `ProcessoLP.data_inicial_gozo`. Sem data no status 8 o token fica no HTML e vira colchete vermelho |
| `@quinquenios@` | Portal `html_lista_quinquenios` a partir da lista da API (período aquisitivo) |
| `@qtd_meses@` | Status 1 e 7: `ProcessoLP.qtd_meses_concedido` quando maior que zero; senão o saldo do ranking (`meses_adquiridos − meses_usufruidos`). Vazio se os dois faltarem. Status 8: `ProcessoLP.qtd_meses_concedido`. Vazio ou 0 no status 8 vira colchete vermelho |
| `@periodos@` | Portal `duracoes_periodos_gozo`, nas listas `html_lista_periodos` (prorrogação) e `html_lista_periodos_fruicao` (administrativo e professor). Status 1 e 7: início do modal + os mesmos meses de `@qtd_meses@`; sem meses → vazio. Status 8: `data_inicial_gozo` + `qtd_meses_concedido`. O fim da fatia é o mesmo dia, somando os meses; a seguinte começa no dia seguinte. Se o quinquênio mais antigo que não está usufruído nem interrompido tem 1 ou 2 em `meses_usufruidos`, a primeira fatia é `3 − meses_usufruidos`, sem passar da quantidade concedida. O restante segue em blocos de 3, e o que não fecha 3 fica na última fatia. Sem quinquênio nessa situação, os blocos de 3 vêm primeiro e o resto fica no fim. Ex.: 7 meses desde 05/01/2027 com 2 meses já usufruídos nesse quinquênio → 05/01/2027 a 05/02/2027, 06/02/2027 a 06/05/2027 e 07/05/2027 a 07/08/2027. Sem quinquênio pela metade, 4 meses desde 01/01/2027 → 01/01/2027 a 01/04/2027 e 02/04/2027 a 02/05/2027. Sem data ou sem meses no status 8 o token fica e vira colchete vermelho. Não usa datas aquisitivas |

Placeholders só do concessório de prorrogação:

| Placeholder | Origem |
|-------------|------------------|
| `@link_acesso_concessorio@` | Portal `get_link_documento` no `evento_despacho_concessorio` da API (mesmo escape e erro SOAP do `@link_acesso@`). Sem número → `href` vazio |
| `@evento_concessorio@` | API `eventos_json.evento_despacho_concessorio` |
| `@quinquenios_ordinais@` | API — mesmos ordinais dos usufruídos (`textoCompleto`) |
| `@periodos_usufruidos@` | vazio (não há fonte de gozos anteriores no ProcessoLP/Quinquenios); o analista completa no preview. Vazio não vira marcação vermelha |

O assunto vivo da API é o mesmo `@assunto@` dos outros concessórios (`Licença-prêmio`).

### Casca de revisão no concessório

A casca (Inter, interruptor, azul `#1e3a5f`) vale para `concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao` e `encaminhamento_gemos_corset`. Os outros modelos deste modal continuam Times 12 pt, com o link `#0563c1` e sem o interruptor. O bloco de assinatura, o colchete vermelho que trava o incluir e o `NomeArvore` `Concessório` continuam só nos três concessórios.

Tipografia desses três HTML e das listas `@quinquenios@` / `@periodos@`: Inter, 11 pt, peso 300. O corpo justificado leva recuo de 2 cm no preview. Assinaturas no estilo centralizado (`Tabela_Texto_Centralizado`), sem negrito no nome da autoridade. O negrito que permanece no HTML — e portanto no SEI — é o de **ACATO**, **CONCEDO**, nome do servidor, valor do assunto e, na prorrogação, `@quinquenios_ordinais@` e `@periodos_usufruidos@`.

No preview, o que o sistema preencheu fica azul-escuro (`#1e3a5f`) e em negrito enquanto **Cores da revisão** está ligado: CPF, cargo, função, vínculo, CRE, lotação, assunto, início do gozo, quantidade de meses, nome do servidor, cada linha de quinquênio, cada linha de período e `@quinquenios_ordinais@` quando houver texto. A classe `lp-revisao-sistema` vai no `<a>` do evento, não num `<span>` por fora. `@link_acesso@` e `@link_acesso_concessorio@` continuam só o endereço. `@token@` que sobrar vira colchete com `lp-revisao-pendente` (vermelho `#e53935`). No status 8, data ou meses ausentes no processo deixam `@inicio_gozo@`, `@qtd_meses@` e `@periodos@` de propósito para cair nesse colchete. **Incluir no SEI** permanece desabilitado enquanto houver essa classe no editor.

O interruptor fica no rodapé, ligado ao abrir o preview, só nesses três modelos. A legenda é: “Azul-escuro: o sistema preencheu. As cores somem ao incluir no SEI.” Desligado, a letra fica preta e o sublinhado do link permanece; ligar de novo devolve a cor do que não foi editado. Editar um trecho azul ou vermelho tira a classe na hora: o trecho fica preto e não volta.

**Incluir no SEI** envia a cópia sem essas classes. O negrito que vinha só da classe some; o `<b>` e o `<strong>` do HTML permanecem. A limpeza é no JavaScript da ficha. Não há segunda limpeza na API.

### Casca no encaminhamento GEMOS e CORSET

O mesmo interruptor e a mesma tipografia do concessório. Azul no preview: nome, CPF, cargo, função, vínculo, CRE, lotação, assunto, regional da frase, número do evento, a lei do perfil, a frase da GEMOS, “modulação” ou “lotação”, e os quesitos (i) e (iv). A concordância (servidor, lotado, interessado, acusado, modulado) fica na cor do texto. No documento incluído, e também com as cores da revisão desligadas, permanece o negrito (`<b>`) do nome, do CPF, da lotação, da Gerência de Modulação dos Servidores e da Corregedoria Setorial, além do assunto no endereçamento. O negrito da lotação vale no endereçamento e na frase do relatório. Ficha ausente não gera colchete vermelho e não desabilita **Incluir no SEI**. Esse modelo não pede bloco de assinatura.

Cargo e endereçamento do indeferido seguem a mesma regra do concessório (texto do card da ficha; linha `Função:` abaixo do cargo quando houver função; `@vinculo@` e `CRE: @cre@` no endereçamento, esta sem a casca azul). Corpo: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@nome_cre@` no encaminhamento. Nomes da Gerente, Superintendente e Secretária vão literais no HTML, em maiúsculas. Linhas Ciente / Data no final.

Placeholders extras do indeferido (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@vinculo@`, `@link_acesso@`, `@evento_requerimento@`):

| Placeholder | Origem |
|-------------|------------------|
| `@nome_cre@` | Destino depois de "à". CRE de cidade: `Coordenação Regional de Educação de` + nome curto. Centralizada: `unidade de lotação` + nome da lotação; sem nome, só `unidade de lotação` |

No Access, `eventoProrrog` e `insertMeses` entram na assinatura da função e **não** no HTML. O número do documento gravado após a inclusão reusa o campo `eventoDespachoConcessorio`.

`@nome_cre@` no indeferido e nas ciências à CRE (`prorrogacao_sem_saldo` e `ciencia_sem_direito`) é o texto inteiro depois de "à": `Coordenação Regional de Educação de …`, ou `unidade de lotação` quando a regional é Centralizada.

### Payload (browser → Portal → API)

No passo **Incluir no SEI**, o browser envia os campos do modal **e** `conteudo_secoes` com o HTML das duas áreas editáveis. O BFF usa esse HTML se Endereçamento e Corpo vierem preenchidos (`conteudo_secoes_editado_ou_none`); senão monta o template como no preview.

```json
{
  "processo": "00000.000000/2026-00",
  "vinculo_id": 12345,
  "evento_requerimento": "12345678",
  "template_id": "encaminhamento_gemos_corset",
  "inicio_gozo": "2026-03-01",
  "conteudo_secoes": [
    {"Nome": "Endereçamento-assunto", "Conteudo": "..."},
    {"Nome": "Corpo do Texto", "Conteudo": "..."},
    {"Nome": "Data do Documento", "Conteudo": ""},
    {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""}
  ]
}
```

Nos status 1 e 7, `inicio_gozo` é obrigatório quando o `template_id` é concessório (`YYYY-MM-DD`). Sem a data, o preview devolve HTTP 400. `template_id` é o valor **atual** do select. No status 8 o BFF descarta o `template_id` e o `inicio_gozo` do browser e usa a recomendação mais `data_inicial_gozo` / `qtd_meses_concedido`. O payload **não** inclui `qtd_meses_solicitado` nem `evento_cre`. Essa chave de CRE saiu de `eventos_json`. O browser envia só Endereçamento e Corpo; o BFF completa as duas seções vazias (data e nome/cargo) antes da API. Citações inseridas no preview vão no HTML do Corpo/Endereçamento (`<a href="{LinkAcesso}" target="_blank" rel="noopener noreferrer">{numero}</a>`).

### Comportamento de erro

- **Rollback:** falha no SEI → nada é gravado no banco.
- **Idempotência:** se `evento_despacho_suplic` já existir → HTTP 409, sem duplicar documento.
- **Acesso negado SEI:** processo precisa estar aberto na unidade `12479`.

```mermaid
flowchart LR
    Rec["API recomendar_template_despacho"] --> Select["Select Modelo"]
    Select --> Campos["Gozo e requerimento"]
    Campos --> Preview["POST preview_despacho"]
    Preview --> Tokens["API tokens_teor_despacho"]
    Tokens --> Html["Portal replace e listas HTML"]
    Html --> Editor["HTML editavel"]
    Editor --> Portal["POST salvar_dados_despacho"]
    Portal --> ApiLp["API LP JWT"]
    ApiLp --> SeiApi["sei_api/incluir_documento"]
    SeiApi --> SEI["SEI SOAP"]
    ApiLp --> Gravar["commit ProcessoLP + evento_despacho_suplic"]
```

### Resposta de sucesso (API)

```json
{
  "status": "success",
  "message": "Despacho gerado e incluído no SEI com sucesso.",
  "evento_despacho_suplic": "12345678",
  "link_documento": "https://sei.service.go.gov.br/..."
}
```

O Portal monta flash `success` com link clicável a partir de `link_documento`.

## Fora de escopo (features futuras)

- Despacho conclusivo SGDP (status 10): [despacho-sgdp.md](despacho-sgdp.md)
- Destino Gabinete no concessório de professor; CRE no indeferido
- Preenchimento de Data do Documento e assinaturas do SEI
- Demais chaves de `eventos_json` da etapa GEMOS (`evento_despacho_gemos`, `evento_anexo_gemos`). Certidão CORSET: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md)
- Preencher `@periodos_usufruidos@` automaticamente (não há IPU / gozos anteriores no banco LP)

## Arquivos no código

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/teor_despacho_suplic.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/tokens_teor_despacho.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/recomendar_template_despacho.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |

## Relacionado

- [Recomendar template de despacho](../../../sgdp/docs/licenca-premio/recomendar-template-despacho.md)
- [Tokens do teor do despacho](../../../sgdp/docs/licenca-premio/tokens-teor-despacho.md)
- [Sync processos SEI](../../../sgdp/docs/licenca-premio/sync-processos-sei.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Encaminhar processo SUPLIC](encaminhar-processo-suplic.md)
- [Despacho conclusivo SGDP](despacho-sgdp.md)
- [Vínculo do interessado](../../../sgdp/docs/licenca-premio/vinculo-interessado.md)
- [Fluxograma do processo](fluxograma-processo.md)
