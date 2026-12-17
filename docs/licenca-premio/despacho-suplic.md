# Licença Prêmio — Despacho SUPLIC

**Status:** implementado (preview editável e inclusão no SEI via **Elaborar despacho** → **Visualizar** → **Incluir no SEI**). Fora do status 8 o modal recomenda o modelo e deixa o analista trocar no select. No status 8 o analista não troca o modelo no select: zero em meses usa sem período e um número maior que zero devolve o concessório. **Visualizar** preenche os `@placeholders@` com dados do vínculo, do ranking e, no concessório, com a data e os meses do modal.  
**Data:** 21/09/2026

Documento: **DESPACHO — Encaminhamento concomitante GEMOS e CORSET** (unidade SUPLIC, status Análise SUPLIC). Não confundir com o Despacho Concessório (quinquênios/licenças concedidos) do fluxograma.

## Fluxo implementado

Na página **Análise**, com processo e vínculo, em qualquer status:

1. O botão **Elaborar despacho** abre o modal **Despacho**. Fora do status 8 o primeiro campo é **Modelo do despacho** (todas as opções SUPLIC). Ao abrir, o Portal chama `POST /sistema_de_licenca_premio/recomendar_template_despacho` (BFF da API) e a opção recomendada já vem selecionada. O modal não mostra o motivo da recomendação. Abaixo: **Início do gozo** (obrigatório se o modelo escolhido for concessório). No status 8 o select some. Com a ação **Aguardando assinatura**, o botão fica oculto. O passo 1 mostra o modelo em texto e os inputs **Início do gozo** e **Meses concedidos**, abertos com a ficha. Zero gravado ou digitado usa `prorrogacao_sem_saldo`, sem data obrigatória e sem bloco. Número maior que zero devolve o concessório (`template_concessorio`) e mantém a data digitada. O servidor não troca esse sem período pelo concessório recomendado enquanto o campo estiver em zero. Sem ranking, o concessório não gera: **Visualizar** pede para corrigir o vínculo. Zero digitado ainda gera o sem período. Requerimento e ficha já gravados no JSON aparecem só com link **Abrir no SEI** (sem select). Se faltar algum, o select lista documentos deste processo — ou **Informar número…**. Na prorrogação, o concessório anterior é número digitado (outro processo). O header mostra **Processo:** e o número abaixo do título (clique abre o SEI). Não há campo editável de quantidade de meses nem de documento da CRE nem segunda busca de CPF/vínculo.
2. **Visualizar** chama `POST /sistema_de_licenca_premio/preview_despacho` (mesmo gate SUPLIC). Fora do status 8 o `template_id` é o **atual** do select e o início do gozo é o do modal. **Visualizar** não grava. No status 8 o preview usa a data e os meses do modal. Zero nesse campo força `prorrogacao_sem_saldo`. Número ou branco usa `template_concessorio`, e o branco no texto cai no saldo do ranking. Com saldo zero, gerar pede um número. O Portal monta o HTML a partir do mapa `id` → arquivo em Z: (`montar_conteudo_secoes_despacho_suplic`) e devolve as seções. `id` inválido → HTTP 400. O preview **não** inclui documento no SEI; só consulta `LinkAcesso` dos eventos citados. Fechar ou **Voltar** também não inclui documento.
3. O mesmo modal troca para o passo de preview: duas áreas `contenteditable` (Endereçamento e Corpo). Fora da casca de revisão, Times 12 pt e o link `#0563c1`. A casca (Inter 11 pt e cores) vale para os três concessórios e para o encaminhamento GEMOS e CORSET. O bloco de assinatura continua só nos três concessórios. O analista pode editar o HTML. Clique no número do evento abre o `LinkAcesso` em nova aba (o `contenteditable` sozinho não segue `<a>`). **Citar documento** (ícone SEI ao lado do select + **Inserir**) coloca o número como âncora com `LinkAcesso` no editor focado (senão no Corpo), sem classe de revisão. No concessório essa âncora fica só sublinhada, sem `#0563c1`. O select usa os eventos preenchidos do `eventos_json` e o requerimento do passo 1. Sem a árvore inteira do processo.
4. **Incluir no SEI** envia `salvar_dados_despacho` com `conteudo_secoes` das áreas editadas. No concessório o botão fica desabilitado enquanto existir `lp-revisao-pendente` no editor. Desligar **Cores da revisão** não libera o botão. Editar o trecho tira a classe e libera. O browser manda uma cópia sem `lp-revisao-sistema` e sem `lp-revisao-pendente`; se o envio falhar, o editor aberto fica como está. No status 8 o BFF grava no payload o modelo resolvido pelo modal (sem período se os meses forem zero; senão `template_concessorio`) antes de chamar a API. **Incluir** grava data e meses só quando diferem da coluna. Meses esvaziado grava vazio, sem copiar o saldo. Fora do status 8, **Incluir** grava a data do concessório só se mudou e não copia o saldo para a coluna. A API LP persiste `ProcessoLP` + `RegistroInteressados`, inclui o documento no SEI e grava a chave. Nos três modelos concessórios o número novo entra em `evento_despacho_concessorio`; fora dos status 7 e 8 o mesmo número também entra em `evento_despacho_suplic`. Nos demais modelos a chave segue o status: `evento_despacho_suplic` fora dos 7 e 8, `evento_despacho_indeferido` no 7, `evento_despacho_concessorio` no 8. No concessório, `data_inicial_gozo` e `qtd_meses_concedido` gravam no mesmo commit do número, depois que o SEI aceita: a data é a do modal (no status 8, a coluna) e os meses são os da ficha ou, com a coluna vazia, o saldo do ranking. Edição do HTML não muda essas colunas. Falha no SEI não grava data, meses nem o número. A ficha não grava o concessório anterior no JSON. Requerimento e ficha seguem no commit anterior à inclusão. O processo precisa estar aberto na SUPLIC. Status 8 recusa sem `evento_requerimento` e `evento_ficha_analise`; prorrogação também sem o concessório anterior. 409 quando o despacho dessa inclusão já existe: no concessório, o bloco preenchido; nos demais, a chave da etapa.
5. **Não** altera `status_id`.
6. Flash de sucesso inclui **link clicável** para o documento (`link_documento` retornado pelo SEI). Volta à listagem. A ação da listagem passa a **Assinar despacho** só nos status 1 e 7, quando a chave da etapa fica preenchida.

