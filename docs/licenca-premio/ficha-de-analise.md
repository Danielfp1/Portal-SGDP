# Análise — Licença Prêmio

**Data:** 22/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

A página **Análise** muda conforme o `status_id` do processo (IDs não mudam):

- **1 Análise SUPLIC:** vínculo, servidor, tabelas de cálculo, **Recalcular**, coluna **Confirmar** e **Elaborar despacho**. A busca e a troca de vínculo ficam no modal **Buscar servidor**. Com `vinculo_id` já gravado, o modal abre em **Não é esse vínculo ou servidor?**. Sem cards Dados do Processo / Movimentações, sem **Emitir PDF** e sem **Enviar ao SEI**.
- **5 Ficha de análise:** os cards da ficha, **Emitir PDF** e **Enviar ao SEI**. Sem **Recalcular**, sem coluna **Confirmar** e sem **Elaborar despacho**.
- **7 Indeferido:** vínculo e servidor; **Elaborar despacho**. Sem Recalcular e sem cards da ficha.
- **8 Despacho Concessório:** vínculo e servidor; **Gerar despacho concessório**. Sem Recalcular e sem cards da ficha. `evento_requerimento` e `evento_ficha_analise` já no JSON: o modal só mostra o link (sem select). Se faltar a ficha, pede o número deste processo. Na prorrogação, o concessório anterior é sempre número digitado (outro processo; sem select deste processo).

O PDF continua sendo o documento principal da SUPLIC (substituto do Access). O cálculo no PDF usa os quinquênios já persistidos (`buscar_quinquenios`). A tela **Cálculo** da home permanece como via avulsa (sem processo).

## Onde acessar

```
GET /sistema_de_licenca_premio/ficha_de_analise?processo=<protocolo-sei>&cpf=<cpf>
GET /sistema_de_licenca_premio/ficha_de_analise?vinculo_id=<id>&processo=<protocolo-sei>
```

Entrada principal: botão **Analisar** em [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md). Status 1: `processo` e `cpf`; `vinculo_id` na query se a row já tiver. Status 5: `vinculo_id` + `processo`.

O card da home continua apontando para a mesma rota (sem query). Sem processo, buscar por CPF ou nome e escolher o vínculo não chama `associar_vinculo` e não grava `ProcessoLP`. `history.replaceState` atualiza `vinculo_id`. Com vínculo: tabelas, **Recalcular**, coluna **Confirmar**, cards da ficha e **Emitir PDF**. **Enviar ao SEI** e **Elaborar despacho** ficam ocultos. Nº Processo SEI fica em branco e readonly. **Voltar** vai para a home. `buscar_dados_ficha` com `processo` vazio devolve servidor, idade e `processo_aposentadoria`, com `status_id` nulo e sem eventos.

Com processo, `buscar_dados_ficha` devolve `status_id`: **Recalcular** e a coluna **Confirmar** no status 1; no status 5 os dois ficam ocultos. **Elaborar despacho** nos status 1, 7 e 8 (rótulo **Gerar despacho concessório** no 8). Cards da ficha, **Emitir PDF** e **Enviar ao SEI** no status 5. Na ficha sem processo, o preview do PDF não recebe `onEnviarSei`.

`voltar_href`: listagem, se a tela abriu com `processo`; senão, home do LP.

Com `?processo=` na URL, o número aparece no topo (abaixo do título **Análise**) e, nos modais **Despacho** e preview do PDF, abaixo do título com o rótulo **Processo:**. Clique abre o processo no SEI (`POST /get_link_processo` com `"inline": true` — sem flash/reload). Falha: alerta na página, no modal Despacho ou no header do PDF, conforme o contexto. O input readonly **Nº Processo SEI** do card (status 5) permanece.

## Vínculo no status 1

Sem `vinculo_id` na URL, a página não redireciona. O modal **Buscar servidor** abre sozinho. O analista busca o servidor (CPF da linha pré-preenche) e escolhe o vínculo. O card **Servidor** só mostra os dados, sem o formulário. `POST /sistema_de_licenca_premio/associar_vinculo` grava `ProcessoLP.vinculo_id` e `RegistroInteressados`, sem incluir documento no SEI. A listagem continua **Analisar** até existir despacho.

