# Licença Prêmio — Consulta de Processo

**Data:** 12/11/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Consulta de Processo** lista a linha vigente de `SGDP_SISTEMA_LP_PROCESSOS` (`invalidado = false`, maior `id` por número), no mesmo visual de [Atribuir Processo](atribuir-processo.md). Entram processos que já saíram da SUPLIC, desde que ainda tenham linha vigente. Não atribui analista e não sincroniza o SEI. Não substitui Atribuir Processo nem [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md).

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Consulta de Processo** — todos os papéis LP exceto GEFOP (7); Desenvolvedor (11) sempre |
| Card na home | **Consulta de Processo** — todos os papéis LP exceto GEFOP (7); Desenvolvedor (11) sempre |
| Rota GET | `/sistema_de_licenca_premio/consulta_processo` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/consulta_processo/listar` |
| Rota POST (histórico) | `/sistema_de_licenca_premio/historico_processo_lp` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` |
| Rota POST (editar) | `/sistema_de_licenca_premio/consulta_processo/preencher_vazios` |
| Rota POST (não é LP) | `/sistema_de_licenca_premio/consulta_processo/marcar_nao_lp` |
| API SGDP | `POST /api/sistema_de_licenca_premio/consulta_processo` |
| Template | `app/templates/sistema_de_licenca_premio/home/consulta_processo.html` |
| Nível-alvo | 2, 3, 5, 6, 8, 9, 10 + 11 (`LP_LIBERADO_PARA_UNIDADES = True`) |
| Quem acessa hoje | Todos menos GEFOP (7) |
| Nível-alvo | 2, 3, 5, 6, 8, 9, 10 + 11 (`LP_LIBERADO_PARA_UNIDADES = True`) |
| Quem acessa hoje | Todos menos GEFOP (7) |

Gate do Portal: piso `@acesso_requerido(..., "Usuário")` + `acesso_consulta_processo_lp()`. A listagem e o histórico na API aceitam Desenvolvedor (11) sempre e, com a flag, Atribuidor (3) e Analista Final (9).

## Fonte da listagem

A lista parte de `SGDP_SISTEMA_LP_PROCESSOS` vigente: `invalidado = false` e maior `id` por número, com ou sem `vinculo_id`. Não usa o snapshot da SUPLIC nem o assunto do SEI como filtro. Status 0 (Não é LP) fica de fora porque nasce `invalidado = true`. Linha antiga do mesmo número também fica de fora.

As colunas do SEI saem de uma segunda leitura: o maior `id` daquele número na unidade `SEDUC/SUPLIC-12479`, em qualquer data e com qualquer assunto, e depois a linha dessa chave. Preenchem Data de autuação, Data de envio, Marcadores, Observação e Atribuição. Sem linha no SEI, essas células ficam vazias. Atribuição vazia conta como sem atribuição.

A leitura só consulta o banco e termina com `rollback`, para fechar a transação antes de devolver o JSON. Atribuir Processo continua no snapshot da SUPLIC com o filtro de assunto `Licença Premio`. O select de status da listagem não oferece o id 0; o id 12 (Finalizado Indeferido) aparece depois do seed. Também não há a opção **Sem status LP**. O botão **Não é LP** fica no modal de edição.

## Filtros (servidor)