Detalhes da tela e validação dos números de documento: [ficha-de-analise.md](ficha-de-analise.md) e [processos-atribuidos-a-mim.md](processos-atribuidos-a-mim.md). Encaminhamento: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

## Contexto técnico

| Item | Valor |
|------|--------|
| Catálogo SUPLIC (select) | `encaminhamento_gemos_corset`, `prorrogacao_sem_saldo` (rótulo **Sem período aquisitivo a usufruir**), `concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao`, `indeferido_professor`, `indeferido_administrativo`, `perda_objeto_aposentadoria` (rótulo **Perda de objeto por aposentadoria**). `ciencia_sem_direito` e `perda_objeto` ficam fora do select. Preview e inclusão recusam esses ids antes do SEI, sem mudar o status. Com `qtd_meses_concedido` = 0, os três concessórios também saem. Conclusivo SGDP (`despacho_sgdp_conclusivo.html`, unidade `15916`) **não** entra neste modal |
| Recomendação | `POST /api/sistema_de_licenca_premio/recomendar_template_despacho` — spec: [`recomendar-template-despacho.md`](../../../sgdp/docs/licenca-premio/recomendar-template-despacho.md) |
| Tokens do teor | `POST /api/sistema_de_licenca_premio/tokens_teor_despacho` — spec: [`tokens-teor-despacho.md`](../../../sgdp/docs/licenca-premio/tokens-teor-despacho.md). Sem HTML. Chamado no **Visualizar**, não ao abrir o modal |
| Template (runtime) | `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\` + arquivo do `template_id` (`ARQUIVOS_TEMPLATE_DESPACHO_SUPLIC` em `despacho_suplic.py`) |
| Template (git) | [`templates/despacho_suplic_licenca_premio.html`](templates/despacho_suplic_licenca_premio.html) e os demais `templates/despacho_suplic_*.html` — cópia versionada; sincronizar com Z: ao alterar o HTML |
| Template ciência à CRE (sem saldo) | Runtime: `Z:\...\templates-sei\despacho_suplic_prorrogacao_sem_saldo.html`. Git: [`templates/despacho_suplic_prorrogacao_sem_saldo.html`](templates/despacho_suplic_prorrogacao_sem_saldo.html). `id`: `prorrogacao_sem_saldo`. Rótulo do select: **Sem período aquisitivo a usufruir**. Gozo em curso escreve prorrogação; sem gozo, concessão. Recomendado quando já usufruiu todas (`meses_adquiridos > 0`) |
| Template ciência à CRE (sem licença a usufruir) | Runtime: `Z:\...\templates-sei\despacho_suplic_ciencia_sem_direito.html`. Git: [`templates/despacho_suplic_ciencia_sem_direito.html`](templates/despacho_suplic_ciencia_sem_direito.html). `id`: `ciencia_sem_direito`. Fora do select. Quem nunca adquiriu meses (`meses_adquiridos = 0`), fora dos status 7 e 8, usa `prorrogacao_sem_saldo` |
| Template concessório professor | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_professor.html`. Git: [`templates/despacho_suplic_concessorio_professor.html`](templates/despacho_suplic_concessorio_professor.html). `id`: `concessorio_professor` |
| Template concessório administrativo | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_administrativo.html`. Git: [`templates/despacho_suplic_concessorio_administrativo.html`](templates/despacho_suplic_concessorio_administrativo.html). `id`: `concessorio_administrativo` |
| Template concessório de prorrogação | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_prorrogacao.html`. Git: [`templates/despacho_suplic_concessorio_prorrogacao.html`](templates/despacho_suplic_concessorio_prorrogacao.html). `id`: `concessorio_prorrogacao` |
| Template indeferido professor | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_professor.html`. Git: [`templates/despacho_suplic_indeferido_professor.html`](templates/despacho_suplic_indeferido_professor.html). `id`: `indeferido_professor` |
| Template indeferido administrativo | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_administrativo.html`. Git: [`templates/despacho_suplic_indeferido_administrativo.html`](templates/despacho_suplic_indeferido_administrativo.html). `id`: `indeferido_administrativo` |
| Template perda de objeto por aposentadoria | Runtime: `Z:\...\templates-sei\despacho_suplic_perda_objeto_aposentadoria.html`. Git: [`templates/despacho_suplic_perda_objeto_aposentadoria.html`](templates/despacho_suplic_perda_objeto_aposentadoria.html). `id`: `perda_objeto_aposentadoria`. Rótulo do select: **Perda de objeto por aposentadoria**. O motor não recomenda. Fora dos concessórios: sem início do gozo e sem bloco de assinatura |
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
| `NomeArvore` | Nos três concessórios (`concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao`): `Concessório`. A série continua **Despacho**, e a árvore mostra **Despacho Concessório**. Em `perda_objeto_aposentadoria`: `Perda de objeto` (a árvore mostra **Despacho Perda de objeto**). Nos demais modelos deste modal o campo fica omitido e a árvore mostra só **Despacho** |
| Seções | `Endereçamento-assunto` (placeholders) + `Corpo do Texto` (template em Z: com tokens preenchidos no Visualizar); `Data do Documento` e `Nome e cargo/função do servidor` vazios (SEI preenche assinatura) |
| Chave em `eventos_json` | Modelos que não são concessórios: `evento_despacho_suplic` fora dos status 7 e 8, `evento_despacho_indeferido` no 7, `evento_despacho_concessorio` no 8. `perda_objeto_aposentadoria` grava só `evento_despacho_perda_objeto` e não preenche a chave da etapa. Nos três concessórios o número novo entra em `evento_despacho_concessorio` e, fora dos status 7 e 8, também em `evento_despacho_suplic`. Valor = `DocumentoFormatado` retornado pelo SEI |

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