Com `vinculo_id` já na URL, **Não é esse vínculo ou servidor?** abre o mesmo modal. A escolha atualiza o card e o de cálculo. A busca não associa sozinha: o select começa em **Selecione o vínculo** e a troca ocorre no `change`, no mesmo `POST /associar_vinculo`. Depois do sucesso, o modal fecha e `history.replaceState` atualiza `vinculo_id`. Despacho da etapa já gravado: a API recusa (409) e o alerta do modal mostra a mensagem. O mesmo link vale na ficha sem processo, depois que o vínculo foi escolhido. Sem vínculo, o card também tem o botão **Buscar servidor**, que reabre o modal.

## Recalcular (status 1 e ficha sem processo)

No status 5, **Recalcular** e a coluna **Confirmar** ficam ocultos. Nas tabelas de afastamentos e de licenças-prêmio concedidas, a linha que não entra no cálculo fica tachada (amarela desmarcada); o amarelo permanece. O PDF de afastamentos continua sem essas linhas. Na ficha sem processo, os dois controles aparecem junto com os cards da ficha e as linhas não ficam tachadas.

Com vínculo escolhido, **Recalcular** dispara `POST /sistema_de_licenca_premio/calcular_vinculo` (`vinculo_id`, `processo` quando a página tem processo, e opcionalmente `afastamentos_confirmados`, `lp_confirmadas` e `usar_inicio_averbacao`). O Portal calcula quinquênios daquele vínculo (averbação, afastamentos, `incluir_quinquenios`) e marca LPs usufruídas de 90 dias (`marcar_lp_usufruidas`). Por padrão não usa ocorrências com `sujeito_confirmacao`. No status 1, a última coluna **Confirmar**: linhas amarelas têm checkbox editável (as marcadas entram naquele Recalcular); as demais já vêm marcadas e travadas. O flag `sujeito_confirmacao` **não** é gravado; a linha continua amarela.

Com processo, o POST manda `processo` e, depois do cálculo, a API grava `ProcessoLP.ocorrencias_confirmadas_json` (`afastamentos` e `lp`: só ids das amarelas marcadas). Check sem Recalcular não grava. Ao reabrir, os checks saem desse JSON (`null` = as duas listas vazias). O `sessionStorage` deixa de ser a fonte desses checks. Sem processo, os checks continuam no `sessionStorage` (`lp-confirmados-{vinculoId}`). O checkbox *Usar a data de início da averbação* continua no `sessionStorage` nos dois casos.

Com averbação, o wrap do Recalcular ganha o checkbox *Usar a data de início da averbação como início do cálculo* (padrão desmarcado). O estado também fica no `sessionStorage` do vínculo. Desmarcado: quinquênios começam em `Vinculo.data_inicio` e o marco 2020 soma os dias inclusivos da averbação (`AVERBAÇÃO: N dias` no último adquirido, se o fim passar do marco original). Marcado: o 1º quinquênio começa no menor `data_de_inicio` das averbações; o marco **não** é deslocado; a justificativa do 1º quinquênio registra `INÍCIO: averbação dd/mm/aaaa | intervalo à nomeação: N dias`. Sem averbação, a flag é ignorada e o checkbox some. O lote (`calculo.py`) não tem a opção.

Não importa os scripts de lote (`calculo.py` / `marcar_lp_usurfruidos.py` — SQL no import). Serviço: `calculo_vinculo_lp.py`. Cada período nasce ADQUIRIDO: afastamento que ficou de fora naquele Recalcular não repassa o status ao seguinte. Os dias contam a partir do início do período; o trecho da licença anterior a essa data não soma. Sucesso: flash + `reload: true` para atualizar as tabelas. Erro: alerta inline. O botão fica entre as tabelas de LP concedidas e de quinquênios.

