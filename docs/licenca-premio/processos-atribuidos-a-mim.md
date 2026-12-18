# Licença Prêmio — Processos Atribuídos a Mim

**Data:** 21/09/2026 (coluna Ação via `acoes[]`; status 3 e 7 = Despacho de Indeferição; status 5 = ficha; status 8 = sequência SUPLIC)  
**Repositórios:** `sgdp`, `Portal-SGDP`
## Contexto

A tela **Processos Atribuídos a Mim** lista os processos de Licença Prêmio a partir de `SGDP_SISTEMA_LP_PROCESSOS`. Card e rotas para SUPLIC (2 e 3), GEVAN (6), GEMOS (8) e Desenvolvedor (11). Sem `analista_id` no endereço, a fila é a de quem está logado. Atribuidor SUPLIC (3) e Desenvolvedor (11) podem abrir a fila de outra pessoa. Analista SUPLIC (2), GEVAN (6) e GEMOS (8) ignoram esse parâmetro. Não usa mais a coluna `ProcessosSEI.atribuicao` nem o botão **Atualizar do SEI**.

**Analisar** (status 1 e 5), **Elaborar despacho** / **Gerar despacho concessório** (status 7 e 8), **Assinar despacho** e **Encaminhar** são ações da SUPLIC na listagem: Usuário analista (2) e Atribuidor (3), além do Desenvolvedor (11). **Elaborar despacho** (página) fica na Análise. A API decide o botão em `acoes[]`; o JS só desenha. Demais papéis veem a lista com `—` na coluna. Matriz: [acoes-por-status-e-perfil.md](acoes-por-status-e-perfil.md). Com `LP_LIBERADO_PARA_UNIDADES = True`, 2 e 3 executam as ações (antes do lançamento, só o 11). Papéis são exclusivos.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Processos Atribuídos a Mim** — 2, 3, 6, 8 e 11 (`acesso_processos_atribuidos_a_mim_lp`) |
| Gate Portal (tela e listagem) | Piso `@acesso_requerido(..., "Usuário")` + `acesso_processos_atribuidos_a_mim_lp()` |
| Gate Portal (Gerar / Assinar / Encaminhar / Ficha) | `acesso_acoes_despacho_suplic_lp()` (11, 2 e 3) |
| Card na home | **Processos Atribuídos a Mim** — 2, 3, 6, 8 e 11 (`acesso_processos_atribuidos_a_mim_lp`) |
| Gate Portal (tela e listagem) | Piso `@acesso_requerido(..., "Usuário")` + `acesso_processos_atribuidos_a_mim_lp()` |
| Gate Portal (Gerar / Assinar / Encaminhar / Ficha) | `acesso_acoes_despacho_suplic_lp()` (11, 2 e 3) |
| Gate API (listagem) | acesso ao sistema LP. Fila do caller; `analista_id` de outra pessoa só para 3 e 11 |
| Gate API (ações de despacho e ficha) | `_pode_acoes_despacho_suplic_lp` (mesmo critério do Portal) |
| Rota GET | `/sistema_de_licenca_premio/processos_atribuidos_a_mim` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/processos_atribuidos_a_mim/listar` |
| Rota POST (buscar novos) | `/sistema_de_licenca_premio/processos_atribuidos_a_mim/buscar_novos_sei` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` (BFF Portal) |
| Rota POST (salvar despacho) | `/sistema_de_licenca_premio/salvar_dados_despacho` (BFF Portal) |
| Rota POST (validar número documento) | `/sistema_de_licenca_premio/validar_evento_documento` (BFF Portal) |
| Rota POST (listar documentos do processo) | `/sistema_de_licenca_premio/listar_documentos_processo` (BFF Portal) |
| Rota POST (detalhar documentos do processo) | `/sistema_de_licenca_premio/detalhar_documentos_processo` (BFF Portal) |
| Rota POST (verificar encaminhar) | `/sistema_de_licenca_premio/verificar_encaminhar_processo` (BFF Portal) |
| Rota POST (link documento) | `/sistema_de_licenca_premio/get_link_documento` (BFF Portal) |
| Rota POST (limpar despacho órfão) | `/sistema_de_licenca_premio/limpar_evento_despacho_etapa` (BFF Portal) |
| Rota POST (substituir despacho órfão) | `/sistema_de_licenca_premio/substituir_evento_despacho_etapa` (BFF Portal) |
| Rota POST (limpar despacho órfão) | `/sistema_de_licenca_premio/limpar_evento_despacho_etapa` (BFF Portal) |
| Rota POST (substituir despacho órfão) | `/sistema_de_licenca_premio/substituir_evento_despacho_etapa` (BFF Portal) |
| API SGDP (link SEI) | `POST /api/sistema_de_licenca_premio/get_link_processo` |
| API SGDP (salvar despacho) | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` |
| API SGDP (validar número documento) | `POST /api/sistema_de_licenca_premio/validar_evento_documento` |
| API SGDP (listar documentos do processo) | `POST /api/sistema_de_licenca_premio/listar_documentos_processo` |
| API SGDP (detalhar documentos do processo) | `POST /api/sistema_de_licenca_premio/detalhar_documentos_processo` |
| API SGDP (verificar encaminhar) | `POST /api/sistema_de_licenca_premio/verificar_encaminhar_processo` |
| API SGDP (link documento) | `POST /api/sistema_de_licenca_premio/get_link_documento` |
| API SGDP (limpar despacho órfão) | `POST /api/sistema_de_licenca_premio/limpar_evento_despacho_etapa` |
| API SGDP (substituir despacho órfão) | `POST /api/sistema_de_licenca_premio/substituir_evento_despacho_etapa` |
| Nível-alvo (tela) | SUPLIC (2 e 3), GEVAN (6), GEMOS (8) + Desenvolvedor (11) |
| API SGDP (limpar despacho órfão) | `POST /api/sistema_de_licenca_premio/limpar_evento_despacho_etapa` |
| API SGDP (substituir despacho órfão) | `POST /api/sistema_de_licenca_premio/substituir_evento_despacho_etapa` |
| Nível-alvo (tela) | SUPLIC (2 e 3), GEVAN (6), GEMOS (8) + Desenvolvedor (11) |
| Nível-alvo (ações de despacho) | SUPLIC: analista (2) e atribuidor (3) + Desenvolvedor (11) |
| Quem acessa a tela hoje | 2, 3, 6, 8 e 11 |
| Quem vê botões de despacho hoje | SUPLIC (2 e 3) e Desenvolvedor (11) |
| Quem acessa a tela hoje | 2, 3, 6, 8 e 11 |
| Quem vê botões de despacho hoje | SUPLIC (2 e 3) e Desenvolvedor (11) |

Atribuidor SUPLIC (3) e Desenvolvedor (11) escolhem outra pessoa e executam a ação do próprio perfil nessa linha. A atribuição não muda. O histórico grava quem clicou. Analista SUPLIC (2), GEVAN (6) e GEMOS (8) ignoram `analista_id` de outra pessoa e seguem com a recusa "não atribuído a você" fora da própria linha. O 3 não ganha ação de GEMOS. O 11 executa a ação do perfil dono daquele status, inclusive GEMOS.

## Fluxo

```mermaid
flowchart LR
    Home[home.html] -->|GET| Tela[processos_atribuidos_a_mim.html]
    Tela -->|POST /processos_atribuidos_a_mim/listar| BFF[Portal BFF]
    BFF -->|POST /api/.../processos_atribuidos_a_mim| API[sgdp API]
    API --> JWT[JWT → Usuario.id]
    JWT --> Query[ProcessoLP.analista_id\n= fila pedida]