O HTML de **ciência à CRE sem licença a usufruir** (`despacho_suplic_ciencia_sem_direito.html`) permanece no disco e saiu do select. Servidor que **nunca adquiriu meses** (`RankingLP.meses_adquiridos = 0`), fora dos status 7 e 8, usa `prorrogacao_sem_saldo`. Sem ranking no vínculo, o motor continua em GEMOS/CORSET. Encaminhar à CRE continua no botão Encaminhar.

**Prorrogação vs pedido comum.** Prorrogação é só quem **já está gozando** LP no dia do Elaborar despacho. Quem já usufruiu no passado e abre processo novo, sem gozo em vigor, é **LP comum**. O mesmo `id` `prorrogacao_sem_saldo` entra nos dois. O Visualizar olha `gozo_em_curso_inicio`: com data, o pedido é prorrogação; sem data, concessão. Quem tem `meses_adquiridos = 0` não entra nesse `id`.

A casca é a do concessório de prorrogação: classes do SEI, sem `font-family` e sem estilo inline. Endereçamento na ordem CPF, Cargo, Função (o parágrafo sai se vier vazio), Vínculo, CRE, Lotação e Assunto. O negrito que permanece é `<b>`: CPF, lotação (endereço e corpo), assunto e **DECIDO INDEFERIR**, mais **indeferimento** na conclusão. Nome e cargo da autoridade sem negrito. A ordem do corpo é RELATÓRIO, MANIFESTAÇÃO, CONCLUSÃO, Goiânia, Jaqueline, Hudson, DECISÃO, Aparecida de Fátima Gavioli Soares Pereira e ENCAMINHAMENTO. Não leva Ciente nem Data. Não leva `NomeArvore` Concessório nem bloco de assinatura.

O relato, as contas e a conclusão saem dos quinquênios e de `meses_usufruidos` (o do ranking, não o saldo `qtd_meses`). Número por extenso, plural de verdade. Zero de meses se escreve. Pendência zero nesta minuta é “nenhum quinquênio adquirido pendente de gozo”. CRE de cidade: “Coordenação Regional de Educação de {município}”, um span azul, sem negrito na cidade. Centralizada: “unidade de lotação” com o nome em negrito e o span por fora. A mesma frase entra no relatório e no encaminhamento. Concordância (servidora, lotada, jurisdicionada) fica na cor do texto. Sem sexo, a forma é com (a). Nomeação ausente sai da frase. Quinquênio incompleto fica em colchete vermelho e trava Incluir no SEI. Tempo de serviço, prestação ao Estado e averbação entram em azul quando há data de nomeação e os dias das averbações marcadas na lista (`dias_averbacao`). Sem escolha gravada, entra só a mais antiga, que a lista já mostra marcada. Lista vazia conta como nenhuma. Sem a data, o colchete inteiro fica. Com a data e sem o total, só a averbação fica vermelha. A legitimidade das licenças médicas entra quando toda suspensão ou interrupção tem sigla LMA ou LMB na `justificativa` do quinquênio. Outro tipo, mistura ou sigla ausente tiram o parêntese. O colchete `[legitimidade dos afastamentos]` não entra. O parágrafo dos afastamentos sai quando não houve suspensão nem interrupção. Suspensão sai pelo status. Interrupção com sigla conhecida descreve o afastamento; sem sigla, o colchete fica. A contagem reiniciada (dia seguinte ao fim da última interrupção) entra quando esse prazo de cinco anos alcança 28/04/2020, ou quando o reinício já cai nesse marco ou depois, e nenhum período posterior fechou antes da lei. Fora isso, a frase sai da manifestação e da conclusão. Cargo que não é professor também trava: a minuta jurídica é a do magistério. Azul só no que o sistema preencheu. A concordância fica fora do azul.

No HTML **sem licença a usufruir**, o primeiro parágrafo troca “usufruiu todas” por “não possui Licença-prêmio a usufruir nesta Pasta”. Tokens: `@link_acesso@`, `@evento_requerimento@`, `@nome_cre@` (nome curto da regional) e `@nome_analista@`. **Não** usa os tokens do relato de quem já usufruiu todas. A casca continua Times 12 pt. `inicio_gozo` fica oculto (não é concessório).