Os controles continuam os de Atribuir Processo, sem a opção Sem status LP:

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao`, ou `pessoa:<usuario_id>` (pessoa sem usuário: `pessoa:valor:<texto do SEI>`) |
| Status | `filtro_status` | `todos` (padrão) ou id de `ProcessoLpStatus`. `sem_status` cai em `todos` |
| Coordenação | `filtro_cre` | `todos` (padrão) ou id de `SGDP_COORDENACOES_REGIONAIS` |
| Unidade | `filtro_unidade` | `todos` (padrão) ou id de `SGDP_UNIDADES` |
| Número do processo | `numero_processo` | trecho dos dígitos; não exige o número inteiro |

O select de atribuição, depois de Todos, Atribuídos e Sem atribuição, lista cada pessoa que aparece na base, em ordem de nome, no formato `Nome (N)`. O `N` ignora a pessoa escolhida e respeita número, status, coordenação e unidade. A pessoa é o mesmo casamento da coluna Atribuição (id SEI, sigla ou nome). Valor desconhecido cai em Todos. Coordenação, Unidade, cascata, preservação da escolha e contadores `Nome (N)` / `Todos (N)` (atribuição, coordenação e unidade) são os de [Atribuir Processo](atribuir-processo.md), agora em cima da tabela de licença-prêmio. Status e número continuam sem contador. Sem vínculo, coordenação ou unidade diferente de Todos esconde a linha. A ordem da API é a data de autuação, da mais antiga para a mais nova; sem essa data, a linha vai para o fim; empate ordena pelo número do processo. A tabela não ganha coluna.

A escolha fica na URL (`atribuicao`, `status`, `cre`, `unidade`, `processo`). Recarregar a página, inclusive depois de gravar no modal, mantém esses filtros. **Limpar** volta os quatro selects para Todos e apaga o número. **Atualizar** recarrega a página e conserva a URL.

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Processo, Status, **Posição**, **Servidor**, CPF, Marcadores, Observação, Atribuição. Atribuir Processo mantém a coluna Assunto. O botão **Editar** fica só em Despachos Concessórios.

**Posição** é o `posicao_rank`: a ordem de pontos do ranking do painel (sem filtro de cargo, CRE, sexo ou ano), numerada de novo só entre os vínculos que têm processo no snapshot atual da unidade, incluindo concluídos (`1`, `2`, `3`). O vínculo da linha é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. O mesmo vínculo em mais de um processo mostra o mesmo número, o mesmo de Atribuir Processo. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status, atribuição, número, coordenação ou unidade não altera o número de quem permanece na tabela. O ícone de relógio na mesma célula abre o histórico da linha e fica fora do balão. O clique no cabeçalho alterna a ordem da lista inteira: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).
**Posição** é o `posicao_rank`: a ordem de pontos do ranking do painel (sem filtro de cargo, CRE, sexo ou ano), numerada de novo só entre os vínculos que têm processo no snapshot atual da unidade, incluindo concluídos (`1`, `2`, `3`). O vínculo da linha é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. O mesmo vínculo em mais de um processo mostra o mesmo número, o mesmo de Atribuir Processo. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status, atribuição, número, coordenação ou unidade não altera o número de quem permanece na tabela. O ícone de relógio na mesma célula abre o histórico da linha e fica fora do balão. O clique no cabeçalho alterna a ordem da lista inteira: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

**Servidor** e **CPF** são o vínculo do cálculo: `ProcessoLP.vinculo_id` vigente; se for nulo, o de `RegistroInteressados`. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio.

A coluna Atribuição mostra o nome (`atribuicao_nome`); sem select, sem OK e sem botão **Não é LP**. Clique no número do processo abre o SEI (`get_link_processo` + `window.open`). Sem botão Atualizar do SEI.

## Editar

Esta tela não tem o botão. O modal abaixo é o que Despachos Concessórios abre, com os mesmos campos e as mesmas rotas.

O modal abre com o que a linha já tem e deixa trocar, mesmo preenchido:

| Campo | Controle |
|-------|----------|
| Status | Select de `ProcessoLpStatus`, exceto o id 0 |
| Atribuição | Select das pessoas elegíveis. Grava `analista_id` e o espelho em `ProcessosSEI.atribuicao` da última linha da SUPLIC. Não chama o SEI |
| Meses concedidos | Inteiro maior que zero. Campo vazio limpa. Zero não grava |
| Data de início do gozo | Data. Campo vazio limpa. Data inválida não grava |
| Vínculo | **Buscar servidor**. **Usar este vínculo** só escolhe; **Confirmar** grava, também por cima de um vínculo já preenchido |
| Eventos | Um campo por chave conhecida (`evento_requerimento`, despachos, ficha, certidão, relatório). Vazio limpa a chave |

**Confirmar** manda só o que mudou para `POST /sistema_de_licenca_premio/consulta_processo/preencher_vazios`. Sucesso e erro usam `flash` (`success` ou `error`) e recarregam a página. Sem mudança, o aviso fica no modal.

O número do processo, no topo do modal, abre o SEI (`get_link_processo` + `window.open`), o mesmo clique da coluna Processo.

**Não é LP**, no rodapé, abre a confirmação no próprio modal. Confirmar chama `POST /sistema_de_licenca_premio/consulta_processo/marcar_nao_lp` com `{ "processo": "<número>" }`. A linha vigente passa a `status_id = 0`, `invalidado = true` e `motivo_invalidacao = Não é LP`. O histórico usa `acao = marcar_nao_lp`. O processo sai da Consulta e de Atribuir Processo, e o Atualizar do SEI deixa de consultar o número. Sucesso e erro usam `flash` e recarregam a página. O select de status do modal continua sem o id 0.

## Histórico

Modal Bootstrap só nesta tela. O ícone na coluna Posição chama `POST /sistema_de_licenca_premio/historico_processo_lp` com `{ "processo": "<número SEI>" }`. O BFF encaminha para `POST /api/sistema_de_licenca_premio/historico_processo_lp`.

Sem `ProcessoLP` vigente (`entrou_no_fluxo: false`): *Ainda não entrou no fluxo de licença prêmio.* Com processo e `historico` vazio: *Nenhum registro.* Falha de carga fica no corpo do modal. A listagem não recarrega.

Cada linha do modal, do mais novo para o mais antigo: quando, quem, ação (`acao_label`), status anterior e status novo. `acao` desconhecida aparece como o snake_case.

## Relacionado

- [Atribuir Processo](atribuir-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Histórico do processo (API)](../../../sgdp/docs/licenca-premio/historico-processo.md)
