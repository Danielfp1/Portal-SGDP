# Licença Prêmio — Despachos Concessórios

**Data:** 11/11/2026  
**Repositórios:** `Portal-SGDP`

## O que é

Fila para o analista final rever o despacho concessório. **OK** grava só o visto Certo (`despacho_conferido_em` e `despacho_conferido_por_id`). A tela mostra **Sim** ou **Não**. Quem marcou e quando não aparecem. A edição do preview não fica gravada. **Enviar ao SEI** manda o HTML que está na tela.

A ficha da SUPLIC continua gerando o despacho concessório e incluindo no SEI. Essa ficha não mostra o visto.

## Acesso

| Item | Valor |
|------|--------|
| Card | **Despachos Concessórios**, na home, ao lado de Análise Final |
| Quem vê o card | Analista Final (9) e Desenvolvedor (11) |
| Quem não vê | SGDP (10), SUPLIC (2) e os demais. O 10 na URL direta toma a negação |
| Helper | `acesso_despachos_concessorios_lp()` |
| Negação | `O usuário não possui permissão para os despachos concessórios.` Flash e volta para a home. No POST, JSON 403 sem reload |

O mapa dos cards está em [atribuicao-por-perfil.md](atribuicao-por-perfil.md).

## Lista

`GET /sistema_de_licenca_premio/despachos_concessorios`

**Atualizar do SEI**, abaixo do título, inclui processos abertos na SUPLIC que ainda não têm linha em `ProcessoLP` e cujo tipo ou assunto contém licença prêmio (com ou sem ç, acento e hífen). O overlay é o de Atribuir Processo: spinner, “N de M”, página coberta. Cada número é uma request. Quem passa no filtro de documentos GEMOS/CORSET entra com status 8; o restante de licença prêmio entra com status 1. A linha nova grava `data_inicial_gozo`: professor em 18/01/2027, os demais (e quem não tem vínculo) em 11/01/2027. Professor é o tipo do ranking mais recente do vínculo em `prof` ou `professor`, ou o nome do cargo contendo `professor`. `qtd_meses_concedido` vem do Access (`REQUISICOES`, início em 2027, `qtd_licencas × 3`, primeira linha se o número repetir). Arquivo fechado, processo ausente ou quantidade vazia: meses vazios, e a linha entra assim mesmo. A data de gozo não sai do Access. Linha que já existe não muda de data nem de meses. Ranking e status não mudam por causa do Access. No fim, flash com a contagem e a lista recarrega. Com o filtro em 8, o status 1 não aparece aqui. Fora de licença prêmio é pulado.

O formato é o da Consulta, sem Data Autuação, sem Data Envio e sem Observação: Processo, Status, Posição, Servidor, **Cargo**, CPF, **Vínculo**, Atribuição, **Certo** e a ação do despacho. Nome e cargo ficam à esquerda, em até duas linhas, com **ver mais**. Sem vínculo ou sem cargo, a célula de cargo mostra **—**. Datas, processo, CPF, vínculo e posição ficam centralizados. O restante da linha e do cabeçalho fica à esquerda. Consulta de Processo continua com Observação. Atribuição é o analista da linha. Ao lado do número, as mesmas duas marcas da Consulta (triângulo amarelo de mais de um vínculo; ícone de arquivos vermelho de outro processo válido não finalizado com este vínculo). Cada linha ativa entra, mesmo com número repetido. A ação vem em `acao_despacho`: sem bloco, **Despacho** abre o modal com o preview da linha clicada (`processo_lp_id`); `pendente`, **Incluir no bloco** abre o modal curto (só o select); id de bloco, texto **Aguardando assinatura**, sem botão. O número do concessório anterior, sozinho, continua como **Despacho**. O link do processo no SEI, o nome do servidor e o botão **Editar** ficam no modal do preview.

A ordem padrão é o nome do servidor, de A a Z, sem diferenciar acento nem maiúscula. Nome vazio fica no fim. Empate no nome ordena pelo número do processo; o mesmo número, `processo_lp_id` maior primeiro. O clique em Posição continua trocando só a ordem do ranking.

Filtros de atribuição, coordenação e unidade continuam. A caixa **Processo, nome ou CPF** manda `busca` na mesma base: com letra, trecho do nome no texto digitado; só com dígito, trecho do processo ou do CPF. O que não é letra nem dígito não conta na classificação. Cargo não entra. Vazio ou sem letra e sem dígito não filtra. O texto fica na URL (`busca`). Link antigo usa `busca`; sem isso, `servidor`; `processo` só quando `servidor` vem vazio. A busca seguinte deixa só `busca`. **Limpar** apaga a busca. Recarregar a página devolve o texto na caixa. O status abre em **Todos**. Sem `status` na query, a tela abre em Todos. Um status escolhido fica na URL (`status=8`, `validos_com_ficha` e os demais) e sobrevive ao recarregar, inclusive o do Atualizar do SEI. `status=todos` também abre em Todos. Limpar volta o status para Todos. `status=11`, `status=12` ou `status=13` também abre em Todos. A lista e o filtro também excluem Perda de objeto (13). **Válidos com ficha** (`validos_com_ficha`) substitui o status: vigente, fora de Não é LP, com `evento_ficha_analise` preenchido, e ainda sem Finalizado (11) nem Finalizado Indeferido (12). Todos, a busca e esse filtro não mostram essas linhas. O select de Status do filtro e o do Editar não oferecem esses nomes. Ao lado de Status, **Certo** restringe no navegador as linhas já carregadas: Todos (padrão), Sim e Não. O valor fica na URL (`certo=sim` ou `certo=nao`). Limpar filtros volta para Todos. Marcar OK no meio da fila não tira a linha na hora; o filtro vale de novo quando a lista recarrega.