Há três HTML de **despacho concessório** (unidade `12479`). Nos status 1 e 7 entram no select. No status 8 o select some e o servidor usa a recomendação: vínculo em gozo → `concessorio_prorrogacao`; senão `tipo_cargo` Prof ou cargo com `Professor` → `concessorio_professor`; senão `concessorio_administrativo`. Sem ranking a recomendação não é concessório e o Visualizar não gera HTML. `evento_despacho_concessorio` no JSON **não** escolhe o modelo. O teor da prorrogação cita o número digitado (outro processo). Depois da inclusão, a chave fica com o documento gerado. Na fila, antes da inclusão, a mesma chave ainda pode guardar esse anterior; com `bloco_despacho_concessorio` preenchido, o passo 1 não substitui.

`concessorio_administrativo` e `concessorio_professor` usam o corpo com RELATÓRIO, MANIFESTAÇÃO, CONCLUSÃO, ENCAMINHAMENTO e DECISÃO, nas classes do SEI (`Item_Nivel1`, texto justificado, assinatura centralizada). O administrativo cita a Lei nº 10.460/1988; o professor, a Lei nº 13.909/2001. A secretária no texto é Aparecida de Fátima Gavioli Soares Pereira. O sexo do servidor (`F`/`M` em `buscar_dados_do_servidor`) flexiona servidora/servidor; sem sexo, fica servidor(a). A lista traz só quinquênio não usufruído e não interrompido. `@trecho_afastamentos@` olha os quinquênios ainda não usufruídos: só `SUSPENSO - ADQUIRIDO` fala em suspensão; só `INTERROMPIDO` fala em interrupção; os dois juntos falam em suspensão e interrupção; todos `ADQUIRIDO` dizem que não houve afastamento. Quinquênio já usufruído não muda esse trecho. `@de_interessado@` e `@trecho_restaram@` continuam no mesmo parágrafo. Meses e períodos de fruição, nos status 1 e 7, usam `qtd_meses_concedido` gravado na ficha quando o número é maior que zero; vazio ou zero segue o saldo do ranking. A data continua a do modal. No status 8, meses e data saem de `qtd_meses_concedido` e `data_inicial_gozo`. No administrativo, `gera_contrato` desmarcado escreve “não demanda contratação temporária”; marcado, “demanda”. O professor não leva essa frase. CRE vazia vira “de jurisdição”. CRE Centralizada, no encaminhamento (`@destino_cre@`) e no parágrafo de regularidade formal (`@trecho_intermedio@`), cita a unidade de lotação; sem nome, fica só “unidade de lotação”. CRE de cidade mantém “de jurisdição” nesse parágrafo. Faltando cargo, vínculo, requerimento, quinquênio pendente, meses ou início do gozo, o preview devolve erro e não deixa colchete. O concessório de prorrogação usa o mesmo endereçamento e as classes do SEI. A ordem do corpo é RELATÓRIO, MANIFESTAÇÃO, CONCLUSÃO, as assinaturas de Jaqueline e Hudson, DECISÃO, a assinatura de Aparecida e ENCAMINHAMENTO. Não leva a linha de Goiânia nem as linhas de Ciente e Data. O verbo da decisão é DEFIRO. Quem cai neste modelo não muda: vínculo em gozo. A ciência à CRE continua nos outros HTML.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_concessorio_professor.html` | `CriarDespacho` se `tipoLicenca = "Administrativo"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT; ACATO sem encaminhar à SGDP |
| `despacho_suplic_concessorio_administrativo.html` | demais casos de `CriarDespacho` | Lei nº 20.756 / Art. 290; ACATO e encaminhamento à SGDP |
| `despacho_suplic_concessorio_prorrogacao.html` | `CriarDespachoProrrogacao` (uma variante só) | Prorrogação de quem está em gozo; DEFIRO; encaminhamento à CRE e arquivamento na SUPLIC |

Não confundir o concessório de prorrogação (DEFIRO) com `despacho_suplic_prorrogacao_sem_saldo.html` (ciência à CRE).

Há dois HTML de **despacho indeferido**, extraídos da função Access `CriarDespachoIndeferido` (unidade `12479`, `despachoNome` vazio — na árvore só **Despacho**). Entram no select; a API recomenda no status 7 (`Indeferido`) conforme `tipo_cargo`. Destino no teor: ciência à CRE (ou Centralizada) e à Supervisão de Cadastro Ativo e Inativo; sem ACATO e sem encaminhamento à SGDP.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_indeferido_professor.html` | `tipoLicenca = "Indeferido"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT (§ 1º a 4º); concurso 2022 / estágio probatório; substituição em regência; Lei 20.918; manifesta-se desfavorável |
| `despacho_suplic_indeferido_administrativo.html` | demais casos da mesma função | Lei nº 20.756 / Art. 290º (§ 1º a 3º, sem § 4º); PSS não vigente / contratações emergenciais; manifesta-se desfavorável |

Não confundir o indeferido (estágio, PSS, manifesta-se desfavorável) com o concessório (ACATO/CONCEDO) nem com quem já usufruiu todas (`prorrogacao_sem_saldo`), que indefere por ausência de saldo na minuta do magistério.

Não confundir nenhum HTML desta spec com o **despacho conclusivo SGDP** (`despacho_sgdp_conclusivo.html`, Access `CriarDespachoFinal`, unidade `15916`, encaminhamento CRE e SUCA). Detalhe: [despacho-sgdp.md](despacho-sgdp.md).