```

A entrada dos registros na tabela ocorre pelo **OK** em **Atribuir Processo** (ver [atribuir-processo.md](atribuir-processo.md); papéis em [atribuicao-por-perfil.md](atribuicao-por-perfil.md)) ou pelo botão **Buscar novos no SEI** desta tela.

## Buscar novos no SEI

O botão fica ao lado de **Atualizar**. A listagem devolve `pode_buscar_novos`. O HTML só mostra o botão quando isso é verdadeiro.

| Quem está logado | Fila em que o botão aparece |
|------------------|-----------------------------|
| Analista SUPLIC (2) | A própria |
| Atribuidor (3) e Desenvolvedor (11) | Pessoa da fila é analista SUPLIC (2), atribuidor (3) ou desenvolvedor (11) |
| GEVAN (6) e GEMOS (8) | Nunca, inclusive quando o desenvolvedor abre a fila deles |

A API recusa os mesmos casos. A cadeia é Portal → `POST /api/sistema_de_licenca_premio/processos_atribuidos_a_mim/buscar_novos_sei` → `sei_api`. O Portal não chama SOAP.

O navegador manda `listar`, depois `lote` até acabar, depois `fim`. O overlay mostra `N de M`. Cada etapa cabe no mesmo teto do sync (10s para começar outra consulta, timeout de consulta 15s, timeout da listagem 20s).

`listar` pede a unidade 12479 e tira todo número que já tem linha em `ProcessoLP`, inclusive invalidada, finalizada ou status 0. `lote` consulta o resto. Assunto que não é licença-prêmio é descartado. A linha nova só nasce quando o analista resolvido é o `Usuario.id` da pessoa da fila. Outra pessoa, ou resolução ambígua, não cria linha. A linha é a do sync: status Análise SUPLIC (1), vínculo do interessado quando houver, histórico `incluir_pelo_sync`.

O retrato em `ProcessosSEI` desse número usa `max(ProcessosSEI.data)` da SUPLIC. Sem essa data, a primeira carga pode usar hoje. A data máxima da unidade não avança por causa de um número novo, e ninguém é marcado como concluído.

Falha da listagem: flash `error`, nada gravado, a lista recarrega. Consulta que falha num número segue nos outros. Sem falha, flash `success` com a quantidade incluída. Zero também é `success`: não havia processo novo dessa pessoa. Com falha de consulta, flash `warning` com quantos entraram e quantos falharam. O **Atualizar do SEI** de Atribuir Processo não muda.

## Critérios de listagem (API)

Arquivo: `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py`  
Função: `buscar_processos_atribuidos_a_mim_service()`

| Critério | Valor |
|----------|-------|
| Tabela | `SGDP_SISTEMA_LP_PROCESSOS` (`ProcessoLP`) |
| Filtro | Sem `analista_id` no corpo, `Usuario.id` do caller. Para 3 e 11, o id pedido quando a pessoa existe. Fora desta lista: status 11 (Finalizado), 12 (Finalizado Indeferido) e 13 (Perda de objeto). Outra linha ativa do mesmo número, em outro status, continua. 9 e 10 continuam |
| Invalidado | `invalidado = false` |
| Status | Join com `SGDP_SISTEMA_LP_PROCESSOS_STATUS` |
| Enriquecimento | Snapshot SEI da unidade LP + `RegistroInteressados` quando existirem. `interessados`, `cpf` e `cargo` vêm do servidor do vínculo gravado (`ProcessoLP.vinculo_id`, senão o de `RegistroInteressados`); sem vínculo, texto SEI, CPF vazio e cargo vazio. `cargo` é `Cargo.descricao` | Linhas status 1, 7 e 8 com despacho da etapa: `consultar_documento` para `despacho_assinado`, `link_documento` e `evento_para_assinar`. Cada row inclui `acoes` (`resolver_acoes_processo_lp`). Ação `encaminhar`: a row também traz `unidades_destino` |

## Resposta da API

```json
{
  "status": "success",
  "total": 3,
  "rows": [
    {
      "id": 1,
      "processo": "000012345678901",
      "status_id": 1,
      "status": "Análise SUPLIC",
      "posicao_rank": 12,
      "criterios_posicao": {
        "titulo": "Critérios desta posição",
        "itens": ["Nunca usufruiu LP"],
        "vazio": null,
        "ordenacao": "Tempo de serviço e idade"
      },
      "data_inicio": "01/01/2026",
      "observacao": "",
      "vinculo_id": 12345,
      "vinculo_id_registrado": 12345,
      "vinculo_texto_registrado": "1 - Professor",
      "cpf": "000.000.000-00",
      "assunto": "...",
      "interessados": "Nome do Servidor",
      "cargo": "Professor",
      "marcadores": "",
      "data_autuacao": "01/01/2026",
      "data_envio": "15/01/2026",
      "evento_despacho_suplic": "12345678",
      "evento_para_assinar": "12345678",
      "despacho_assinado": false,
      "link_documento": "https://sei.service.go.gov.br/...",
      "acoes": [
        { "id": "assinar_despacho", "rotulo": "Assinar despacho" }
      ]
    }
  ]
}
```

Erro de permissão (sem acesso ao sistema LP):

```json
{
  "status": "error",
  "message": "Usuário sem acesso ao Sistema de Licença Prêmio."
}
```

HTTP **403**.

Para o 3 e o 11, o sucesso também traz `pode_escolher_fila`, `pessoa` (`id`, `nome`, `eu`) e `opcoes_atribuidos`. Toda listagem com pessoa traz `pode_buscar_novos` (verdadeiro só na fila em que **Buscar novos no SEI** aparece). Id que não é usuário:

```json
{
  "status": "success",
  "pessoa_nao_encontrada": true,
  "message": "Pessoa não encontrada. Exibindo os processos atribuídos a você."
}
```

## Interface (Portal)

Arquivo: `app/templates/sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html`

### Colunas da tabela

Processo (abre no SEI), Status, **Posição**, Data início, Interessados, **Cargo**, CPF, **Vínculo**, Observação, **Ação**. **Posição** fica na largura do número. O JSON ainda traz `assunto`; a tabela não mostra essa coluna. Com o menu lateral fixo, a listagem ocupa a área ao lado da barra, como em Atribuir Processo. Datas, processo, CPF, vínculo e posição ficam centralizados. O restante da linha e do cabeçalho fica à esquerda. Cada linha ativa do analista entra, mesmo com número repetido, exceto status 0, 11, 12 e 13. **Vínculo** é o número do `Vinculo` do `vinculo_id` da linha; vazio sem esse id. Ao lado do número, duas marcas calculadas em todas as linhas ativas, fora do filtro desta tela: triângulo de aviso quando o número tem mais de um vínculo (`Este número de processo tem mais de um vínculo.`); ícone de arquivos vermelho quando outro processo válido, ainda não finalizado, tem o mesmo vínculo (`Há outro processo válido, ainda não finalizado, com este vínculo.`). O triângulo continua amarelo. Sem vínculo, a segunda não aparece. A célula do número chama `anexarMarcasNumeroProcesso` no mesmo ponto em que o botão do SEI entra na célula. Atribuir Processo não tem essas marcas. A ordem é o nome do servidor (A–Z, sem diferença de maiúsculas nem de acento); nome vazio no fim; empate pelo número; o mesmo número, `processo_lp_id` maior primeiro. O clique manda `processo_lp_id` na ficha, no despacho e no encaminhar. A coluna **Observação** é a nota interna. O lápis amarelo, só o ícone, fica na coluna **Ação** de toda linha, ao lado da ação que já existe, também com a célula vazia. O modal grava só esse texto em `POST /consulta_processo/editar_observacao`. Sucesso usa `flash` e recarrega. Vazio grava nulo. Esta tela não edita a motivação.

**Interessados**, **Cargo** e **CPF** saem de `_nome_cpf_servidor_listagem_lp`. Com `ProcessoLP.vinculo_id`, a coluna mostra nome, cargo e CPF do servidor desse vínculo. Se esse id for nulo, usa o vínculo de `RegistroInteressados`. Sem os dois, **Interessados** fica o texto de `ProcessosSEI.interessados`, o CPF fica vazio e o cargo mostra **—**. Nome e cargo longos ficam em duas linhas, com **ver mais** e **ver menos**. O campo JSON continua `interessados`. O `vinculo_id` da linha continua o do registro quando o registro tem vínculo. A listagem não reescreve o snapshot SEI nem consulta o SEI para preencher essa coluna.

**Posição** é o `posicao_rank` já usado em Atribuir Processo e Consulta de Processo: a ordem de pontos do ranking do painel, numerada só entre os vínculos com processo no snapshot atual, incluindo concluídos. O vínculo é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status ou número não altera o número. O clique no cabeçalho alterna a ordem da lista visível: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

### Filtros (cliente)

A API devolve os processos do analista, sem status 0, 11, 12 nem 13 (`POST /processos_atribuidos_a_mim/listar`). O recorte é no browser, sem novo fetch:

| Controle | Critério |
|----------|----------|
| Status | `todos` (padrão) ou `status_id` da linha. Opções: Todos + cada status distinto de `rowsAll` (ordem por id), sem 0, sem 11 e sem 12. Valor 0, 11 ou 12 cai em Todos. Sem “Sem status LP”. |
| Processo, nome ou CPF | Em `rowsVisiveisFromAll`. Com letra, trecho do nome exibido (minúsculas, sem acento), no texto digitado. Só com dígito, o processo ou o CPF contém o trecho. O que não é letra nem dígito não conta na classificação. Cargo não entra. Vazio ou sem letra e sem dígito não filtra. Uma lupa, 400 ms, Enter na hora. Não grava na URL. Combina em E com o status. |

**Atualizar**, na mesma barra, recarrega a página.

A busca combina com o status. Select **Todos** + campo vazio restaura a lista completa. Paginação usa o recorte. O resumo, na própria fila: lista vazia da API → *Nenhum processo atribuído a você.*; filtro sem match → *Nenhum processo com os filtros atuais.* Na fila de outra pessoa, a lista vazia usa o nome dela.

### Fila de outra pessoa

Select **Atribuído a**, à esquerda do Status. Só o Atribuidor SUPLIC (3) e o Desenvolvedor (11) veem (`pode_escolher_fila`). Analista SUPLIC (2), GEVAN (6) e GEMOS (8) não veem o select. O endereço com id de outra pessoa não muda a lista deles.

Opções: você e quem tem pelo menos um processo na fila (mesma regra da tela, fora status 0, 11, 12 e 13). Nome de A a Z. O rótulo é só o nome; nomes iguais se repetem. O valor é o id. Você entra mesmo sem processo. A resposta traz `opcoes_atribuidos` e `pessoa` (`id`, `nome`, `eu`).

A tela abre em você, no endereço limpo, sem id. Outra pessoa entra como `?analista_id=`. Escolher você de novo tira o parâmetro. Trocar a pessoa recarrega na hora, zera Status, a busca e a ordenação por posição, e abre a fila inteira. Esses filtros valem só enquanto a pessoa não muda e não entram no endereço.

Título em você: **Processos Atribuídos a Mim**. Subtítulo: **Processos de Licença Prêmio atribuídos a você.** Em outra pessoa, os dois usam o nome: **Processos Atribuídos a {nome}** e **Processos de Licença Prêmio atribuídos a {nome}.**

Pessoa real sem processo: o select continua nela, a tabela fica vazia e, se ela não entraria na lista, a opção aparece nesta visita. Id que não é usuário: a API devolve `pessoa_nao_encontrada`. O Portal grava flash `warning` com "Pessoa não encontrada. Exibindo os processos atribuídos a você." e o front abre o endereço limpo, na sua fila.

Voltar de Analisar, da ficha, do despacho (a volta da ficha usa `voltar_href`) e do relatório de modulação devolve a mesma pessoa. A listagem recarrega e os filtros recomeçam. O relatório tem o link **Voltar para Processos Atribuídos a Mim**.

Os botões são os do perfil de quem está logado. `analista_id` da linha não muda.

### Coluna Processo

Clique no número abre o processo no SEI:

```mermaid
sequenceDiagram
    participant UI as processos_atribuidos_a_mim
    participant Portal as Portal_BFF
    participant API as sgdp_LP_API
    participant SEI as sei_api

    UI->>Portal: POST get_link_processo
    Portal->>API: POST /api/sistema_de_licenca_premio/get_link_processo
    API->>SEI: consultar_procedimento IdUnidade 12479
    SEI-->>API: LinkAcesso
    API-->>Portal: status + link
    alt sucesso
        Portal-->>UI: JSON success + link
        UI->>UI: "window.open(link)"
    else erro
        Portal->>Portal: flash error
        Portal-->>UI: JSON error reload true
        UI->>UI: location.reload
    end
