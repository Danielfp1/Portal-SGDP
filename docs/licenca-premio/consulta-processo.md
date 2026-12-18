# Licença Prêmio — Consulta de Processo

**Data:** 12/11/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Consulta de Processo** lista cada linha ativa de `SGDP_SISTEMA_LP_PROCESSOS` (`invalidado = false`), no mesmo visual de [Atribuir Processo](atribuir-processo.md). O mesmo número SEI pode aparecer mais de uma vez. Entram processos que já saíram da SUPLIC, desde que ainda tenham linha ativa. Não atribui analista e não sincroniza o SEI. Não substitui Atribuir Processo nem [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md).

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

Gate do Portal: piso `@acesso_requerido(..., "Usuário")` + `acesso_consulta_processo_lp()`. A listagem e o histórico na API usam o mesmo conjunto: 2, 3, 5, 6, 8, 9, 10 e Desenvolvedor (11). GEFOP (7) continua de fora.

## Fonte da listagem

A lista parte de cada `SGDP_SISTEMA_LP_PROCESSOS` ativo: `invalidado = false`, com ou sem `vinculo_id`. O mesmo número pode repetir. Não usa o snapshot da SUPLIC nem o assunto do SEI como filtro. Status 0 (Não é LP) fica de fora porque nasce `invalidado = true`. Linha invalidada do mesmo número fica de fora. Cada item traz `processo_lp_id`. O clique (Editar, Não é LP, histórico, associar) manda esse id. Sem id e com mais de uma linha ativa, a API responde 409 `Há mais de uma linha ativa para este processo. Escolha a linha na listagem.` A tela mostra esse texto em flash `warning` e não abre a ficha.

As colunas do SEI saem de uma segunda leitura: o maior `id` daquele número na unidade `SEDUC/SUPLIC-12479`, em qualquer data e com qualquer assunto, e depois a linha dessa chave. O mesmo snapshot se repete nas linhas ativas do mesmo número. Preenchem Data de autuação e Data de envio. A coluna **Observação** é a nota interna (`ProcessoLP.observacao`). O lápis amarelo, só o ícone, fica na coluna **Ações** de toda linha e abre um modal só com esse texto. Salvar chama `POST /consulta_processo/editar_observacao`. Sucesso usa `flash` e recarrega. Vazio grava nulo. O modal **Detalhes** mostra o mesmo texto, só leitura, e não mostra a Motivação. A coluna **Atribuição** mostra o analista gravado na linha (`analista_id`). Vazio conta como sem atribuição. Linhas do mesmo número com analistas diferentes mostram cada uma o seu. A coluna **Vínculo**, no lugar de Marcadores, mostra o número do `Vinculo` da linha (`vinculo_id`). Sem `vinculo_id`, a célula fica vazia. Não usa o vínculo do interessado.

Ao lado do número ficam até duas marcas, calculadas em todas as linhas ativas, fora do filtro da tela. O triângulo de aviso (`Este número de processo tem mais de um vínculo.`) aparece quando o número tem dois vínculos preenchidos e diferentes. O ícone de arquivos (`Há outro processo válido, ainda não finalizado, com este vínculo.`) aparece quando outro número ativo, com o mesmo vínculo, está fora dos status 0, 11, 12 e 13. Sem vínculo, essa segunda marca não aparece. As duas podem aparecer juntas. Atribuir Processo não tem essas marcas.

A leitura só consulta o banco e termina com `rollback`, para fechar a transação antes de devolver o JSON. Atribuir Processo continua no snapshot da SUPLIC com o filtro de assunto `Licença Premio`. O select de status da listagem não oferece o id 0; o id 12 (Finalizado Indeferido) aparece depois do seed. O id 13 (Perda de objeto) aparece no filtro depois de `app/scripts/licença_premio/seed_status_perda_de_objeto.sql`. O select do Editar não oferece o 13. Também não há a opção **Sem status LP**. O botão **Não é LP** fica no modal de edição.

## Filtros (servidor)