O `@cargo@` do endereçamento e das frases “cargo efetivo de” usa o mesmo texto do card da ficha. Endereçamento inclui `@vinculo@`, a linha `CRE: @cre@` e, quando há função na modulação, a linha `Função:` abaixo do cargo. Corpo do professor e do administrativo: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@inicio_gozo@`; `@quinquenios@` (lista HTML dos períodos **aquisitivos**, `inicio`/`fim` da tabela); bloco ACATO/CONCEDO com `@nome_servidor@`, `@cpf@`, `@qtd_meses@`, `@periodos@` (lista HTML a partir do início do gozo; a primeira fatia fecha o quinquênio já aberto, quando houver; o fim é o mesmo dia somando os meses da fatia, e a seguinte começa no dia seguinte). Nomes da Gerente, Superintendente e Secretária vão literais no HTML, em maiúsculas. Linhas Ciente / Data no final desses dois.

`@quinquenios@` e `@periodos@` entram como blocos HTML (parágrafos `- …;` / `; e` / `.`), não como texto simples.

Placeholders extras do concessório (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@nome_servidor@`):

| Placeholder | Origem |
|-------------|------------------|
| `@vinculo@` | `buscar_dados_do_servidor` (`Vinculo.vinculo`) |
| `@trecho_afastamentos@` | Portal: quinquênios não usufruídos. Suspensão, interrupção, as duas, ou nenhum afastamento (`ADQUIRIDO`) |
| `@link_acesso@` | Portal `get_link_documento` / `consultar_documento` no requerimento do modal (`LinkAcesso`), com `&` escapado no `href`. Sem número → `href` vazio. Falha SOAP com número informado → Visualizar devolve erro (não deixa âncora morta). O replace usa o token mais longo primeiro, para não quebrar `@link_acesso_concessorio@` |
| `@evento_requerimento@` | modal (passo 1); fallback API `eventos_json` |
| `@inicio_gozo@` | Campo **Início do gozo** do modal, em `DD/MM/YYYY`. Fora do status 8 abre com `data_inicial_gozo` e continua obrigatório no concessório. No status 8 o campo é editável no concessório; em branco impede gerar. No sem período (meses zero) a data não é obrigatória |
| `@quinquenios@` | Portal `html_lista_quinquenios` a partir da lista da API (período aquisitivo) |
| `@qtd_meses@` | Fora do status 8: `ProcessoLP.qtd_meses_concedido` quando maior que zero; com a coluna vazia, o saldo do ranking. Zero gravado não usa o saldo: o modelo vai para sem período. No status 8 o número digitado entra no texto; campo em branco usa o saldo e não grava esse saldo. Saldo zero com campo em branco pede um número |
| `@periodos@` | Portal `duracoes_periodos_gozo`, na lista `html_lista_periodos_fruicao` (administrativo e professor). A prorrogação não embute essa lista: o interregno em prosa usa o primeiro dia da primeira fatia e o último dia da última, com a mesma conta. Status 1 e 7: início do modal + os mesmos meses de `@qtd_meses@`; sem meses → vazio. Status 8: `data_inicial_gozo` + `qtd_meses_concedido`. O fim da fatia é o mesmo dia, somando os meses; a seguinte começa no dia seguinte. Se o quinquênio mais antigo que não está usufruído nem interrompido tem 1 ou 2 em `meses_usufruidos`, a primeira fatia é `3 − meses_usufruidos`, sem passar da quantidade concedida. O restante segue em blocos de 3, e o que não fecha 3 fica na última fatia. Sem quinquênio nessa situação, os blocos de 3 vêm primeiro e o resto fica no fim. Ex.: 7 meses desde 05/01/2027 com 2 meses já usufruídos nesse quinquênio → 05/01/2027 a 05/02/2027, 06/02/2027 a 06/05/2027 e 07/05/2027 a 07/08/2027. Sem quinquênio pela metade, 4 meses desde 01/01/2027 → 01/01/2027 a 01/04/2027 e 02/04/2027 a 02/05/2027. Sem data ou sem meses no status 8 o token fica e vira colchete vermelho. Não usa datas aquisitivas |

No concessório de prorrogação o sistema preenche, em azul, nome, CPF, cargo, vínculo, lotação, regional, o evento do concessório anterior com link, as quantidades por extenso, o ordinal do gozo já usufruído, a lista em prosa do que ainda não foi concedido, o inciso da lei e a remuneração conforme o cargo, o interregno da prorrogação e o saldo que resta depois dela. A concordância fica na cor do texto. Implementados são os usufruídos mais os pendentes; interrompido fica de fora. O estoque em meses é o saldo do ranking (`qtd_meses`). Os meses da prorrogação são o `@qtd_meses@` já usado nos períodos. O lastro percorre os pendentes do mais antigo ao mais novo. A data de implementação é o termo final. Zero conhecido se escreve. Professor: art. 109 da Lei nº 13.909/2001, art. 3º das Disposições Transitórias da Lei nº 20.757/2020 e remuneração média do art. 4º da Portaria nº 0854/2023. Administrativo: art. 243 da Lei nº 10.460/1988, art. 290 da Lei nº 20.756/2020 e remuneração do cargo efetivo. Cidade: “Coordenação Regional de Educação de {município}”. Centralizada: “unidade de lotação” com o nome em negrito, ou só “unidade de lotação”.