## Elaborar despacho (status 1, 7 e 8)

Com vínculo escolhido, o botão **Elaborar despacho** (no status 8: **Gerar despacho concessório**) abre o modal **Despacho**: **Modelo do despacho** (recomendado pela API, com alerta de motivo; o analista pode trocar), **Início do gozo** (obrigatório nos concessórios) e documento de requerimento. Se `evento_requerimento` ou `evento_ficha_analise` já estão no `eventos_json`, o modal não pede de novo: mostra o número com **Abrir no SEI**. Só lista documentos deste processo quando falta um desses dois. No modelo de prorrogação, **Despacho concessório anterior** é campo numérico (outro processo; sem select). O número da ficha passa por `validar_evento_documento` no blur (precisa ser deste processo); o concessório anterior valida existência no SEI, sem exigir este processo. Sem os mínimos, **Visualizar** e **Incluir no SEI** não geram documento. Footer do primeiro passo: **Visualizar**. O preview (mesmo modal) mostra Endereçamento e Corpo editáveis, já com os tokens preenchidos; **Citar documento** (ícone SEI ao lado do select + **Inserir**; eventos do `eventos_json` + requerimento do passo 1) insere o número com link do SEI; **Voltar** | **Incluir no SEI**. Não há campo de meses nem segunda busca de CPF/vínculo. Preview: `POST preview_despacho` com `template_id` (consulta `LinkAcesso`; não inclui documento). Inclusão: `POST salvar_dados_despacho` com `conteudo_secoes` editado e `template_id`. A API grava a chave da etapa (`evento_despacho_suplic`, `evento_despacho_indeferido` ou `evento_despacho_concessorio`) e recusa (409) se essa chave já existir. Sucesso: flash + volta à listagem (ação vira **Assinar despacho**). Detalhe: [despacho-suplic.md](despacho-suplic.md).

## Cálculo (inline)

Após o vínculo, quatro tabelas na própria página (sem modal), nesta ordem: averbações, ocorrências de afastamentos, licenças-prêmio concedidas e quinquênios. Mesmas rotas de `/calculo`. A tabela de averbações (`POST /sistema_de_licenca_premio/buscar_lp_averbacoes`) lista as ocorrências do mesmo filtro do Recalcular: tipo *Averbação de Tempo de Serviço Público para Concessão de Gratificação Adicional por Tempo de Serviço*, sem invalidação. Colunas: data início, data término, dias (intervalo inclusivo, campo `dias`) e tipo. Sem coluna Confirmar — averbação sempre entra no cálculo. Sem registro: *Nenhum registro*. Com registro, abaixo da tabela: *Entre o término da averbação (dd/mm/aaaa) e a nomeação (dd/mm/aaaa) há N dia(s).* N são os dias *entre* as datas (sem os extremos): `max(0, (Vinculo.data_inicio − maior data_de_termino).days − 1)`. Término no dia anterior à nomeação → 0; término no mesmo dia ou depois → 0 (as duas datas continuam visíveis). Várias averbações: o intervalo usa o maior término; a opção do Recalcular usa o menor início. A API devolve esse resumo em `intervalo_ate_nomeacao` (`data_inicio_averbacao`, `data_termino_averbacao`, `data_inicio_vinculo`, `dias`). O mesmo texto aparece na tela **Cálculo** da home (listas compartilhadas). A tabela de afastamentos traz data início, data término, quantidade de dias (intervalo inclusivo, campo `dias` de `buscar_afastamentos_lp_novo`), tipo da ocorrência e, no status 1, **Confirmar** no fim. O que começa na data de corte ou depois não entra (professor 28/04/2020, demais cargos 30/07/2020). Quem começa antes e termina nessa data ou depois volta com término no dia anterior e `dias` só até esse dia. Linhas amarelas (`sujeito_confirmacao`) têm checkbox editável; as demais já vêm marcadas e travadas. Cadastro GEVAN entra nessa tabela pelo nome da licença. Sem **Confirmar**, o Recalcular continua ignorando a linha amarela. A tabela de quinquênios traz ordem, início, fim, status, se foi usufruído (`Quinquenios.usufruida` — `Sim` ou `-`) e justificativa. Com status `INTERROMPIDO`, a coluna Ordem fica em branco (a linha continua vermelha). Na tela Cálculo o número da ordem continua visível. O flag `usufruida` é preenchido no Recalcular por blocos de 90 dias (`marcar_lp_usufruidas`), não pela procedure de meses do ranking. Não há inclusão manual de LP. No status 1, **Recalcular** (entre LP concedidas e quinquênios) grava de novo os quinquênios e as LPs usufruídas daquele vínculo.

