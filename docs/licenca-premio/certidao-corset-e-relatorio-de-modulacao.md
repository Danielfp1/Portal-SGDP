# Licença Prêmio — Certidão CORSET e relatório de modulação

**Data:** 16/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Status:** certidão CORSET em uso; PDF do relatório de modulação (view → PDF → SEI) e preview mock no Portal; despacho GEMOS ainda não entra nesta entrega  
**Tela:** Sistema de Aposentadoria → `/sistema_de_aposentadoria/aposentadoria`

A sigla da unidade é **CORSET** (Corregedoria Setorial, `IdUnidade` `16095`). A tela vive no blueprint de Cadastro de Processos, exposto em `/sistema_de_aposentadoria`.

## Objetivo

Ao gerar a **Certidão de Licença Prêmio** no Sistema de Aposentadoria, o SGDP:

1. Inclui a certidão no SEI (unidade CORSET).
2. Grava o número do evento em `SGDP_SISTEMA_LP_PROCESSOS.eventos_json` (`evento_certidao_corset`).
3. Pede o status **3** (Consta PAD) ou **6** (Análise Final). A API aplica esse status na Análise CORSET (2) e na linha nova. Nos demais status, só o número da certidão muda.
4. Se o processo ainda não estiver em `SGDP_SISTEMA_LP_PROCESSOS`, cria a linha no status pedido.

Na etapa **GEMOS** (`status_id` 4), o sistema consulta a view `carga_horaria_matriz_modulada_analitico`, gera o PDF do relatório de modulação e anexa no SEI.

Não confundir com a certidão de **aposentadoria** no mesmo modal (essa não atualiza a tabela LP).

## Onde gerar a certidão

| Item | Valor |
|------|-------|
| Sistema / acesso | **Sistema de Aposentadoria** |
| Rota | `GET /sistema_de_aposentadoria/aposentadoria` |
| Botão | **Certidão** |
| Tipo | `certidao_corset` |
| Subtipo | `lp` — Certidão de Licença Prêmio |
| Unidade SEI | CORSET `16095` (`SEDUC/CORSET-16095`) |
| Série SEI | `344` (certidão gerada) |
| Retorno no texto | Supervisão de Licenças — SUPLIC/GEVAN |

O analista informa o número do evento do despacho SUPLIC (`num_evento_lp`) e as situações de PAD (CONSTA / NADA CONSTA). A certidão é incluída no processo SEI e no bloco da CORSET.

## Ao gerar a certidão LP

```mermaid
flowchart TD
    Tela[Aposentadoria Certidao LP] --> Sei[SEI incluir_documento CORSET]
    Sei --> Api[API registar_evento_criado]
    Api --> Existe{Processo em SGDP_SISTEMA_LP_PROCESSOS?}
    Existe -->|Nao| Insert[Insere linha no status pedido]
    Existe -->|Sim| Qual{Status atual é 2?}
    Qual -->|Sim| Update[Atualiza evento e status]
    Qual -->|Nao| SoEvento[Atualiza so o evento]
    Insert --> Status[3 com CONSTA ou 6 com NADA CONSTA]
    Update --> Status
```

### JSON (`eventos_json`)

A chave preenchida é `evento_certidao_corset`, com o `DocumentoFormatado` devolvido pelo SEI.

O número do processo perde espaço e tabulação nas pontas antes do SEI e antes da busca. A busca compara o número já limpo, então uma linha antiga com tabulação é a mesma linha, sem criar outra.

Se a linha é nova, o JSON inicial é o schema LP, com `evento_certidao_corset` preenchido. `rhnet` e `conclusivo` entram vazios. A chave `evento_cre` não faz parte do schema. `evento_despacho_mdl` e `evento_anexo_mdl` também saíram do schema; no lugar ficaram `evento_despacho_gemos` e `evento_anexo_gemos`.