Os controles continuam os de Atribuir Processo, sem a opção Sem status LP:

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao`, ou `pessoa:<usuario_id>` (pessoa sem usuário: `pessoa:valor:<texto do analista da linha>`) |
| Status | `filtro_status` | `todos` (padrão) ou id de `ProcessoLpStatus`. `sem_status` cai em `todos` |
| Coordenação | `filtro_cre` | `todos` (padrão) ou id de `SGDP_COORDENACOES_REGIONAIS` |
| Unidade | `filtro_unidade` | `todos` (padrão) ou id de `SGDP_UNIDADES` |
| Processo, nome ou CPF | `busca` | Com letra, trecho do nome no texto digitado (sem acento, sem diferença de maiúsculas). Só com dígito, trecho do processo ou do CPF. O que não é letra nem dígito não conta na classificação. Cargo não entra. Vazio ou sem letra e sem dígito não filtra. Uma lupa, 400 ms, Enter na hora. Sem teto de 15 caracteres |

O select de atribuição, depois de Todos, Atribuídos e Sem atribuição, lista cada pessoa que aparece na base, em ordem de nome, no formato `Nome (N)`. O `N` ignora a pessoa escolhida e respeita a busca, status, coordenação e unidade. A pessoa é o analista da linha (`analista_id`). Valor desconhecido cai em Todos. Coordenação, Unidade, cascata, preservação da escolha e contadores `Nome (N)` / `Todos (N)` (atribuição, coordenação e unidade) são os de [Atribuir Processo](atribuir-processo.md), agora em cima da tabela de licença-prêmio. Status e a busca continuam sem contador. Sem vínculo, coordenação ou unidade diferente de Todos esconde a linha. A ordem da API é o nome do servidor, de A a Z, sem diferença de maiúsculas nem de acento. Nome vazio no fim. Empate pelo número do processo; o mesmo número, a linha de `processo_lp_id` maior primeiro. O total da grade conta linhas. A tabela não ganha coluna de id interno.

A escolha fica na URL (`atribuicao`, `status`, `cre`, `unidade`, `busca`). Recarregar a página, inclusive depois de gravar no modal, devolve o texto na caixa. Link antigo usa `busca`. Sem `busca`, `servidor` preenche a caixa. `processo` preenche só quando `servidor` vem vazio. A busca seguinte deixa só `busca`. **Limpar** volta os quatro selects para Todos e apaga a busca. **Atualizar** recarrega a página e conserva a URL.

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Processo, Status, **Servidor**, **Cargo**, CPF, **Vínculo**, Atribuição. Esta tela não mostra Posição. CPF fica em 11rem e Vínculo em 8rem, para os números não ficarem colados. O relógio do histórico fica na célula do processo, depois do número. Datas, processo, CPF e vínculo ficam centralizados. O restante da linha e do cabeçalho fica à esquerda. Atribuir Processo também fica sem a coluna Assunto, com uma linha por número. Com o menu lateral fixo, a listagem ocupa a área ao lado da barra, como em Atribuir Processo. O botão **Editar** fica só em Despachos Concessórios.


**Servidor** e **CPF** são o vínculo do cálculo: `ProcessoLP.vinculo_id` vigente; se for nulo, o de `RegistroInteressados`. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio. **Cargo** é `Cargo.descricao` desse mesmo vínculo. Sem vínculo ou sem cargo, a célula mostra **—**. Nome e cargo longos ficam em duas linhas, com **ver mais** e **ver menos**. A linha não cresce até abrir.

A coluna Atribuição mostra o nome do analista da linha (`atribuicao_nome`); sem select, sem OK e sem botão **Não é LP**. Clique no número do processo abre o SEI (`get_link_processo` + `window.open`). Sem botão Atualizar do SEI. As marcas ficam na mesma célula, depois do número. O ícone de arquivos é vermelho. O triângulo de mais de um vínculo continua amarelo. Os dois podem aparecer juntos.

## Editar

Esta tela não tem o botão. O modal abaixo é o que Despachos Concessórios abre, com os mesmos campos e as mesmas rotas.

O modal abre com o que a linha já tem e deixa trocar, mesmo preenchido:

| Campo | Controle |
|-------|----------|
| Status | Select de `ProcessoLpStatus`, exceto o id 0 |
| Atribuição | Select das pessoas elegíveis. Grava o `analista_id` em todas as linhas ativas daquele número e o espelho em `ProcessosSEI.atribuicao` da última linha da SUPLIC. Com uma linha só, os dois continuam. Não chama o SEI |
| Meses concedidos | Inteiro maior que zero. Campo vazio limpa. Zero não grava |
| Data de início do gozo | Data. Campo vazio limpa. Data inválida não grava |
| Vínculo | **Buscar servidor**. **Usar este vínculo** só escolhe; **Confirmar** grava, também por cima de um vínculo já preenchido. Cargo com `cargo_faz_parte_da_licenca` falso fica em vermelho, com `(Cargo não faz parte da licença)`, e não é gravado. A lista é a da [busca de servidor](../../../sgdp/docs/licenca-premio/buscar-servidor-por-termo.md) |
| Eventos | Um campo por chave conhecida (`evento_requerimento`, despachos, ficha, certidão, relatório). Vazio limpa a chave |

**Confirmar** manda só o que mudou para `POST /sistema_de_licenca_premio/consulta_processo/preencher_vazios`. Sucesso e erro usam `flash` (`success` ou `error`) e recarregam a página. Sem mudança, o aviso fica no modal.

O número do processo, no topo do modal, abre o SEI (`get_link_processo` + `window.open`), o mesmo clique da coluna Processo.

**Não é LP**, no rodapé, abre um Alerta por cima do Editar, no visual do flash. A frase é a mesma: o processo sai da Consulta e de Atribuir Processo, e o Atualizar do SEI deixa de consultar o número. Cancelar, o X ou Fechar voltam ao formulário sem chamar a API. Confirmar fecha o Alerta e chama `POST /sistema_de_licenca_premio/consulta_processo/marcar_nao_lp` com `{ "processo": "<número>", "processo_lp_id": <id> }`. Só essa linha passa a `status_id = 0`, `invalidado = true` e `motivo_invalidacao = Não é LP`. O histórico usa `acao = marcar_nao_lp`. Sucesso usa `flash` e recarrega a página. Falha sem campo para corrigir abre o Erro por cima do formulário. O select de status do modal continua sem o id 0 e sem o 13, e continua oferecendo 11 e 12. Linha já em 13 não se altera por aqui, e **Não é LP** não a invalida.

## Reabertura, correção e reabrir

A listagem não mostra a coluna de reabertura. **Início do gozo** mostra `data_inicial_gozo` daquela linha. As duas linhas ativas continuam na lista. `motivo_ajuste` não aparece nesta tela.

**Detalhes** só é renderizado para o Atribuidor (3) e o Desenvolvedor (11), inclusive no status 11. A rota `editar_detalhes_consulta` recusa os outros antes dos updates. A Consulta manda o `processo_lp_id` da linha. O número do processo, no topo do modal, abre o SEI (`get_link_processo` + `window.open`), o mesmo clique da coluna Processo. O select **Analista atribuído** lista analista SUPLIC, atribuidor e desenvolvedor, e também quem já está em `analista_id` de uma linha ativa. A opção da linha abre selecionada. A lista é lida na abertura da página, já com o usuário logado. Sem `vinculo_id`, o modal abre do mesmo jeito: nome, CPF, cargo e função vêm do vínculo do interessado, e esse número não é gravado na linha. A coluna **Vínculo** continua vazia. Com `vinculo_id`, a busca segue a da Análise SGDP quando o id da linha não vai no pedido. Fora de produção (`AMBIENTE` diferente de `PROD`), a falha da consulta ao SEI não impede o modal. Em produção, essa falha continua no erro 03.

No modal, Atribuidor (3) e Desenvolvedor (11) veem **Voltar para correção**, em amarelo, quando a linha não está nos status 5, 11, 12 e 13. Nos status 11 e 12 fica só **Reabrir**. O diálogo pergunta se a inconsistência é o despacho ou a ficha de análise, pede o motivo e grava o status 5 (Correção) com `motivo_ajuste`. O POST é `/sistema_de_licenca_premio/voltar_para_correcao`. Sucesso usa `flash` e recarrega a página. Se a escolha for o despacho e a linha tiver despacho concessório em um bloco de assinatura, o documento sai do bloco no SEI antes da gravação. Documento já fora do bloco, não encontrado ou já cancelado segue e as chaves saem. Ainda no bloco, ou sem resposta do SEI, a linha não muda. O número do evento e o bloco saem do `eventos_json` quando a gravação segue. Sem bloco no catálogo, o SEI não é chamado e as chaves saem do mesmo jeito. A ficha de análise não mexe no JSON. O envio da ficha, na Correção, devolve a linha ao status desse clique.

**Reabrir** fica nesse modal, na linha de status 11 ou 12, com vínculo, quando aquele par não tem ciclo fora de 11, 12 e 13. Status 13 não tem botão. Uma linha 11 do mesmo vínculo ainda pode reabrir. Sem `vinculo_id`, não há botão. Os outros papéis da Consulta veem as linhas e o lápis da observação, sem **Detalhes** e sem esses dois botões. O diálogo pede o motivo e o analista; o analista da linha já vem selecionado quando é elegível. O POST é o mesmo `aplicar_reconciliacao` com `acao = reabrir`. Outro perfil responde sem permissão. A linha nova fica no status 5 e aparece na fila do analista; a finalizada (11 ou 12) continua fora dessa fila.

## Histórico

Modal Bootstrap só nesta tela. O ícone na célula do processo chama `POST /sistema_de_licenca_premio/historico_processo_lp` com `{ "processo": "<número SEI>" }`. O BFF encaminha para `POST /api/sistema_de_licenca_premio/historico_processo_lp`.

Sem `ProcessoLP` vigente (`entrou_no_fluxo: false`): *Ainda não entrou no fluxo de licença prêmio.* Com processo e `historico` vazio: *Nenhum registro.* Falha de carga fica no corpo do modal. A listagem não recarrega.

Cada linha do modal, do mais novo para o mais antigo: quando, quem, ação (`acao_label`), status anterior e status novo. `acao` desconhecida aparece como o snake_case.

## Relacionado

- [Atribuir Processo](atribuir-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Histórico do processo (API)](../../../sgdp/docs/licenca-premio/historico-processo.md)