```

1. Portal BFF chama a API SGDP — **não** usa `sei_API_utils` / `/api/sei_api` direto.
2. API SGDP consulta `consultar_procedimento` (unidade SUPLIC `12479`) com `_headers_sei` e devolve `LinkAcesso`.
3. Sucesso: `window.open(link, '_blank')` — **sem** `about:blank` (quebra no pywebview/desktop).
4. Erro: `flash(message, "error")` + JSON `{ reload: true }` → front faz `location.reload()` e o modal `_modal_flash` aparece.

### Coluna Ação

O JS (`montarAcoes`) lê `r.acoes[0]` e desenha pelo `id`. Sem `acoes` (ou lista vazia / `id` desconhecido) → `—`. Não há `if statusId === 1` no front.

Status 1 (SUPLIC 2 e 3, ou 11):

| `id` | Condição | Botão |
|------|----------|-------|
| `analisar` | sem `evento_despacho_suplic` (com ou sem `vinculo_id`) | **Analisar** |
| `assinar_despacho` | com evento e documento **não** assinado (ou falha na consulta SEI) | **Assinar despacho** |
| `encaminhar` | com evento e documento **assinado** | **Encaminhar** |

Status 3 (SUPLIC 2 e 3, ou 11):

| `id` | Condição | Botão |
|------|----------|-------|
| `despacho_indeferido` | sempre | **Despacho de Indeferição** |

Classe CSS: `btn-despacho-indeferido`. Clique nesta entrega: `alert("INDEFERIDO")` (stub).

Status 7 (SUPLIC 2 e 3, ou 11):

| `id` | Condição | Botão |
|------|----------|-------|
| `despacho_indeferido` | sem `evento_despacho_indeferido` | **Despacho de Indeferição** |
| `assinar_despacho` | com evento e documento **não** assinado | **Assinar despacho** |
| `encaminhar` | com evento e documento **assinado** | **Encaminhar** |

Classe CSS da 1ª ação: `btn-despacho-indeferido`. Clique nesta entrega: `alert("INDEFERIDO")` (stub). Assinar e Encaminhar seguem iguais.

Status 5 (SUPLIC 2 e 3, ou 11):

| `id` | Condição | Botão |
|------|----------|-------|
| `analisar` | sempre, com ou sem `motivo_ajuste`, `evento_ficha_analise` e `vinculo_id` | **Analisar** |

Clique em **Analisar** (status 1 ou 5) abre `GET /ficha_de_analise`. No status 1 a query leva `processo`, `cpf` e `vinculo_id` se a row tiver. No status 5 leva `vinculo_id` e `processo`. Sem vínculo, a página pede o servidor e grava com `associar_vinculo`. **Recalcular**, os cards da ficha, **Emitir PDF** e **Elaborar despacho** ficam na página Análise (status 1, com vínculo). No status 5: **Analisar** continua na coluna mesmo com a ficha já no SEI (linhas que ainda não foram reenviadas). Na página: **Recalcular**, **Confirmar** e cards da ficha. Com motivo gravado, o texto aparece no topo, só leitura. O envio fica no modal do PDF (com alerta para substituir a ficha já incluída). O envio aceito pelo SEI passa a linha para o status 6. Detalhe da tela: [ficha-de-analise.md](ficha-de-analise.md).

Status 4 (GEMOS 8 ou 11):

| `id` | Condição | Botão |
|------|----------|-------|
| `gerar_relatorio_de_modulacao` | sem `evento_anexo_gemos` e com `vinculo_id` | **Analisar** |
| `gerar_despacho` | com anexo e sem `evento_despacho_gemos` | **Gerar despacho** |
| `assinar_despacho` | com `evento_despacho_gemos` não assinado | **Assinar despacho** |
| `encaminhar` | com `evento_despacho_gemos` assinado | **Encaminhar** |
| `gerar_relatorio_de_modulacao` | sem `evento_anexo_gemos` e com `vinculo_id` | **Analisar** |
| `gerar_despacho` | com anexo e sem `evento_despacho_gemos` | **Gerar despacho** |
| `assinar_despacho` | com `evento_despacho_gemos` não assinado | **Assinar despacho** |
| `encaminhar` | com `evento_despacho_gemos` assinado | **Encaminhar** |

**Analisar** abre `GET /relatorio_de_modulacao?vinculo_id=&processo=`. Sem processo ou sem vínculo, a página faz flash e volta para esta listagem. **Gerar despacho** abre a mesma URL, com `processo` e `vinculo_id` no botão. Não abre o modal da SUPLIC. **Assinar despacho** abre o documento. **Encaminhar** avisa que o destino não está definido e não chama a rota da SUPLIC. PDF, view, despacho e SEI: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).
**Analisar** abre `GET /relatorio_de_modulacao?vinculo_id=&processo=`. Sem processo ou sem vínculo, a página faz flash e volta para esta listagem. **Gerar despacho** abre a mesma URL, com `processo` e `vinculo_id` no botão. Não abre o modal da SUPLIC. **Assinar despacho** abre o documento. **Encaminhar** avisa que o destino não está definido e não chama a rota da SUPLIC. PDF, view, despacho e SEI: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).

Campos `evento_despacho_suplic`, `despacho_assinado` e `link_documento` continuam na row para o handler. Matriz status × perfil: [acoes-por-status-e-perfil.md](acoes-por-status-e-perfil.md). Verificação de assinatura e flash: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

#### Modal Despacho

O ponto de entrada é a [página Análise](ficha-de-analise.md) (status 1, depois do vínculo). Detalhe do POST e do HTML: [despacho-suplic.md](despacho-suplic.md).

Quem pode usar o sandbox (allowlist 124/15/185 ou Desenvolvedor 11) ainda vê a barra no modal legado da listagem se ela estiver revelada (`Ctrl+Alt+D`); o modal da página Análise não a inclui. Detalhe: [debug-sandbox.md](debug-sandbox.md).
Quem pode usar o sandbox (allowlist 124/15/185 ou Desenvolvedor 11) ainda vê a barra no modal legado da listagem se ela estiver revelada (`Ctrl+Alt+D`); o modal da página Análise não a inclui. Detalhe: [debug-sandbox.md](debug-sandbox.md).

A **análise** abre a partir desta listagem (status 1, com ou sem vínculo, ou status 5). **Elaborar despacho** usa o modal da página Análise (meses + requerimento; o vínculo já está na tela).

**Layout do modal na Análise:** alerta inline; modelo; início do gozo nos concessórios. Requerimento e ficha já no JSON: só o link **Abrir no SEI**. Se faltar um deles: select deste processo à esquerda e ajuda com GIF à direita (modo **Informar número…**). Na prorrogação: campo numérico do concessório anterior (outro processo; sem select).

Se requerimento e ficha já estão no JSON, o modal **não** lista documentos deste processo. Se faltar algum, ao abrir o select já fica habilitado (**Informar número…** na hora) e `POST listar_documentos_processo` preenche os números (timeout do BFF ~30s). Os rótulos `nome (documento) — unidade` chegam depois, em lotes, via `POST detalhar_documentos_processo`; o JS só altera o texto da option, sem resetar a escolha. Lista vazia ou erro SEI: aviso no modal; o analista usa **Informar número…**. Fechar o modal, **Visualizar** ou **Incluir no SEI** cancela o detalhamento em andamento.

#### Listar documentos do processo

Somente leitura. Não substitui `validar_evento_documento`. Acesso: despacho SUPLIC ou GEMOS (8) / Desenvolvedor (11) — o modal do despacho GEMOS usa as mesmas rotas para **Documento da CRE**. Duas fases: números na hora; nome e unidade em segundo plano.
Somente leitura. Não substitui `validar_evento_documento`. Acesso: despacho SUPLIC ou GEMOS (8) / Desenvolvedor (11) — o modal do despacho GEMOS usa as mesmas rotas para **Documento da CRE**. Duas fases: números na hora; nome e unidade em segundo plano.

| Camada | Rota |
|--------|------|
| Portal BFF (números) | `POST /sistema_de_licenca_premio/listar_documentos_processo` |
| API SGDP (números) | `POST /api/sistema_de_licenca_premio/listar_documentos_processo` |
| Portal BFF (rótulos) | `POST /sistema_de_licenca_premio/detalhar_documentos_processo` |
| API SGDP (rótulos) | `POST /api/sistema_de_licenca_premio/detalhar_documentos_processo` |

Fase 1 — body `{ "processo": "<protocolo>" }`. Timeout do BFF ~30s. A API chama só `sei_api/listar_documentos` (unidade `12479`) e devolve os protocolos:

```json
{
  "status": "success",
  "documentos": [
    { "documento": "91384145" }
  ]
}
```

Fase 2 — body `{ "processo": "<protocolo>", "documentos": ["91384145", ...] }` (até 15 por lote). Timeout do BFF ~45s. A API chama `consultar_documento` com `AndamentoGeracao=S` e `Assinaturas=N`, em paralelo (pool pequeno). Cada item enriquecido:

```json
{
  "status": "success",
  "documentos": [
    {
      "documento": "91384145",
      "nome": "Requerimento",
      "unidade_sigla": "SEDUC/CRE-GOIANIA-…",
      "unidade_nome": "Coordenação Regional de Educação de Goiânia"
    }
  ]
}
```

`nome` vem de `Serie.Nome` (senão `Descricao`). Unidade vem de `AndamentoGeracao.Unidade`. Caller com acesso LP. Protocolo que falha no detalhe é omitido; o número continua no select.

`consultar_documento` nessas rotas usa a unidade SUPLIC (`12479`). Documento gerado no SEI (despacho, ofício e equivalentes) só fica visível para outra unidade depois de assinado. PDF e imagem não têm essa restrição.

`consultar_documento` nessas rotas usa a unidade SUPLIC (`12479`). Documento gerado no SEI (despacho, ofício e equivalentes) só fica visível para outra unidade depois de assinado. PDF e imagem não têm essa restrição.

#### Validação de números de documento SEI

| Momento | Comportamento |
|---------|---------------|
| **Escolha no select** | O número vai para o input (oculto) e dispara a mesma validação do blur. |
| **Blur** (sair do campo, modo **Informar número…** ou concessório anterior) | Portal BFF → API LP → `sei_api/consultar_documento`. Feedback inline: tipo (`Serie.Nome`), número e link SEI se válido. Requerimento/ficha: erro se inexistente ou de outro processo. Concessório anterior: erro só se inexistente (`exigir_mesmo_processo: false`). |
| **Submit** | Validação no JS (inline) + BFF + API LP validam o evento no SEI. Erros → alerta inline no modal; sucesso → flash + reload. |

Endpoints:

| Camada | Rota |
|--------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/validar_evento_documento` |
| API SGDP | `POST /api/sistema_de_licenca_premio/validar_evento_documento` |