```json
{
  "evento_requerimento": null,
  "evento_despacho_suplic": null,
  "evento_certidao_corset": "<numero do evento SEI>",
  "evento_despacho_gemos": null,
  "evento_anexo_gemos": null,
  "evento_ficha_analise": null,
  "evento_despacho_concessorio": null,
  "evento_despacho_indeferido": null,
  "rhnet": {
    "lancado_em": null,
    "resposta_lancamento": null,
    "resultado": null,
    "usuario": null,
    "prints": []
  },
  "conclusivo": {
    "gerado_em": null,
    "resposta_lancamento": null,
    "resultado": null,
    "usuario": null,
    "link": null
  }
}
```

Se a linha já existe, atualiza `evento_certidao_corset`. As outras chaves permanecem, inclusive uma chave antiga que ainda esteja no JSON. Chave do schema que faltava entra vazia. JSON ilegível não tem chave recuperável: a linha volta ao schema, com a certidão preenchida, e o `status_id` só muda se a linha estava no status 2.

### Status pedido (3 ou 6)

A certidão pede o status. A API decide se grava. A decisão do pedido usa o texto das situações de PAD:

| Situação na certidão | `status_processo` pedido | Status |
|----------------------|--------------------------|--------|
| Pelo menos um **CONSTA** (PAD/TAC/TAD) | `3` | Consta PAD |
| Todos **NADA CONSTA** | `6` | Análise Final |

A palavra “CONSTA” dentro de “NADA CONSTA” não conta: o texto é normalizado antes da checagem.

| Linha no LP | O que a API grava |
|-------------|-------------------|
| Não existe | Nasce no status pedido (3 ou 6) |
| Status 2 (Análise CORSET) | `evento_certidao_corset` e o status pedido |
| Qualquer outro status, inclusive JSON ilegível | Só `evento_certidao_corset`; o `status_id` fica |

O status 4 deixa de ser destino da certidão. Quem já está no 4 ou no 5 não é movido por esta gravação. Não há botão para mandar o processo à GEMOS.

### Insert em `SGDP_SISTEMA_LP_PROCESSOS`

Se não houver linha com aquele `processo`, o service cria com:

- `processo` = número do processo SEI
- `status_id` = 3 ou 6 (regra acima)
- `eventos_json` = schema padrão com `evento_certidao_corset` preenchido

## Etapa GEMOS — PDF do relatório de modulação

Quando o processo está em **Análise GEMOS** (`status_id` 4), o sistema:

1. Consulta a view de banco `carga_horaria_matriz_modulada_analitico` (mesma base usada no dashboard de matriz do painel SGDP).
2. Gera o PDF do **relatório de modulação**.
3. Anexa o PDF no processo SEI (unidade GEMOS `10994`).

No `tfoot` da tabela MODULAÇÃO (e da de reagrupamento, se houver), o rótulo **Total de Aulas** ocupa as 8 colunas à esquerda (Unidade até Disciplina, `colspan="8"`, alinhado à esquerda). Só o **número** fica na coluna **C.H.** As 5 colunas à direita continuam visíveis e vazias, sem borda interna entre rótulo e número. Não usar `colspan="14"` na linha inteira.

No fluxograma, a GEMOS produz o **relatório de modulação** (e o despacho de resposta à Regional). As chaves previstas em `eventos_json` para essa etapa são `evento_anexo_gemos` (PDF) e `evento_despacho_gemos` (despacho).

A view já é lida no painel (`sgdp` → `dashboard_matriz.py`, `VIEW_NAME = "carga_horaria_matriz_modulada_analitico"`), com colunas de lotação, vínculo, carga horária matriz × modulada, horários e situação do servidor.

Não há card **Relatório de modulação** na home. GEMOS (8) e Desenvolvedor (11) entram por **Processos Atribuídos a Mim**. O botão **Analisar** (id `gerar_relatorio_de_modulacao`) abre `GET /relatorio_de_modulacao?vinculo_id=&processo=`. Sem os dois parâmetros, flash e volta para a listagem. O acesso não usa `LP_LIBERADO_PARA_UNIDADES`.

