# Licença Prêmio — Consulta de Processo

**Data:** 08/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Consulta de Processo** lista o snapshot SEI da unidade SUPLIC no mesmo visual de [Atribuir Processo](atribuir-processo.md), **incluindo** processos com `situacao = concluido` e status LP Finalizado. Não atribui analista e não sincroniza o SEI. Não substitui Atribuir Processo nem [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md).

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Consulta de Processo** — todos os papéis LP exceto GEFOP (7); Desenvolvedor (11) sempre |
| Rota GET | `/sistema_de_licenca_premio/consulta_processo` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/consulta_processo/listar` |
| Rota POST (histórico) | `/sistema_de_licenca_premio/historico_processo_lp` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` |
| API SGDP | `POST /api/sistema_de_licenca_premio/consulta_processo` |
| Template | `app/templates/sistema_de_licenca_premio/home/consulta_processo.html` |
| Nível-alvo | 2, 3, 5, 6, 8, 9, 10 + 11 (`LP_LIBERADO_PARA_UNIDADES = True`) |
| Quem acessa hoje | Todos menos GEFOP (7) |

Gate do Portal: piso `@acesso_requerido(..., "Usuário")` + `acesso_consulta_processo_lp()`.

## Fonte da listagem

Mesma query de Atribuir Processo (`ProcessosSEI` da SUPLIC, data mais recente, uma linha por processo, outerjoin `ProcessoLP` vigente), **sem** o filtro que omite `situacao = concluido`. Herda o filtro de assunto `Licença Premio` (`ProcessosSEI.tipo`, grafia do SEI, match normalizado); tipo nulo ou vazio não aparece. Também herda a exclusão de número com linha status 0 (Não é LP), mesmo invalidada. O select de status não oferece o id 0; o id 12 (Finalizado Indeferido) aparece depois do seed. Esta tela **não** tem o botão **Não é LP**.

## Filtros (servidor)

Iguais aos de Atribuir Processo:

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao` |
| Status | `filtro_status` | `todos` (padrão), id de `ProcessoLpStatus`, `sem_status` |
| Coordenação | `filtro_cre` | `todos` (padrão) ou id de `SGDP_COORDENACOES_REGIONAIS` |
| Unidade | `filtro_unidade` | `todos` (padrão) ou id de `SGDP_UNIDADES` |
| Número do processo | `numero_processo` | igualdade exata (só dígitos) |

Coordenação, Unidade, cascata, preservação da escolha e contadores `Nome (N)` / `Todos (N)` (atribuição, coordenação e unidade) são os de [Atribuir Processo](atribuir-processo.md). Status e número continuam sem contador. Processo concluído entra na lista e nas opções de coordenação e unidade. Atribuir Processo continua omitindo `situacao = concluido`. A tabela não ganha coluna.

**Atualizar**, na barra de filtros, recarrega a página.

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Assunto, Processo, Status, **Posição**, **Servidor**, CPF, Marcadores, Observação, Atribuição.

**Posição** é o `posicao_rank`: a ordem de pontos do ranking do painel (sem filtro de cargo, CRE, sexo ou ano), numerada de novo só entre os vínculos que têm processo no snapshot atual da unidade, incluindo concluídos (`1`, `2`, `3`). O vínculo da linha é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. O mesmo vínculo em mais de um processo mostra o mesmo número, o mesmo de Atribuir Processo. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status, atribuição, número, coordenação ou unidade não altera o número de quem permanece na tabela. O ícone de relógio na mesma célula abre o histórico da linha e fica fora do balão. O clique no cabeçalho alterna a ordem da lista inteira: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

**Servidor** e **CPF** são o vínculo do cálculo: `ProcessoLP.vinculo_id` vigente; se for nulo, o de `RegistroInteressados`. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio.

A coluna Atribuição mostra o nome (`atribuicao_nome`); sem select, sem OK e sem botão **Não é LP**. Clique no número do processo abre o SEI (`get_link_processo` + `window.open`). Sem botão Atualizar do SEI.

## Histórico

Modal Bootstrap só nesta tela. O ícone na coluna Posição chama `POST /sistema_de_licenca_premio/historico_processo_lp` com `{ "processo": "<número SEI>" }`. O BFF encaminha para `POST /api/sistema_de_licenca_premio/historico_processo_lp`.

Sem `ProcessoLP` vigente (`entrou_no_fluxo: false`): *Ainda não entrou no fluxo de licença prêmio.* Com processo e `historico` vazio: *Nenhum registro.* Falha de carga fica no corpo do modal. A listagem não recarrega.

Cada linha do modal, do mais novo para o mais antigo: quando, quem, ação (`acao_label`), status anterior e status novo. `acao` desconhecida aparece como o snake_case.

## Relacionado

- [Atribuir Processo](atribuir-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Histórico do processo (API)](../../../sgdp/docs/licenca-premio/historico-processo.md)
