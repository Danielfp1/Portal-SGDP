# Refatoração do Sistema de Férias (Portal + API)

Você está aberto na pasta do Portal, com a API adicionada (`../API`). Antes de qualquer coisa, leia `./CLAUDE.md` e `../API/CLAUDE.md` — o segundo não é carregado sozinho.

## Objetivo

Reescrever o Sistema de Férias para ficar simples de ler e de manter, no estilo dos sistemas de Férias Coletivas e de Gratificação de Formação Avançada. As regras gerais de estilo estão nos dois CLAUDE.md; aqui estão as decisões desta refatoração.

O sistema continua fazendo o mesmo trabalho: buscar processos e vínculos, cadastrar, listar, editar e excluir férias, e rodar a esteira de automações.

Arquivos do Sistema de Férias:

- API: `app/services/api/sistema_de_ferias/sistema_de_ferias.py` e `app/routes/api/sistema_de_ferias/sistema_de_ferias.py`
- Portal: `app/services/sistema_de_ferias/` (inclui `automacoes.py`), `app/routes/sistema_de_ferias/` e `app/templates/sistema_de_ferias/*/_scripts.html`

## Passo 0 — antes de editar qualquer arquivo

1. Ache os arquivos de Férias Coletivas e de Gratificação de Formação Avançada no Portal e na API e leia-os. Repare no tamanho das funções, em como tratam erro, em como montam consultas e paginação e em como o Portal chama a API.
2. Preencha os caminhos desses dois sistemas na seção "Referência" dos dois CLAUDE.md.
3. Me mostre um plano curto com: o que vai sair; tudo o que muda para quem usa a tela (o que deixa de aparecer, de avisar ou de ser bloqueado); e a ordem dos passos.
4. Espere minha aprovação antes de editar.

## Constantes

Saem todas as de topo. No service da API: `CAMPOS_DO_PERIODO`, `CAMPOS_DA_PARCELA`, `ORIGEM_*`, `STATUS_*`, `ETAPA_*`, `TETO_*`, `CACHE_DE_ANOS_TTL`, `_ANOS_CACHE` e `_ANOS_CACHE_LOCK`. No Portal, as equivalentes (ex.: `ROTAS`, `ACOES_CONFIRMACAO`, `ETAPAS`, `STATUS_INICIAL`).

Os valores vão escritos onde são usados e precisam ser idênticos nos dois projetos:

- status: `"Pendente"`, `"Em andamento"`, `"Concluído"`, `"Excluído"`
- etapas da esteira: `"aguardando_concessao"` (inicial) e `"concluido"` (final)

## Tratamento de erro: só na API, e só o mínimo

O JavaScript e o back do Portal não validam nada: enviam o pedido e, se a resposta vier com `"status": "error"`, mostram o `message`. Sai também a conferência do documento SEI enquanto o usuário digita (`validar_documento_sei_service`, a rota dele e a chamada no JS).

Na API ficam só estas três regras, porque protegem dados que já foram para o RHNet ou para o SEI:

1. Parcela `"Concluído"` ou `"Em andamento"` não pode ser editada nem excluída.
2. Uma parcela não pode se sobrepor a outras férias do mesmo vínculo.
3. Na esteira, `salvar_automacao_service` só grava se a etapa atual for a `status_esperado`, mantendo a trava `WITH (UPDLOCK, ROWLOCK)` que já existe. É o que impede a automação de processar a mesma parcela duas vezes.

Sai todo o resto: campo vazio, data inválida, CPF ou vínculo não encontrado, documento SEI só com números, conferência do documento no SEI ao salvar, período aquisitivo repetido, um processo por vínculo, parcela enviada para edição e remoção ao mesmo tempo, listas de ids inválidas. Saem também a classe `ErroFerias`, a função `erro()` e os `try/except` de cada service; no lugar deles fica o handler único descrito no CLAUDE.md da API.

## Consultas

- O cache de anos sai: o filtro de ano vem de uma consulta `distinct` simples.
- Saem `vinculos_da_busca`, `condicao_da_busca`, `condicoes_do_status`, `chaves_do_sistema`, `chaves_do_rhnet` e `gozo_lancado_visivel`. A busca vira um `filter` com `ilike` no nome, CPF, vínculo e processo, e o status vira um `filter` direto.
- Na edição, busque as parcelas filtrando pelo período da parcela de referência (processo, vínculo e período aquisitivo). Assim um id de outro período simplesmente não é encontrado, sem precisar de validação.

- Continuar juntando as duas tabelas num item por período. Mantém o comportamento de hoje, mas a listagem continua sendo a parte mais complexa do sistema; simplifique o que der sem perder isso.

## Ordem de execução

Um passo por vez. No fim de cada passo, pare e me diga quantas linhas os arquivos tinham e quantas têm agora, e o que eu devo testar no navegador. Só siga para o próximo depois do meu ok.

1. Processos SEI e vínculos (buscar processos, verificar vínculos por CPF, vincular processo)
2. Cadastro (inclui buscar os dados do processo e as parcelas já lançadas no RHNet)
3. Listagem
4. Edição
5. Exclusão
6. Esteira de automações (API e `automacoes.py` do Portal)

Em cada passo, siga esta ordem: service e rota da API → service e rota do Portal → `_scripts.html`. Ao terminar os seis, remova da API e do Portal o que ficou sem uso (imports, funções, rotas e constantes que sobrarem).