A tela mostra o card **Servidor** só leitura (nome, CPF, número do vínculo, cargo, função, lotação, CRE, nomeação, idade), vindo de `POST /buscar_dados_ficha`. Não há escolha de contrato antes do PDF. **Emitir PDF** e **Enviar ao SEI** não leem nem gravam `ProcessoLP.gera_contrato`.

Depois que a ficha responde, se `cargo_atual` contém `professor` (sem diferenciar maiúsculas; `Professora` entra), a página chama `POST /total_aulas_despacho_gemos` e guarda o inteiro `total_aulas` (inclusive 0) e a lista `lotacoes` (nomes das lotações do vínculo na view) só na memória do browser. Cargo vazio ou sem essa palavra não chama. Falha dessa consulta não dá flash nem reload. Sair da página e voltar consulta de novo, só para professor. Nada disso grava `eventos_json` nem coluna nova.

Acima do card, o número do processo abre o SEI: o clique chama `POST /sistema_de_licenca_premio/get_link_processo` (`inline: true`) e abre `link` em nova aba. Ao lado, o link **MDL** aparece quando o CPF do servidor tem 11 dígitos e o número do vínculo veio no card. Aponta para `https://modulacao.educacao.go.gov.br/ConsultarModulacaoServidor.aspx?cpf=<cpf>&vinculo=<vinculo>`, com o CPF só com dígitos. Sem CPF válido ou sem vínculo, o link MDL fica oculto.

**Emitir PDF** abre o preview. O footer do modal traz **Enviar ao SEI** (mesmo POST de envio). Enquanto o despacho não está gravado, a página ainda tem o mesmo botão. Inclui o PDF (Tipo R, série `808`, unidade GEMOS `10994`) e grava `evento_anexo_gemos`. Não grava `gera_contrato` nem `evento_despacho_gemos`. Fechar ou Baixar não anexa. Baixar grava o arquivo e deixa o modal e esta tela abertos. O PDF não é editável. Sem linhas na view: mensagem clara, sem anexo. O **Enviar ao SEI** do PDF continua montando o relatório pela view. Não há PDF de teste. No sucesso, flash e reload desta mesma tela.

O GET da página pergunta `POST /estado_relatorio_de_modulacao`. Há um botão, **Enviar despacho**. Com `evento_anexo_gemos` gravado e `evento_despacho_gemos` vazio, ele liga. Antes do anexo, fica desligado. **Emitir PDF**, **Enviar ao SEI** e a frase “Emita o PDF e envie o anexo na unidade GEMOS. Os despachos ficam disponíveis depois do anexo.” continuam na página. Com `evento_despacho_gemos` gravado, esses dois botões e a frase saem; **Enviar despacho** continua visível e desligado.