O gozo em curso, o dia do requerimento, o dia da ficha, a nomeação, a discriminação dos quinquênios e a citação da CORSET e da GEMOS também entram em azul quando o dado existe. O gozo é a ocorrência de licença-prêmio em vigor hoje (`gozo_em_curso_inicio` e `gozo_em_curso_fim`). Se houver mais de uma, vale a de início mais recente. “Já verificado em” recebe só o início. O interregno em curso recebe “DD/MM/AAAA a DD/MM/AAAA”. Sem ocorrência, os dois colchetes continuam.

“Datado de” é o dia de geração do requerimento. “Elaborada em” é o dia de geração da ficha. Os dois saem de `validar_evento_documento` (`data_hora_geracao`, só o dia). Sem a data, o colchete fica e o Visualizar abre. Falha do link do requerimento continua erro. “Autuado em” continua colchete.

A nomeação é `data_inicio_vinculo`. O trecho inteiro “nomeada em 01/03/2001,” vai em azul, inclusive a palavra flexionada. Sem data, o trecho sai da frase, com a vírgula, e não vira colchete.

A discriminação substitui o colchete por uma frase na ordem do quinquênio, separada por ponto e vírgula. Não cita recontagem nem justificativa. Sem nenhuma frase completa, o colchete continua. Status com “interrompido”: “interrompido”. `usufruida`: “integralmente usufruído”, mesmo se o status falar em suspensão. Suspenso com 1 ou 2 meses: “com suspensão da contagem e 2 (dois) meses já usufruídos”. Suspenso sem mês: “com suspensão da contagem, adquirido e não usufruído”. Adquirido com 1 ou 2 meses: “adquirido e não usufruído, com 2 (dois) meses já usufruídos”. Adquirido sem mês: “adquirido e não usufruído”.

A CORSET cita `evento_certidao_corset`: “Certidão evento nº N, de DD/MM/AAAA”, com o link no número na mesma `<a class="lp-revisao-sistema">` do concessório anterior. Sem data, o número entra e fica “[data da certidão]”. Sem evento, continua “[número e data da certidão da CORSET]”. “NADA CONSTAR” não muda. Com evento e `gera_contrato` falso, a GEMOS fica “a Gerência de Modulação de Servidores, por meio do Despacho evento nº N, de DD/MM/AAAA, apurou que a extensão pretendida não acarretará a necessidade de contratação temporária, [descrever a solução de absorção]”. A data ausente deixa só “[data do despacho]”. Com `gera_contrato` verdadeiro, o ramo inteiro continua “[número, data e manifestação da GEMOS]”. Sem evento, esse colchete continua. “[descrever a solução de absorção]” continua vermelho. O parágrafo em itálico da CORSET sai quando o evento existe; o da GEMOS sai quando `evento_despacho_gemos` existe, mesmo com `gera_contrato`. O bloco da unidade escolar permanece.

Continuam em colchete vermelho, e travam o Incluir: “autuado em”, o número formal do despacho anterior, a síntese da unidade e da regional, a solução de absorção e o bloco da unidade escolar. O gozo, as datas, a discriminação, a CORSET e a GEMOS também ficam vermelhos enquanto o dado não existe. A nomeação ausente some, em vez de virar colchete. Dado que falta no lastro, no interregno da prorrogação ou no saldo também nasce vermelho. Apagar ou reescrever o trecho tira a trava.

O assunto vivo da API é o mesmo `@assunto@` dos outros concessórios (`Licença-prêmio`).

### Casca de revisão no concessório

A casca (Inter, interruptor, azul `#1e3a5f`) vale para `concessorio_professor`, `concessorio_administrativo`, `concessorio_prorrogacao`, `encaminhamento_gemos_corset`, `prorrogacao_sem_saldo` e `perda_objeto_aposentadoria`. Os outros modelos deste modal continuam Times 12 pt, com o link `#0563c1` e sem o interruptor. O bloco de assinatura e o `NomeArvore` `Concessório` continuam só nos três concessórios. O colchete vermelho trava o Incluir nos três concessórios, em `prorrogacao_sem_saldo` e em `perda_objeto_aposentadoria`.

Tipografia desses três HTML e das listas `@quinquenios@` / `@periodos@`: Inter, 11 pt, peso 300. O corpo justificado leva recuo de 2 cm no preview. Assinaturas no estilo centralizado (`Tabela_Texto_Centralizado`), sem negrito no nome da autoridade. No professor e no administrativo, o negrito que permanece no HTML — e portanto no SEI — é o de **ACATO**, **CONCEDO**, nome do servidor e valor do assunto. Na prorrogação, o negrito que permanece é o do nome, do CPF, da lotação e de **DEFIRO**; o assunto continua em negrito. A concordância da prorrogação fica na cor do texto.

No preview, o que o sistema preencheu fica azul-escuro (`#1e3a5f`) e em negrito enquanto **Cores da revisão** está ligado: CPF, cargo, função, vínculo, CRE, lotação, assunto, início do gozo, quantidade de meses, nome do servidor, cada linha de quinquênio, cada linha de período e `@quinquenios_ordinais@` quando houver texto. Na prorrogação, o azul vai nas frases preenchidas (quantidades, lei, regional, interregno da prorrogação, lastro, saldo, gozo em curso, dia do requerimento, dia da ficha, nomeação inteira, discriminação, número e data da CORSET e da GEMOS). A concordância fica de fora; a palavra nomeado(a) entra no trecho azul da nomeação. A solução de absorção continua vermelha. A classe `lp-revisao-sistema` vai no `<a>` do evento, não num `<span>` por fora. `@link_acesso@` e `@link_acesso_concessorio@` continuam só o endereço. `@token@` que sobrar vira colchete com `lp-revisao-pendente` (vermelho `#e53935`). No status 8, no professor e no administrativo, data ou meses ausentes no processo deixam `@inicio_gozo@`, `@qtd_meses@` e `@periodos@` de propósito para cair nesse colchete. Na prorrogação, interregno, meses e lastro nascem no colchete com rótulo. **Incluir no SEI** permanece desabilitado enquanto houver essa classe no editor.