A fila do modal é no cliente, nessa lista já filtrada e ordenada, a partir da linha clicada. A página seguinte é a próxima página dessa mesma lista. O número da página fica na URL (`pagina`). Atualizar e fechar o modal recarregam a lista e permanecem nessa página. Trocar filtro volta para a página 1. No último, o modal fecha e a lista recarrega. No cabeçalho, abaixo do título e junto do número do processo, aparece o nome da coluna Servidor. Sem nome, essa linha fica vazia.

## Editar

O botão **Editar**, no modal do despacho, abre o mesmo modal da Consulta (status, atribuição, meses, data de início do gozo, vínculo, eventos, Não é LP). No topo aparecem nome, CPF, cargo e função do vínculo. Sem vínculo, nome e CPF vêm da lista e cargo e função ficam vazios. Trocar o vínculo atualiza os quatro. O link do número, no mesmo modal, abre o processo no SEI. O gate é o desta página: 9 e 11. A Consulta de Processo não tem o botão Editar.

Confirmar zera as duas colunas do visto quando algo é gravado. **Não é LP** abre um Alerta por cima do Editar, no visual do flash (borda amarela). Cancelar, o X ou Fechar voltam ao formulário sem chamar a API. Confirmar fecha o Alerta, desabilita o botão e grava. O texto já digitado permanece. Falha sem campo para corrigir abre o Erro por cima do formulário; o botão habilita de novo. “Nenhuma alteração” continua na faixa de dentro do Editar. Não é LP tira o processo desta lista, como na Consulta.

Trocar a pessoa nesta tela chama o SEI antes de gravar. Se o SEI aceita, a pessoa nova vale em toda linha vigente daquele número que não seja Não é LP nem finalizada (11 ou 12). Meses, data, status, vínculo e eventos mudam só na linha aberta. Se o processo está fechado na SUPLIC, a pessoa não muda e o aviso diz que esse é o motivo. Se o SEI recusa, ou a pessoa não tem id no SEI, os outros campos gravam, a pessoa anterior permanece e a página recarrega com aviso. Se a pessoa era a única mudança, nada grava e o aviso aparece no reload.

**Sem atribuição** não tira a pessoa. Com outro campo, ele grava e o aviso é “A pessoa não sai por aqui. A retirada é no SEI.” Sozinha, o modal mostra a frase e a lista não recarrega.

Em uma linha Não é LP, trocar a pessoa não chama o SEI. Com outro campo, ele grava e o aviso é “Não é LP não recebe analista.” Sozinha, o aviso fica no modal.

A Consulta, ao gravar, não chama o SEI e altera só a linha aberta.

## Modal Despacho

| Estado | Quando | Botões |
|--------|--------|--------|
| Aviso | Sem data de início do gozo, sem meses concedidos ou sem vínculo | Fechar, Próximo |
| Passo 1 | Falta requerimento, ficha de análise ou, na prorrogação, o concessório anterior | Fechar, Visualizar, Próximo |
| Preview | Os dados acima estão preenchidos e há ranking | Fechar, Voltar, OK, Enviar ao SEI, Próximo. Texto editável |

Sem ranking, o preview não abre. A mensagem fica no modal.

**Visualizar** grava os números válidos do passo 1 (`evento_requerimento`, `evento_ficha_analise` e, na prorrogação, `evento_despacho_concessorio`). Com `bloco_despacho_concessorio` preenchido, o anterior não substitui essa chave. Número inválido não grava e o preview não abre. Se algum número mudou, o visto volta para Não. Fechar, Próximo e Voltar não gravam o que foi digitado.

**OK** grava quem e quando e abre a próxima linha. Se Certo já está Sim, OK só avança, sem trocar o registro. **Próximo** não grava. Número inválido no Visualizar fica na faixa de dentro. Falha de OK, de abrir ou de montar o preview abre o Erro, sem reload.

**Enviar ao SEI** aparece no preview. Acima do Endereçamento, o select de bloco do cargo do vínculo (o mesmo da ficha: professor 1 e 2, administrativo 3 e 4, nome completo, Aberto ou Retornado selecionáveis, Disponibilizado desabilitado com `(Disponibilizado)` na frente, o mais cheio já selecionado). Sem bloco disponível ou com a consulta falha, o botão fica desabilitado. O clique abre um Alerta por cima do preview: “Incluir este despacho no SEI? O documento entra no processo.” Confirmar fecha o Alerta e inclui o texto do preview no processo e no bloco escolhido. O texto continua no modal de baixo. A página recarrega com flash. Cancelar volta ao texto. “Escolha o bloco de assinatura” e bloco que deixou de receber ficam na faixa de dentro. Falha de incluir, de preview, de link ou de consulta de blocos abre o Erro, com a frase de hoje, e o botão habilita de novo. Se o documento já entrou no processo e o bloco recusou, a página recarrega, a mensagem traz o número e a ação vira **Incluir no bloco**. O processo precisa estar no status Despacho Concessório. Se o concessório desta etapa já foi incluído, o envio recusa.

O preview reutiliza a geração do despacho concessório. O analista edita o endereçamento e o corpo, cita documento (requerimento, ficha e, na prorrogação, o concessório anterior) e liga as cores da revisão. O azul marca o que o sistema preencheu e some no envio. OK só grava o visto. Enviar ao SEI manda o HTML editado, sem as classes de revisão, e o id do bloco. Próximo não grava a edição. O modal curto de **Incluir no bloco** não regera texto e não mostra Endereçamento.

## Fora desta tela

Não há botão de desmarcar. O visto só zera no Editar ou quando um número do passo 1 muda. Não há histórico das marcas apagadas.