**Enviar despacho** abre o modal no select **Modelo do despacho**: **Selecione o modelo**, **Gera contrato** e **Não gera contrato**. Nada marcado, sem recomendação e sem rota de catálogo. No mesmo passo há o select obrigatório **Documento da CRE/Unidade** (lista dos documentos do processo via `listar_documentos_processo` / `detalhar_documentos_processo`, com opção **Informar número…**), no desenho do requerimento da SUPLIC. Ao escolher (ou informar) o número, `validar_evento_documento` mostra abaixo o nome da série e o link **Abrir no SEI**. A consulta (`validar_evento_documento`, `detalhar_documentos_processo`, `get_link_documento`) usa a unidade SUPLIC (`12479`), a mesma do modal da ficha. Documento gerado no SEI (despacho, ofício e equivalentes) só fica visível para outra unidade depois de assinado; PDF e imagem não têm essa restrição. Um despacho da GEMOS ainda sem assinatura não valida neste select. Com o documento informado, aparece o campo opcional **Manifestação da CRE**, exceto quando o cargo é professor (o modelo de professor não tem `<INSERIR_MANIFESTAÇÃO>`). Sem modelo ou sem documento da CRE/Unidade, **Visualizar** fica desligado. **Visualizar** chama `POST /preview_despacho_gemos` com `documento_cre` (número SEI) e, quando o validar já devolveu, os opcionais `documento_cre_nome` (série) e `documento_cre_link` (`LinkAcesso`). Se a pessoa preencheu a manifestação, manda também `manifestacao_cre`. Para professor, se o total já estiver na memória, também manda `qtd_aulas`. Esse POST não consulta a view. Lê o HTML em `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei` (a cópia versionada está em `docs/licenca-premio/templates/`) pelo select e pelo cargo. Cargo com "professor" no nome (mesma regra do front) usa `despacho_gemos_professor_gera_contrato.html` ou `despacho_gemos_professor_nao_gera_contrato.html`: relatório, análise técnica, conclusão e encaminhamento, com a conclusão de contratação (**Gera contrato**) ou de ausência de contratação (**Não gera contrato**). Os quatro títulos de seção saem como `Item_Nivel1` puro (`<p class="Item_Nivel1">RELATÓRIO</p>` etc., sem Inter inline, sem `<strong>`, sem `data-c`): no SEI e no preview do Corpo ganham fundo `#e6e6e6`, Calibri 12pt e numeração automática (`1.` … `4.` via `counter-reset: item-n1` no editor). Os trechos entre colchetes ficam literais para o analista preencher. Demais cargos usam `despacho_gemos_gera_contrato.html` (aulas) ou `despacho_gemos_nao_gera_contrato.html` (função e código). Separa Endereçamento e Corpo e troca os tokens. O Endereçamento nasce em negrito (`<strong>`) e o campo no preview tem altura de uma linha. Os editores não nascem vazios. O título `DESPACHO Nº` não entra no HTML: a série `291` coloca o número, o ano e a unidade. O cargo entra como está no cadastro. A CRE do 1º parágrafo usa o nome curto (`CRE-` / `CRE `), precedido de `Coordenação Regional de Educação de`. Se o curto já for `Centralizada`, fica só `Centralizada`. Se o texto já começa com `Coordenação`, o prefixo não se repete. `@documento_cre@` vira o nome da série; `@evento_cre@` vira âncora com o link. No fluxo normal (validar ok), o preview reaproveita série e link do validar e **não** consulta o SEI de novo para a CRE. Se faltar nome ou link no payload, o servidor consulta só o que faltar (`detalhar` / `get_link_documento`); se o link falhar, o número fica em texto puro. `<INSERIR_MANIFESTAÇÃO>` vira o texto do campo opcional (preto, sem classe de revisão); se estiver vazio, o placeholder permanece no preview em âmbar (`lp-revisao-pendente`) para a pessoa editar. Não grava `documento_cre` / `evento_cre` em `eventos_json`. `@evento_anexo_gemos@` vira âncora com `LinkAcesso` quando o link responde; se o link falhar, o número fica texto puro e os editores abrem assim mesmo. No modelo de professor, `@evento_despacho_suplic@` e `@evento_requerimento@` seguem a mesma regra, com os números de `eventos_json`. Evento não gravado (os três) vira `[evento]` com `lp-revisao-pendente` — o usuário não vê `@…@`. Para esses três, se o link pela unidade GEMOS falhar mas o número existir, o número fica em texto puro. Qualquer outro `@chave@` que sobrar após a substituição vira `[chave com espaços]` pendente. `@lotacao_secundaria@` (só professor) sai das `lotacoes` enviadas pela página como `lotacoes_modulacao`: as de nome diferente da lotação principal (sem diferenciar acento nem caixa) viram ` e na Escola Y, em lotação secundária`; sem secundária, o trecho some; sem a lista (consulta não respondeu), fica `[e na [OUTRA UNIDADE], em lotação secundária]` para o analista. Ainda no modelo de professor: `@data_base_consulta@` e `@data_consulta@` viram a data de inclusão do `evento_anexo_gemos` (`data_inclusao` do `link_documento_despacho_gemos`, `DD/MM/AAAA`); `@municipio@` é o município da unidade da modulação vigente e `@carga_horaria@` as horas dessa modulação (`municipio` e `carga_horaria` de `buscar_dados_do_servidor`). Sem o dado, voltam `[DATA-BASE DA CONSULTA]`, `[DATA DA CONSULTA]`, `[MUNICÍPIO]` e `[20/30/40]` para o analista.