O interruptor fica no rodapé, ligado ao abrir o preview, nos modelos da casca. A legenda é: “Azul-escuro: o sistema preencheu. As cores somem ao incluir no SEI.” Desligado, a letra fica preta e o sublinhado do link permanece; ligar de novo devolve a cor do que não foi editado. Editar um trecho azul ou vermelho tira a classe na hora: o trecho fica preto e não volta.

**Incluir no SEI** envia a cópia sem essas classes. O negrito que vinha só da classe some; o `<b>` e o `<strong>` do HTML permanecem. A limpeza é no JavaScript da ficha. Não há segunda limpeza na API.

### Casca no encaminhamento GEMOS e CORSET

O mesmo interruptor e a mesma tipografia do concessório. Azul no preview: nome, CPF, cargo, função, vínculo, CRE, lotação, assunto, regional da frase, número do evento, a lei do perfil, a frase da GEMOS, “modulação” ou “lotação”, e os quesitos (i) e (iv). A concordância (servidor, lotado, interessado, acusado, modulado) fica na cor do texto. No documento incluído, e também com as cores da revisão desligadas, permanece o negrito (`<b>`) do nome, do CPF, da lotação, da Gerência de Modulação dos Servidores e da Corregedoria Setorial, além do assunto no endereçamento. O negrito da lotação vale no endereçamento e na frase do relatório. Ficha ausente não gera colchete vermelho e não desabilita **Incluir no SEI**. Esse modelo não pede bloco de assinatura.

Cargo e endereçamento do indeferido seguem a mesma regra do concessório (texto do card da ficha; linha `Função:` abaixo do cargo quando houver função; `@vinculo@` e `CRE: @cre@` no endereçamento, esta sem a casca azul). Corpo: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@nome_cre@` no encaminhamento. Nomes da Gerente, Superintendente e Secretária vão literais no HTML, em maiúsculas. Linhas Ciente / Data no final.

Placeholders extras do indeferido (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@vinculo@`, `@link_acesso@`, `@evento_requerimento@`):

| Placeholder | Origem |
|-------------|------------------|
| `@nome_cre@` | Destino depois de "à". CRE de cidade: `Coordenação Regional de Educação de` + nome curto. Centralizada: `unidade de lotação` + nome da lotação; sem nome, só `unidade de lotação` |

No Access, `eventoProrrog` e `insertMeses` entram na assinatura da função e **não** no HTML. O número do documento gravado após a inclusão reusa o campo `eventoDespachoConcessorio`.

`@nome_cre@` no indeferido e em `ciencia_sem_direito` é o texto inteiro depois de "à": `Coordenação Regional de Educação de …`, ou `unidade de lotação` quando a regional é Centralizada. Em `prorrogacao_sem_saldo` a mesma frase entra como `@frase_destino_cre@`, com o azul da casca.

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

Fora do status 8, `inicio_gozo` é obrigatório quando o `template_id` é concessório (`YYYY-MM-DD`). Sem a data, o preview devolve HTTP 400. `template_id` é o valor **atual** do select, salvo zero gravado num concessório, que vira `prorrogacao_sem_saldo`. No status 8 o preview usa `inicio_gozo` e `qtd_meses_concedido` do modal (`gravar_meses_concedido`). Zero força sem período. Número ou branco usa `template_concessorio`. O payload **não** inclui `qtd_meses_solicitado` nem `evento_cre`. Essa chave de CRE saiu de `eventos_json`. O browser envia só Endereçamento e Corpo; o BFF completa as duas seções vazias (data e nome/cargo) antes da API. Citações inseridas no preview vão no HTML do Corpo/Endereçamento (`<a href="{LinkAcesso}" target="_blank" rel="noopener noreferrer">{numero}</a>`).

### Comportamento de erro

- **Rollback:** falha no SEI → nada é gravado no banco.
- **Idempotência:** HTTP 409, sem duplicar documento. Nos modelos que não são concessórios, a chave da etapa já preenchida bloqueia (`evento_despacho_suplic` fora dos status 7 e 8). No concessório, `bloco_despacho_concessorio` preenchido bloqueia. Fora dos status 7 e 8, `evento_despacho_suplic` preenchido também bloqueia. No status 7, `evento_despacho_indeferido` preenchido bloqueia o concessório. O anterior guardado na chave, com o bloco vazio, não bloqueia.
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
    ApiLp --> Gravar["commit do número, data e meses"]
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

## Perda de objeto

O id `perda_objeto` saiu do catálogo e do fallback da ficha. Preview e inclusão recusam com `Esse modelo de despacho não está disponível.` antes do SEI e sem mudar o status. O HTML permanece no disco.

## Perda de objeto por aposentadoria

O id `perda_objeto_aposentadoria` (rótulo **Perda de objeto por aposentadoria**) está no catálogo e no fallback da ficha. `decidir_template_despacho` não devolve esse id. O select mostra a opção fora do status 8. No status 8 o select segue oculto. A opção continua fora dos concessórios: sem início do gozo obrigatório e sem bloco de assinatura. Zero em meses no status 8 não usa esta opção; usa `prorrogacao_sem_saldo`.