Body: `{ "processo": "<protocolo>", "evento": "<DocumentoFormatado>", "exigir_mesmo_processo": true }`

Resposta (blur, HTTP 200):

```json
{ "status": "success", "valido": true, "documento_formatado": "92054874", "serie_nome": "Requerimento", "link": "https://sei..." }
{ "status": "success", "valido": false, "message": "Número do documento não pertence a este processo." }
```

No submit, erros de validação e falhas da API aparecem no **alerta inline** do modal (`#modal-despacho-alerta`), posicionado **depois** dos detalhes do servidor e **antes** dos campos de meses/número do documento — sem reload. Sucesso → flash com link do documento + reload.

Chaves JSON da API (`evento`, `evento_requerimento`) permanecem inalteradas; só a nomenclatura **visível ao usuário** usa *número do documento*. A chave `evento_cre` **não** é mais enviada nem gravada.

Feedback **inline** também no **blur** dos campos de número do documento (tipo + link SEI).

#### Persistência ao salvar

| Camada | Rota |
|--------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/salvar_dados_despacho` |
| API SGDP | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` |

Payload enviado pelo browser (modal):

```json
{
  "processo": "00000.000000/2026-00",
  "vinculo_id": 12345,
  "qtd_meses_solicitado": 3,
  "evento_requerimento": "12345678"
}
```