Para professor, o passo do select muda: o rótulo vira **Documento da CRE**, e aparecem o select opcional **Documento da Unidade**, radios opcionais de **período do requerimento** (Sim/Não; se Sim, datas inicial/final obrigatórias no Visualizar), a pergunta opcional **A análise diverge do consignado pela CRE?** (Sim/Não) e três radios opcionais da consignação (**não gerará contratação temporária**, **gerará contratação temporária**, **não se pronunciou de forma conclusiva**). Com **Sim** na pergunta da divergência, aparecem checkboxes dos quatro fundamentos concretos (efetivo habilitado indisponível; professor já em carga máxima; aulas de componente diverso; déficit preexistente); o Visualizar exige ≥1 marcado. Trocar Sim → Não limpa e some o bloco. O select da Unidade usa a mesma lista do `listar_documentos_processo` e os mesmos nomes do `detalhar_documentos_processo` (sem nova listagem), tem **Informar número…** e valida a escolha no `validar_evento_documento`. O Visualizar manda `documento_unidade` (+ `documento_unidade_link` se validado), `conclusao_cre` (id do radio), `documento_cre_referencia` (`numero`, `data_hora_geracao`, `unidade_geracao_sigla` devolvidos pelo validar do documento da CRE), e, quando marcados, `periodo_requerimento_informado` (`sim`/`nao`) com `data_inicial_periodo` / `data_final_periodo`, `confirmacao_cre` (`confirma` se Não / `divergencia` se Sim) e, com Sim, `fundamentos_divergencia_cre` (lista dos textos marcados). No HTML: `@evento_unidade@` (declaração da gestão; link pela consulta geral se faltar) — sem documento, `[Nº]`; `@evento_cre@` passa a ser o evento da manifestação da CRE, nos dois parágrafos que a citam; `@referencia_documento_cre@` vira `<Serie.Nome> n º <Numero>/<ano de AndamentoGeracao.DataHora>/<AndamentoGeracao.Unidade.Sigla>` (ex.: `Despacho n º 3223/2026/SEDUC/SUPLIC-12479`) — faltando algum dado, `Ofício nº [Nº]/[ANO]/SEDUC`; `@conclusao_cre@` vira o texto do radio — sem escolha, o trecho entre colchetes. Período: `@trecho_periodo_requerimento@` — Sem → omite o trecho após a CRE; Sim com datas → `, que requer Licença Prêmio, pelo período de … a …`; sem escolha → colchetes `[DATA INICIAL]` / `[DATA FINAL]`. `@ha_nao_ha@`: **Gera contrato** → `não há`; **Não gera** → `há` (azul de revisão). `@componente_curricular@` vem de `ProcessoLP.habilitacao` (estado do relatório); vazio → `[COMPONENTE CURRICULAR]` (âmbar). CRE: `@ramo_confirmacao_cre@` — Não → texto de confirmação (azul); Sim + fundamentos → prosa de divergência com o colchete interno preenchido (`; ` entre vários, azul); sem escolha → alternativas confirma/divergência com barra entre colchetes (âmbar); Sim sem fundamento ainda → prosa azul com o colchete interno âmbar. Na conclusão **Gera contrato**, o trecho “pelo período de data a data” sai do parágrafo e entra `@periodos@`, a mesma lista do SUPLIC (`html_lista_periodos`: a primeira fatia fecha o quinquênio já aberto, quando `quinquenios` do estado tiver 1 ou 2 meses usufruídos; o restante segue em blocos de 3; o fim é o mesmo dia somando os meses da fatia; a seguinte começa no dia seguinte). A lista fica entre parágrafos e a frase segue depois, no `[enquadrável/não enquadrável]`. Sem data ou sem meses, `@periodos@` fica e vira colchete pendente. Colchetes literais `[havendo/não havendo]`, `[enquadrando-se/não se enquadrando]`, `[enquadrável/não enquadrável]`, as três soluções do **Não gera** e os três `[Nº]` de déficit nascem com `lp-revisao-pendente` (âmbar). A frase fixa da conclusão (`acarretará…` / `não acarretará…`) nasce com `lp-revisao-sistema` (azul). Nada disso (período, confirmação, fundamentos) é gravado em `eventos_json`. Administrativo continua com um select só (**Documento da CRE/Unidade**) e sem esses radios. `<INSERIR_QTD_AULAS>`, em **Gera contrato** e nos dois modelos de professor, vira o inteiro já guardado na página (inclusive 0), em azul (`lp-revisao-sistema`). Sem número ainda, ou se a consulta falhou, o placeholder permanece em âmbar. Se a resposta chegar com o editor aberto, o placeholder ainda no Corpo e a pessoa não tiver editado, a página troca só `<INSERIR_QTD_AULAS>`. Se ela já editou o Corpo, o texto fica como está. **Não gera contrato** de cargo administrativo não usa esse número. `@codigo_funcao@` é o `Funcao.id` da modulação vigente com zero à esquerda em 3 dígitos (ex.: `027`); sem função, `[CÓDIGO FUNÇÃO]` pendente. Sem nome de função, `@funcao@` vira `[FUNÇÃO]` pendente. O card do servidor não mostra esse código. No preview (professor e administrativo), o HTML marcado com `lp-revisao-sistema` (azul-escuro `#1e3a5f`: o sistema preencheu) e `lp-revisao-pendente` (âmbar-escuro `#7a4a00`: ainda falta escolher) aparece em negrito com o interruptor **Cores da revisão** (e a legenda ao lado) no rodapé do modal no passo dos editores, ligado ao abrir. Desligar o interruptor deixa a letra preta e sem o negrito de revisão, sem apagar os spans; o sublinhado dos links permanece. O Assunto continua em `<strong>`; os títulos de seção do professor (`Item_Nivel1`) não usam `<strong>` — o negrito e a numeração vêm da classe. Links de evento montados pelo preview levam a classe no próprio `<a>` (azul + sublinhado, sem a cor antiga `#0563c1`). Alterar um trecho azul ou âmbar remove a classe na hora; aquele trecho fica preto e não volta com o interruptor. Falha de template, de dados do servidor ou de documento da CRE/Unidade (ausente ou não encontrado no SEI): flash e reload, sem ir aos editores. **Voltar** volta ao select sem gravar. **Fechar** fecha sem gravar. **Visualizar** de novo remonta os editores com o modelo e o documento da CRE/Unidade que estiverem no passo. Trocar o select troca o 3º parágrafo (administrativo) ou a conclusão (professor). O booleano `gera_contrato` gravado no **Incluir no SEI** é o da opção escolhida.