## Campos e fontes

### Card 1 — Servidor (somente leitura)

| Campo exibido | Fonte |
|---|---|
| Nome | `Servidor.nome` |
| CPF | `Servidor.cpf` |
| Nº do vínculo | `Vinculo.vinculo` (número RH; não é `vinculo_id`) |
| Cargo | `Vinculo.cargo.descricao` |
| Função | `Modulacao.funcao.descricao` da modulação vigente (`funcao` em `buscar_dados_ficha`) |
| Lotação | `Modulacao.unidade.nome_folha` |
| CRE | `Modulacao.unidade.coordenacao_regional.nome` |
| Nomeação | `Vinculo.data_inicio` (data de início do vínculo = posse/nomeação) |
| Idade | Calculada de `Servidor.data_nascimento` |

Vazio aparece como traço. A busca e a troca ficam no modal **Buscar servidor**: o número é o `value` da opção (`vinculo_num`) e a função é `#detalhe-funcao`. Esses dados são carregados via `POST /sistema_de_licenca_premio/buscar_dados_ficha` ao abrir a página. A Habilitação do card Dados do Processo continua o texto do analista (`ProcessoLP.habilitacao`); o merge da ficha não sobrescreve `funcao`.

### Card 2 — Dados do Processo (status 5 e ficha sem processo)

| Campo | Origem | Editável |
|---|---|---|
| Nº Processo SEI | Query param `?processo=` (em branco sem processo) | Não (readonly) |
| Nº Evento (Requerimento) | `ProcessoLP.eventos_json.evento_requerimento` | Sim — obrigatório se ausente |
| Processo de Aposentadoria | `RankingLP.processo_aposentadoria` | Sim (pode corrigir). Sem valor: campo em branco, sem placeholder |
| Qtd Licenças (meses) | `ProcessoLP.qtd_meses_solicitado` | Sim |
| Data inicial do gozo | `ProcessoLP.data_inicial_gozo` | Sim (analista preenche) |
| Tipo (Adm./Judicial) | `ProcessoLP.tipo_processo` (`administrativo` ou `judicial`) | Sim — radio manual (futuro: derivar de `ProcessosGoiasprev.classficacao`). Não altera `RankingLP.tipo_cargo` |
| Gera Contrato | `ProcessoLP.gera_contrato` | Sim — checkbox |
| Habilitação | `ProcessoLP.habilitacao` | Sim — texto livre do analista |
| Motivação / Observação | `ProcessoLP.observacao` | Sim — observação livre do analista |

> **Nº Evento**: se `evento_requerimento` estiver nulo no `ProcessoLP.eventos_json`, um aviso amarelo aparece solicitando que o analista preencha. O número é necessário para o **Despacho Concessório**.

### Card 3 — Movimentações (status 5 e ficha sem processo)

Datas dos atos administrativos. Campos: Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção, Cancela Opção. Com processo, ficam em `ProcessoLP.movimentacoes_json` (chaves `contrata`, `nomeia`, `exonera`, `rescinde`, `enquadra`, `opcao`, `cancela_opcao`; valor `YYYY-MM-DD` ou `null`). A chave `nomeia` é o input `mov_nomeia`.

**Nomeia** é pré-preenchido com `Vinculo.data_inicio` só enquanto o JSON ainda não foi gravado (editável). Depois do primeiro **Emitir PDF** ou **Enviar ao SEI**, reabre o valor salvo — inclusive vazio. No PDF, Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção e Cancela Opção saem em `DD/MM/YYYY` (`formatar_data_br`).