O Portal acrescenta `conteudo_secoes` (HTML montado a partir do template em Z:) antes de chamar a API.

`qtd_meses_solicitado` é opcional: campo vazio ou **Não especificar meses** envia `0`. O HTML do despacho SUPLIC não usa esse valor.

Gravação (um commit, após inclusão bem-sucedida no SEI):

| Campo | Destino |
|-------|---------|
| `vinculo_id` | `ProcessoLP.vinculo_id` + upsert `RegistroInteressados` |
| `qtd_meses_solicitado` | `ProcessoLP.qtd_meses_solicitado` (`0` = não informado ou não especificar meses) |
| eventos analista | `eventos_json.evento_requerimento` |
| despacho SUPLIC | `eventos_json.evento_despacho_suplic` (= `DocumentoFormatado` do SEI) |

Não altera `status_id`. Falha no SEI → rollback (nada persistido). Sucesso: flash com link do documento + `reload: true`. Erro no modal: alerta inline (sem reload).

#### Botão Assinar despacho (status 1, despacho gerado e ainda não assinado)

A listagem consulta `Assinaturas` no SEI (unidade **12479**) só nas linhas `status_id = 1` com `evento_despacho_suplic`. Não grava flag no banco.

1. Clique abre o documento no SEI (`window.open`, sem `about:blank`).
2. Se a row já trouxe `link_documento`, abre direto.
3. Sem link: `POST get_link_documento` com `{ "protocolo_documento": "...", "processo": "..." }`. Erro genérico → flash + reload.
4. Se a API devolver `documento_nao_encontrado` / `code: DOCUMENTO_ORFAO` (protocolo em `eventos_json` sumiu no SEI): modal em dois passos — **Cancelar** não altera o banco; **Incluir outro** chama `limpar_evento_despacho_etapa` (limpa só a chave da etapa), flash + reload (ação volta a **Analisar** / elaborar); **Escolher existente** lista documentos do processo (`listar` + `detalhar`, com **Informar número…**); ao selecionar ou ao sair do campo (blur), chama `validar_evento_documento` e mostra série + número + link **Abrir no SEI** (mesmo feedback do modal de despacho). Ao confirmar, chama `substituir_evento_despacho_etapa` com `{ processo, protocolo_documento }` (valida SEI + pertencimento de novo, grava a chave da etapa), flash + reload, sem abrir o SEI.
5. Depois de assinar no SEI, recarregar a lista para ver **Encaminhar**.
3. Sem link: `POST get_link_documento` com `{ "protocolo_documento": "...", "processo": "..." }`. Erro genérico → flash + reload.
4. Se a API devolver `documento_nao_encontrado` / `code: DOCUMENTO_ORFAO` (protocolo em `eventos_json` sumiu no SEI): modal em dois passos — **Cancelar** não altera o banco; **Incluir outro** chama `limpar_evento_despacho_etapa` (limpa só a chave da etapa), flash + reload (ação volta a **Analisar** / elaborar); **Escolher existente** lista documentos do processo (`listar` + `detalhar`, com **Informar número…**); ao selecionar ou ao sair do campo (blur), chama `validar_evento_documento` e mostra série + número + link **Abrir no SEI** (mesmo feedback do modal de despacho). Ao confirmar, chama `substituir_evento_despacho_etapa` com `{ processo, protocolo_documento }` (valida SEI + pertencimento de novo, grava a chave da etapa), flash + reload, sem abrir o SEI.
5. Depois de assinar no SEI, recarregar a lista para ver **Encaminhar**.