**Citar documento** lista os eventos já gravados no processo (no mínimo o anexo) e insere o número como âncora com `LinkAcesso`, no editor focado ou no Corpo — sublinhado, sem classe de revisão e sem `#0563c1`. Não lista a árvore do SEI. **Incluir no SEI** manda uma **cópia** do HTML dos editores sem spans/classes de revisão (o editor aberto não é limpo se o SEI recusar), mesmo vazio, e o id do select (`gera_contrato` ou `nao_gera_contrato`). O documento oficial no SEI segue preto; `<strong>` do Assunto permanece; títulos de seção do professor vão como `Item_Nivel1` limpo (estilo SEI, sem Inter inline). Série `291`, Tipo `G`, unidade `10994`, interessado com o nome do servidor. O POST leva `conteudo_secoes`: Endereçamento-assunto, Corpo do Texto, e as duas seções seguintes vazias (Data do Documento, Nome e cargo/função do servidor). O booleano não sai do texto. Não usa `conteudo_secoes_editado_ou_none` nem as rotas `salvar_dados_despacho` e `preview_despacho`. Se o SEI aceitar, o mesmo commit grava `ProcessoLP.gera_contrato` e `evento_despacho_gemos` (`DocumentoFormatado`). Se o SEI recusar, não grava. Se o commit falhar depois do SEI, a resposta devolve o número e não inclui de novo. Se o despacho já existir, HTTP 409. Não altera `status_id`. Sucesso: flash e reload.