## Geração do PDF (preview)

Rota: `POST /sistema_de_licenca_premio/emitir_ficha_de_analise`

**Emitir PDF** abre o preview no modal. Não escreve no SEI. Com processo, antes do PDF a rota grava os campos da ficha em `POST /api/sistema_de_licenca_premio/salvar_dados_ficha` (sem documento SEI e sem mexer em `eventos_json`). O footer do modal traz **Enviar ao SEI** (mesmo POST de envio, que grava os campos de novo). Sem processo, não grava `ProcessoLP` e o preview não recebe `onEnviarSei`. Fechar ou Baixar não inclui documento. O PDF em si não é editável.

O PDF é montado por `gerar_ficha_de_analise_pdf_bytes` que:

1. Re-busca dados do servidor via `buscar_dados_do_servidor_service(vinculo_id)`.
2. Busca afastamentos via API (`buscar_afastamentos_lp_novo`). Com processo, filtra com `ocorrencia_entra_no_calculo` e os ids de `ocorrencias_confirmadas_json.afastamentos` (`null` = listas vazias: entram as travadas e ficam de fora as amarelas). A soma de afastamento usa essa lista. Sem processo, a tabela segue com todos os afastamentos. Quinquênios continuam os já gravados pelo Recalcular.
3. Busca averbações via API (`buscar_lp_averbacoes`).
4. Busca quinquênios via `buscar_quinquenios_calculo_service(vinculo_id)`. O PDF usa `status_q` (coluna Status) e `usufruida` (X na coluna Usufruída).
5. Grava `analista_nome` da sessão (`session["servidor"]["nome"]`) — quem emite o PDF; ignora o hidden do formulário se vier vazio.
6. Combina com os campos do formulário enviados via POST JSON.
7. Número do vínculo no PDF: `Vinculo.vinculo` (número RH), não o `vinculo_id`.
8. **Gera / não gera contrato:** marca **X** no quadrado correspondente ao checkbox do formulário.

A tabela de afastamentos do PDF imprime `tipo_de_ocorrencia` como está gravado, só com o nome da licença. A coluna `origem` não entra na geração.

## Enviar ao SEI

Rota Portal: `POST /sistema_de_licenca_premio/enviar_ficha_de_analise`  
API: `POST /api/sistema_de_licenca_premio/enviar_ficha_de_analise`

O Portal grava de novo os campos da ficha (`salvar_dados_ficha`), gera o mesmo PDF do preview, envia em base64 para a API LP e a API inclui documento **Tipo R** no SEI (unidade `12479`). O Portal **não** chama `/api/sei_api` direto e **não** escreve SQL de `ProcessoLP`.

| Item | Valor |
|------|--------|
| `Tipo` | `R` |
| `IdSerie` | `808` (anexo PDF; mesma série da modulação GEMOS) |
| `NomeArvore` | `Ficha de Análise` |
| `NomeArquivo` | `ficha_de_analise.pdf` |
| `NivelAcesso` | `0` |
| Chave | `eventos_json.evento_ficha_analise` |

A API revalida perfil SUPLIC, `status_id = 5`, `analista_id` = caller, `vinculo_id` do `ProcessoLP` e ausência de `evento_ficha_analise`. Já existe o evento → HTTP 409. Falha no SEI → rollback. **Não** altera `status_id`.

O envio parte do footer **Enviar ao SEI** no modal do PDF (após **Emitir PDF**). A página ainda tem o mesmo botão, com o mesmo POST.

Sucesso: flash `success` com link do documento e redirect para Processos Atribuídos a Mim. Erro: alerta no modal do PDF (ou inline na ficha, se o clique for na página). Sem `alert()`.

## Endpoints BFF