Não há operação SOAP de assinar: a assinatura continua na tela do SEI. A listagem **não** sinaliza órfão no enrichment — só no clique.
Não há operação SOAP de assinar: a assinatura continua na tela do SEI. A listagem **não** sinaliza órfão no enrichment — só no clique.

#### Botão Encaminhar (status 1, despacho gerado e assinado)

1. Clique abre um modal no visual do flash (borda amarela, título **Alerta**, backdrop static): “Tem certeza que deseja encaminhar este processo para {siglas}?”. Duas siglas unidas por “e”. Sem sigla, a pergunta fica genérica. **Cancelar** (ou fechar) não chama a API. **Encaminhar** fecha o modal e dispara `POST verificar_encaminhar_processo` com `{ "processo": "..." }`. As siglas vêm de `unidades_destino` da row (`data-unidades-destino` no botão).
2. API valida `status_id = 1` e `evento_despacho_suplic` no banco; consulta assinaturas no SEI de novo (unidade **12479**).
3. **Não assinado** (listagem desatualizada): flash `warning` com link para o documento + reload (sem `enviar_processo`).
4. **Assinado:** `enviar_processo` SUPLIC (`12479`) → **SGDP** (`15916`, teste), `SinManterAbertoUnidade = S`; `status_id` → **2** (*Análise CORSET*); flash `success` + reload.
5. Após encaminhamento, o processo sai de **Análise SUPLIC** — coluna Ação mostra `—`.

Detalhes e constantes: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md). Produção futura: destino CORSET (`16095`).

#### Schema de `eventos_json`

Coluna `ProcessoLP.eventos_json` (`SGDP_SISTEMA_LP_PROCESSOS`): objeto JSON com IDs/números de eventos SEI do processo. Alguns valores o analista informa no modal; outros o **sistema criará via API** (inclusão de documentos no SEI) e deverá **gravar no banco**.