A função não escolhe o HTML. Professora em função administrativa (como Dinamizadora de Biblioteca) usa o modelo de professor; se a função precisar constar, a pessoa escreve no preview. Frase de referência, sem cálculo automático de horas: `Informa-se que, em caso de eventual concessão do benefício, haverá necessidade de substituição por meio de contratação temporária, haja vista a inexistência de professor com carga horária disponível para assumir a função (Nome da função - código), com N horas semanais mais N aulas semanais, conforme registro constante do evento SEI nº (número).`

**Gerar despacho** na listagem (status 4) abre esta mesma URL, com `processo` e `vinculo_id`.

Campos que a view não tem (comparativo financeiro, porte da lotação, escolaridade detalhada, **data da modulação**) saem vazios no PDF live. `NM_TABELA_MODULACAO` é o nome da tabela de origem (situação da modulação), não uma data — não vai na coluna Data da Modulação. `graduacao` preenche o curso, se vier. Cargo usa `cargo_id` e `nivel_salarial` do vínculo.

O campo **Cargo** imprime o mesmo texto da ficha, com vírgula e aspas. `cargo_id` 1–4 ou nome `P-IV`: `Professor, Classe IV, Nível "G"`. `cargo_id` 5–8: `Professor Assistente, Nível "A", Referência "H"`. Os demais mantêm a descrição e, com letra, fecham com `Referência "H"`. O sufixo ` - 22.493` sai do nome. Sem letra de salário, não entra `Nível` nem `Referência` no fim. A letra vem de `SGDP_VINCULOS.nivel_salarial`.
O campo **Cargo** imprime o mesmo texto da ficha, com vírgula e aspas. `cargo_id` 1–4 ou nome `P-IV`: `Professor, Classe IV, Nível "G"`. `cargo_id` 5–8: `Professor Assistente, Nível "A", Referência "H"`. Os demais mantêm a descrição e, com letra, fecham com `Referência "H"`. O sufixo ` - 22.493` sai do nome. Sem letra de salário, não entra `Nível` nem `Referência` no fim. A letra vem de `SGDP_VINCULOS.nivel_salarial`.

| Função | Camada | Rota |
|--------|--------|------|
| Página (listagem) | Portal | `GET /sistema_de_licenca_premio/relatorio_de_modulacao` |
| PDF (preview) | Portal | `POST /sistema_de_licenca_premio/emitir_relatorio_de_modulacao` |
| Página (listagem) | Portal | `GET /sistema_de_licenca_premio/relatorio_de_modulacao` |
| PDF (preview) | Portal | `POST /sistema_de_licenca_premio/emitir_relatorio_de_modulacao` |
| Enviar ao SEI | Portal | `POST /sistema_de_licenca_premio/enviar_relatorio_de_modulacao` |
| Dados da view | API | `POST /api/sistema_de_licenca_premio/buscar_dados_relatorio_de_modulacao` |
| Estado do anexo e do despacho | API | `POST /api/sistema_de_licenca_premio/estado_relatorio_de_modulacao` |
| Estado do anexo e do despacho | API | `POST /api/sistema_de_licenca_premio/estado_relatorio_de_modulacao` |
| Anexo SEI | API | `POST /api/sistema_de_licenca_premio/enviar_relatorio_de_modulacao` |
| Preview do despacho GEMOS | Portal | `POST /sistema_de_licenca_premio/preview_despacho_gemos` |
| Total de aulas do despacho | Portal | `POST /sistema_de_licenca_premio/total_aulas_despacho_gemos` |
| Despacho GEMOS | Portal | `POST /sistema_de_licenca_premio/enviar_despacho_gemos` |
| Link para citar | Portal | `POST /sistema_de_licenca_premio/link_documento_despacho_gemos` |
| Despacho SEI | API | `POST /api/sistema_de_licenca_premio/enviar_despacho_gemos` |
| Link para citar | API | `POST /api/sistema_de_licenca_premio/link_documento_despacho_gemos` |