O HTML é `despacho_suplic_perda_objeto_aposentadoria.html` (unidade `12479`, série `291`). `NomeArvore` é `Perda de objeto`. A inclusão grava só `evento_despacho_perda_objeto`, não muda `status_id` e não preenche `evento_despacho_suplic` nem `evento_despacho_indeferido`. 409 só quando `evento_despacho_perda_objeto` já está preenchida. Um indeferido já gravado não impede esta inclusão. O rótulo da chave no mapa de eventos é **Perda de objeto**.

Sem nome, CPF, cargo, vínculo ou requerimento, **Visualizar** para e diz qual falta. Sem data de nomeação, a oração sai. Sem `evento_ficha_analise`, a data da ficha permanece no texto e o número do evento não entra; essa ausência não trava o **Incluir**. Colchete vermelho (`lp-revisao-pendente`) trava o Incluir, no mesmo mecanismo de `prorrogacao_sem_saldo`.

Nascem em colchete: manifestações e juntada ao processo de aposentadoria. O pedido de períodos conta quinquênio com `usufruida` que não esteja interrompido: “N (extenso) períodos, correspondentes a M meses de afastamento remunerado,”, com M = N × 3. Zero escreve “nenhum período, correspondente a nenhum mês de afastamento remunerado,”. O trecho sai em azul e não trava o Incluir. Mês parcial não entra. Processo e portaria vêm de `Vinculo.processo_goiasprev` (`processo_aposentadoria` e `portaria` em `tokens_teor_despacho`), em azul e sem link. Sem a linha, os dois ficam em colchete. A portaria entra como está gravada.

Número e data do DOE usam `data_publicacao_aposentadoria` (ISO, `SGDP_PROCESSOS_GOIASPREV.data_publicacao`, a mesma data da ficha). O Portal consulta `https://diariooficial.abc.go.gov.br/apifront/portal/edicoes/edicoes_from_data/AAAA-MM-DD.json`. O número é `itens[].numero`, com ponto de milhar (24873 vira 24.873). Cadernos do mesmo dia repetem esse número. Números diferentes no mesmo dia não escolhem um. Com um único número, número e data saem em azul (a data em DD/MM/AAAA) e a inatividade sai no dia seguinte. Sem a data, sem edição nesse dia, ou se a consulta falhar, número, data e inatividade ficam em colchete e o Visualizar abre. `data_retroativa` não entra.

A data da portaria sai da busca do DOE, no mesmo dia da publicação, pelo primeiro grupo de dígitos da portaria. Publicação em 30/09/2026 e portaria 2271 viram:

`https://diariooficial.abc.go.gov.br/busca/busca/buscar/query/0/di:2026-09-30/df:2026-09-30/?1=1&q=%22PORTARIA%20N%C2%BA%202271%22`

`di` é a data inicial e `df` é a data final, as duas em `AAAA-MM-DD` e iguais à publicação, então a busca fica só nesse caderno. `?1=1` não filtra: o site começa a query assim para emendar o parâmetro seguinte com `&`. `q` é a frase exata `"PORTARIA Nº 2271"`. Na URL, `%22` é aspas, `%20` é espaço e `%C2%BA` é `º`. As aspas pedem a frase inteira, nessa ordem.

O trecho precisa trazer `PORTARIA Nº n, DE …`. Uma data só entra em azul. Se o processo de aposentadoria aparecer no trecho, fica esse trecho. Duas datas, trecho cortado ou falha da busca deixam o colchete. Essa busca não depende de o catálogo ter devolvido a edição.

Gozo em curso hoje (`gozo_em_curso_inicio` preenchido) deixa em colchete a frase “antes da decisão do requerimento” e o parágrafo da concessão de ofício. Sem gozo hoje, inclusive quando o início ainda está no futuro, os dois saem definitivos. Professor e administrativo trocam só `@fundamento_legal@`. Sem sexo, a flexão fica com (a), inclusive `@foi_aposentado@`. “então ocupante” não flexiona.

“Implementou” soma usufruído por completo e adquirido ainda não usufruído, inclusive suspenso já adquirido. A discriminação sai em tópicos (`- o 1º, de … a …, …`), em azul, com o mesmo `;`, `; e` e ponto da lista do concessório. Usufruído por completo (`usufruida` ou 3 meses) escreve “integralmente usufruído”. 1 ou 2 meses escrevem “parcialmente usufruído”. Zero meses, sem interrupção, escreve “não usufruído”. Interrompido escreve “interrompido”, aparece na lista e fica fora da conta. “Integralmente usufruídos” no fecho só entra se a conta for maior que zero. Remanescente é `3 − meses já usufruídos` em cada implementado que não está integral; saldo zero escreve “nenhum”, em azul, e não trava. Discriminação vazia deixa o colchete e trava o Incluir.

## Fora de escopo (features futuras)

- Despacho conclusivo SGDP (status 10): [despacho-sgdp.md](despacho-sgdp.md)
- Destino Gabinete no concessório de professor; CRE no indeferido
- Preenchimento de Data do Documento e assinaturas do SEI
- `evento_anexo_gemos` no teor. A certidão CORSET e o despacho GEMOS entram na citação do concessório de prorrogação. Detalhe da gravação: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md)

## Arquivos no código

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/edicao_doe_goias.py` |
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