Schema alvo:

```json
{
  "evento_requerimento": null,
  "evento_despacho_suplic": null,
  "evento_certidao_corset": null,
  "evento_despacho_gemos": null,
  "evento_anexo_gemos": null,
  "evento_ficha_analise": null,
  "evento_despacho_concessorio": null,
  "evento_despacho_indeferido": null
}
```

A chave **`evento_cre` foi removida**. O modal não coleta documento da CRE; a API não persiste essa chave. Linhas antigas que ainda a tiverem perdem `evento_cre` no próximo save (despacho, certidão CORSET, GEMOS, ficha ou sandbox).

As chaves **`evento_despacho_mdl`** e **`evento_anexo_mdl` foram removidas** do schema (nome legado da unidade MDL). No lugar ficaram **`evento_despacho_gemos`** (despacho GEMOS) e **`evento_anexo_gemos`** (PDF do relatório de modulação). A API não grava mais `*_mdl`. Órfãos no banco: script `app/scripts/licença_premio/remover_chaves_mdl_eventos_json.sql`.
A chave **`evento_cre` foi removida**. O modal não coleta documento da CRE; a API não persiste essa chave. Linhas antigas que ainda a tiverem perdem `evento_cre` no próximo save (despacho, certidão CORSET, GEMOS, ficha ou sandbox).

As chaves **`evento_despacho_mdl`** e **`evento_anexo_mdl` foram removidas** do schema (nome legado da unidade MDL). No lugar ficaram **`evento_despacho_gemos`** (despacho GEMOS) e **`evento_anexo_gemos`** (PDF do relatório de modulação). A API não grava mais `*_mdl`. Órfãos no banco: script `app/scripts/licença_premio/remover_chaves_mdl_eventos_json.sql`.

| Chave | Status |
|-------|--------|
| `evento_requerimento` | Gravado pelo modal **Despacho** (select ou número informado pelo analista) |
| `evento_despacho_suplic` | Gravado pela API ao incluir despacho SUPLIC no SEI |
| `evento_certidao_corset` | Gravado ao gerar a Certidão LP no Sistema de Aposentadoria |
| `evento_despacho_gemos` | Despacho GEMOS (modulação) — ficou no lugar de `evento_despacho_mdl` |
| `evento_anexo_gemos` | PDF do relatório de modulação anexado no SEI — ficou no lugar de `evento_anexo_mdl` |
| `evento_despacho_gemos` | Despacho GEMOS (modulação) — ficou no lugar de `evento_despacho_mdl` |
| `evento_anexo_gemos` | PDF do relatório de modulação anexado no SEI — ficou no lugar de `evento_anexo_mdl` |
| `evento_ficha_analise` | Gravado ao incluir a Ficha de Análise no SEI; o envio aceito passa o status de 5 para 6 |
| `evento_despacho_concessorio` | Número do despacho concessório incluído no SEI, em qualquer status. Fora dos status 7 e 8 o mesmo número também fica em `evento_despacho_suplic` |
| `evento_despacho_indeferido` | Gravado ao incluir o despacho de indeferimento no SEI (status 7) |

O save do modal **Despacho** preenche `evento_requerimento` e a chave do despacho incluído (`evento_despacho_suplic`, e `evento_despacho_concessorio` quando o modelo é concessório). Linha antiga com bloco do concessório preenchido e número só em `evento_despacho_suplic`: script `app/scripts/licença_premio/copiar_evento_despacho_concessorio.sql`. A certidão CORSET preenche `evento_certidao_corset`. No status 2, NADA CONSTA avança para 6 e CONSTA para 3. Nos outros status, o `status_id` permanece. Detalhes: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).