Arquivos: `pagina_relatorio_de_modulacao.html`, `pdf/relatorio_de_modulacao.html`, `pdf_builder.build_relatorio_de_modulacao_pdf`, `relatorio_de_modulacao_lp.py`. Detalhe da API: [`relatorio-de-modulacao.md`](../../../sgdp/docs/licenca-premio/relatorio-de-modulacao.md).
| Preview do despacho GEMOS | Portal | `POST /sistema_de_licenca_premio/preview_despacho_gemos` |
| Total de aulas do despacho | Portal | `POST /sistema_de_licenca_premio/total_aulas_despacho_gemos` |
| Despacho GEMOS | Portal | `POST /sistema_de_licenca_premio/enviar_despacho_gemos` |
| Link para citar | Portal | `POST /sistema_de_licenca_premio/link_documento_despacho_gemos` |
| Despacho SEI | API | `POST /api/sistema_de_licenca_premio/enviar_despacho_gemos` |
| Link para citar | API | `POST /api/sistema_de_licenca_premio/link_documento_despacho_gemos` |

Arquivos: `pagina_relatorio_de_modulacao.html`, `pdf/relatorio_de_modulacao.html`, `pdf_builder.build_relatorio_de_modulacao_pdf`, `relatorio_de_modulacao_lp.py`. Detalhe da API: [`relatorio-de-modulacao.md`](../../../sgdp/docs/licenca-premio/relatorio-de-modulacao.md).

## Rotas

| Função | Camada | Rota |
|--------|--------|------|
| Tela / botão Certidão | Portal | `GET /sistema_de_aposentadoria/aposentadoria` |
| Gerar documento | Portal | `POST /sistema_de_aposentadoria/criar_documento` |
| Gravar evento + status LP | API | `POST /api/sistema_de_licenca_premio/registar_evento_criado` |

Body da API:

```json
{
  "numero_processo": "<protocolo SEI>",
  "documento_gerado": "<DocumentoFormatado>",
  "status_processo": "3"
}
```

`status_processo` é `"3"` (CONSTA) ou `"6"` (NADA CONSTA). A API só grava esse status na linha nova ou quando o processo está no status 2.

Arquivos:

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/routes/sistema_de_cadastro_de_processos/sistema_de_cadastro_de_processos.py` |
| Portal-SGDP | `app/services/sistema_de_cadastro_de_processos/criar_documento.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` (GEMOS) |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/pdf_builder.py` (`build_relatorio_de_modulacao_pdf`) |
| sgdp | `app/services/api/sistema_de_licenca_premio/ocorrencias_lp.py` (`registar_evento_criado_service`) |
| sgdp | `app/services/api/sistema_de_licenca_premio/relatorio_de_modulacao_lp.py` |
| sgdp | `app/services/painel_sgdp/dashboard_matriz.py` (view de modulação) |

## Documentação relacionada

- [Fluxograma do processo](fluxograma-processo.md) — CORSET (certidão PAD) e GEMOS (relatório de modulação)
- [Despacho SUPLIC](despacho-suplic.md) — documento que a certidão referencia
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md) — schema de `eventos_json`
- [Siglas e unidades SEI](../../../sgdp/docs/siglas-e-unidades-sei.md) — CORSET `16095`, GEMOS `10994`