| Rota | Método | Descrição |
|---|---|---|
| `/sistema_de_licenca_premio/ficha_de_analise` | GET | Abre a tela |
| `/sistema_de_licenca_premio/associar_vinculo` | POST | Grava `vinculo_id` no ProcessoLP (sem SEI) |
| `/sistema_de_licenca_premio/calcular_vinculo` | POST | Recalcula quinquênios e marca LP usufruídas de um vínculo (status 1); aceita `usar_inicio_averbacao`. Com `processo`, a API grava `ocorrencias_confirmadas_json` |
| `/sistema_de_licenca_premio/recomendar_template_despacho` | POST | Recomenda o modelo de despacho (status, ranking, quinquênios) |
| `/sistema_de_licenca_premio/preview_despacho` | POST | Monta o HTML do `template_id` com tokens preenchidos (consulta `LinkAcesso`; não inclui documento) |
| `/sistema_de_licenca_premio/salvar_dados_despacho` | POST | Inclui despacho SUPLIC no SEI (status 1, 7 e 8); aceita `conteudo_secoes` editado, `template_id` e eventos faltantes |
| `/sistema_de_licenca_premio/buscar_dados_ficha` | POST | Retorna dados consolidados (`status_id` e `eventos` preenchidos) |
| `/sistema_de_licenca_premio/get_link_documento` | POST | `LinkAcesso` de um documento; `"inline": true` no preview do despacho (sem reload) |
| `/sistema_de_licenca_premio/get_link_processo` | POST | `LinkAcesso` do processo; `"inline": true` na Análise (sem reload). Listagens seguem com flash/reload |
| `/sistema_de_licenca_premio/buscar_lp_averbacoes` | POST | Lista averbações do vínculo; com registros, inclui `intervalo_ate_nomeacao` |
| `/sistema_de_licenca_premio/emitir_ficha_de_analise` | POST | Com processo, grava os campos da ficha e devolve o PDF (preview). Sem processo, só o PDF |
| `/sistema_de_licenca_premio/enviar_ficha_de_analise` | POST | Gera o PDF e inclui no SEI |

## Fluxo

```
Processos Atribuídos a Mim (status 1 Análise SUPLIC)
    → clica "Analisar"
    → GET /ficha_de_analise?processo=&cpf=[&vinculo_id=]
    → se sem vínculo: escolhe → POST associar_vinculo
    → tabelas de cálculo; Recalcular; Elaborar despacho
    → sem Dados do Processo / Movimentações / Emitir PDF / Enviar ao SEI
Processos Atribuídos a Mim (status 5 Ficha de análise)
    → clica "Analisar"
    → GET /ficha_de_analise?vinculo_id=&processo=
    → JS busca dados consolidados (servidor + ProcessoLP + RankingLP)
    → cards da ficha visíveis
    → Emitir PDF → preview no modal (footer Enviar ao SEI)
    → Enviar ao SEI (modal) → PDF no processo + evento_ficha_analise
Home (card Ficha de análise, sem processo)
    → GET /ficha_de_analise
    → busca CPF ou nome → escolhe vínculo (sem associar_vinculo)
    → replaceState ?vinculo_id=
    → Recalcular, coluna Confirmar, cards da ficha, Emitir PDF
    → sem Enviar ao SEI e sem Elaborar despacho
```

## Permissões

Gate: `acesso_acoes_despacho_suplic_lp()` / `_pode_acoes_despacho_suplic_lp` — hoje só Desenvolvedor (11); no lançamento também SUPLIC (2 e 3).

| Perfil | Acesso |
|---|---|
| Desenvolvedor (11) | Completo |
| SUPLIC (2 e 3) | Mesmo gate do despacho; no preview, travado até `LP_LIBERADO_PARA_UNIDADES` |

## Pendências

- Derivar campo **Tipo** (Adm./Judicial) de `ProcessosGoiasprev.classficacao` quando a regra for definida.

## Relacionado

- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Ações por status e perfil](acoes-por-status-e-perfil.md)
- [Despacho SUPLIC](despacho-suplic.md)
- [Enviar ficha de análise (API)](../../../sgdp/docs/licenca-premio/ficha-de-analise.md)