Documentos criados no SEI por unidade (mesma lista do [fluxograma](fluxograma-processo.md#documentos-criados-no-sei-por-unidade); os IDs de evento correspondentes devem ir em `eventos_json` quando a inclusão via API existir):

| Unidade | Documentos |
|---------|------------|
| **SUPLIC** | DESPACHO — Encaminhamento concomitante GEMOS e CORSET; FICHA DE ANÁLISE; DESPACHO — Quinquênios/Licenças concedidos |
| **GEMOS** | DESPACHO — Resposta à Regional; MODULAÇÃO do Servidor |
| **CORSET** | CERTIDÃO — Verificação de PAD |
| **SGDP** | OCORRÊNCIA no RH NET; DESPACHO — Encaminhamento concomitante CRE e SUCA |

Outros `status_id` receberão botões em entregas futuras.

### Comportamento

- Paginação no cliente (10 por página)
- Skeleton loading na carga inicial
- Sem botão **Atualizar do SEI**. **Buscar novos no SEI** aparece ao lado de **Atualizar** quando `pode_buscar_novos` é verdadeiro
- Clique no número do processo → abre o SEI (BFF SGDP + flash em erro)

## Arquivos principais

| Repositório | Arquivo |
|-------------|---------|
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/buscar_novos_sei_fila.py` |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/templates/sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html` |
| Portal-SGDP | `app/templates/sistema_de_licenca_premio/home/assets/copiar_num_evento.gif` |

## Verificação manual sugerida

1. Entrar com perfil **GEVAN (6)** ou **GEMOS (8)**: card ativo; lista os processos atribuídos a ele (ou vazia); coluna Ação mostra `—`. Perfis sem gate (ex. CORSET, GEFOP, Analista Final, SGDP): card ausente; URL direta → flash + redirect.
1. Entrar com perfil **GEVAN (6)** ou **GEMOS (8)**: card ativo; lista os processos atribuídos a ele (ou vazia); coluna Ação mostra `—`. Perfis sem gate (ex. CORSET, GEFOP, Analista Final, SGDP): card ausente; URL direta → flash + redirect.
2. Atribuir um processo a si (ou a outro usuário) via **Atribuir Processo** → OK.
3. Abrir **Processos Atribuídos a Mim** com o analista — deve listar a linha em `SGDP_SISTEMA_LP_PROCESSOS`.
4. Clicar no número do processo — deve abrir o SEI em nova aba.
5. Simular falha (processo inválido) — reload + modal flash de erro (regra global Portal: `flask-flash-mensagens.mdc`).
6. Entrar com Desenvolvedor sem processos — mensagem *"Nenhum processo atribuído a você."*
7. Network: Portal → `/api/sistema_de_licenca_premio/get_link_processo` (não `/api/sei_api` no browser).
8. Em **Atribuir Processo**, o clique no número do processo comporta-se igual (abre SEI).
9. Processo com status **Análise SUPLIC** (`status_id = 1`) sem despacho: coluna Ação mostra **Analisar** (com ou sem vínculo); status **Correção** (`status_id = 5`) mostra **Analisar**; status **Consta PAD** (`3`) mostra **Despacho de Indeferição**; status **Indeferido** (`7`) sem `evento_despacho_indeferido` mostra **Despacho de Indeferição**; status **Despacho Concessório** (`8`) sem `evento_despacho_concessorio` mostra **Gerar despacho concessório**; demais status mostram `—`. Clique em **Despacho de Indeferição** (3 ou 7): `alert("INDEFERIDO")`. Perfil não-SUPLIC: `—` nos status 3, 7 e 8.
10. Clicar **Analisar** (status 1) abre a página Análise; com vínculo na row, as tabelas já carregam, junto com os cards da ficha e **Emitir PDF**. Sem vínculo, a página pede o servidor. **Recalcular** atualiza quinquênios e LPs daquele vínculo. **Elaborar despacho** abre o modal **Despacho**. Com `evento_requerimento` no JSON, só o link; senão, select ou **Informar número…**. **Não** há campo Documento da CRE. **Não** há botão **Enviar ao SEI** na página.
11. Escolher (ou informar) o documento de requerimento → **Incluir no SEI** → flash success com **link clicável** para o documento e volta à listagem; `ProcessoLP` com meses/`eventos_json` incluindo `evento_despacho_suplic` e **sem** `evento_cre`. Meses vazio ou **Não especificar meses** grava `qtd_meses_solicitado = 0`; valor `3` grava `3`.
12. No SEI: documento na árvore como **Despacho** (série 291), placeholders corretos no Endereçamento e `@nome_analista@` com o nome do analista logado.
13. Simular processo fechado na unidade SUPLIC → alerta inline no modal; banco inalterado (rollback).
14. Segundo clique com despacho já gerado → alerta inline informando que o despacho já existe.
15. Sem documento de requerimento → alerta inline no modal (sem reload). Meses vazio é válido.
16. Escolher na lista (ou blur no modo manual) com número **válido** do processo → feedback verde com tipo + link *Abrir no SEI*.
17. **Informar número…** com número **inexistente** → feedback vermelho (*não encontrado no SEI*).
18. **Informar número…** (requerimento/ficha) com número de **outro processo** → feedback vermelho (*não pertence a este processo*). Concessório anterior de outro processo → válido se o documento existir no SEI.
19. Lista vazia ou falha SEI → aviso no modal; **Informar número…** continua disponível.
20. Submit com número de documento inválido no SEI → alerta inline; banco inalterado.
21. Após gerar despacho, coluna Ação mostra **Assinar despacho** (despacho ainda não assinado no SEI).
22. Clicar **Assinar despacho** abre o documento no SEI em nova aba.
23. Assinar despacho no SEI e recarregar a lista → coluna Ação mostra **Encaminhar**.
24. Clicar **Encaminhar** → confirmar no modal **Alerta** → flash **success**; processo na **SGDP**; `ProcessoLP.status_id = 2`. **Cancelar** no modal não encaminha.
25. Após encaminhamento, coluna Ação mostra `—` (sem botão Encaminhar).
26. Alerta inline do modal da Análise aparece **acima** de meses/campos de documento.
27. Filtro **Análise SUPLIC** (`status_id = 1`) mostra só essas linhas.
28. Busca pelo número (ou trecho de dígitos) acha a linha.
29. Status **Todos** e campo de número vazio voltam à lista completa do analista.
30. Network: cada row da listagem traz `acoes` (`id` + `rotulo`); sem `if status_id === 1` no JS.
31. Perfil SUPLIC (2 ou 3) ou 11 vê o botão do status 1; POST de despacho com perfil sem permissão → 403 + flash.
31. Perfil SUPLIC (2 ou 3) ou 11 vê o botão do status 1; POST de despacho com perfil sem permissão → 403 + flash.
32. Status **Correção** (`status_id = 5`) → **Analisar**, o mesmo botão do status 1, com ou sem ficha no SEI e com ou sem vínculo.
33. Clicar **Analisar** (status 1) abre a página com `processo` e `cpf`; se a row tiver `vinculo_id`, também o envia. Sem vínculo, a busca aparece. Com vínculo, a página mostra os cards da ficha e **Emitir PDF**, sem botão **Enviar ao SEI** na página. **Voltar** retorna a esta listagem. Status 5 abre já com `vinculo_id` e `processo`.
34. **Emitir PDF** só abre o preview e não muda o status. **Baixar** grava o arquivo e permanece na ficha. No status 5, **Enviar ao SEI** do modal, aceito pelo SEI, inclui o PDF, recarrega a ficha com flash e o link, grava `evento_ficha_analise` e passa `status_id` de 5 para 6. A volta à listagem é pelo link **Voltar**. Recusa do SEI deixa a linha no 5 e a ficha aberta. No status 1 o envio aceito grava a ficha, mantém o status e recarrega a mesma página.
35. Após o envio aceito, a linha sai do status 5: em Processos Atribuídos a Mim a coluna Ação mostra `—` e a linha aparece na Análise Final.
36. Segundo **Enviar ao SEI** → alerta inline (HTTP 409); banco e SEI sem documento duplicado.

## Relacionado

- [Ações por status e perfil](acoes-por-status-e-perfil.md)
- [Atribuir Processo](atribuir-processo.md)
- [Preencher analista_id a partir do SEI](preencher-analista-processos-lp.md)
- [Consulta de Processo](consulta-processo.md)
- [Restrição de atribuição por perfil](atribuicao-por-perfil.md)
- [Sync processos SEI](../../../sgdp/docs/licenca-premio/sync-processos-sei.md) (apenas tela Atribuir Processo)
- [Vínculo do interessado](../../../sgdp/docs/licenca-premio/vinculo-interessado.md)
- [Despacho SUPLIC](despacho-suplic.md)
- [Encaminhar processo SUPLIC](encaminhar-processo-suplic.md)
- [Ficha de análise](ficha-de-analise.md)
- [Siglas e unidades SEI](../../../sgdp/docs/siglas-e-unidades-sei.md)
