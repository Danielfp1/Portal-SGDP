# Licença Prêmio — Análise Final

**Data:** 15/10/2026
**Repositórios:** `sgdp`, `Portal-SGDP`

Tela do status 6 (nome gravado: **Análise Final**). O título da tela é **Análise Final**. A listagem segue o visual de Processos Atribuídos a Mim. **Analisar** abre o PDF da ficha já gravada. **Favorável** e **Desfavorável** só mudam `status_id` no banco. Nada entra no SEI.

Deferir e indeferir continuam com a SUPLIC, nos despachos dos status 8 e 7.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Análise Final** (`pode_analise_final` / `acesso_analise_final_lp`) |
| Quem vê o card ativo | Analista Final (9), SGDP (10) e Desenvolvedor (11) |
| Sem permissão | O card **não aparece** (demais perfis) |
| Visualizar | `acesso_analise_final_lp` / `_negar_visualizar_analise_final_lp` |
| Registrar parecer | `pode_registrar_parecer_analise_final_lp` / `_negar_registrar_parecer_analise_final_lp` — papel atual 9 ou 11 |
| Clique | API revalida em cada rota. Quem não é 9 nem 11 recebe `O parecer é registrado pelo analista final e pelo desenvolvedor.` |

A fila abre para 9, 10 e 11. A página do processo não mostra aviso de somente visualização. Favorável e Desfavorável ligam só com o papel atual 9 ou 11, com vínculo e sem erro na ficha. O 10 fica com os botões desabilitados. No sandbox, vale o papel da sessão: a allowlist de debug não libera o parecer.

## Rotas

| Camada | Método | Caminho |
|--------|--------|---------|
| Portal | GET | `/sistema_de_licenca_premio/analise_final` |
| Portal | POST | `/sistema_de_licenca_premio/analise_final/listar` |
| Portal | GET | `/sistema_de_licenca_premio/analise_final/processo?processo=` |
| Portal | GET | `/sistema_de_licenca_premio/analise_final/pdf?processo=` |
| Portal | POST | `/sistema_de_licenca_premio/analise_final/decidir` |
| API | POST | `/api/sistema_de_licenca_premio/analise_final/listar` |
| API | POST | `/api/sistema_de_licenca_premio/analise_final/decidir` |

O número do processo abre o SEI pelo BFF `POST /sistema_de_licenca_premio/get_link_processo`.

## Fila

`status_id = 6` e `invalidado = false`. Não filtra `analista_id`: o processo aparece mesmo se o analista for outra pessoa.

Colunas: Processo, Status, **Posição**, Data início, Interessados, **Cargo**, CPF, **Vínculo**, Assunto, Observação, Ação. Com o menu lateral fixo, a listagem ocupa a área ao lado da barra, como em Atribuir Processo. Datas, processo, CPF, vínculo e posição ficam centralizados. O restante da linha e do cabeçalho fica à esquerda. Cada linha ativa no status 6 entra, mesmo com número repetido. Ao lado do número, as mesmas duas marcas de Consulta de Processo (mais de um vínculo no número; outro processo válido não finalizado com este vínculo; o ícone de arquivos é vermelho e o triângulo continua amarelo), mesmo que o filtro desta tela esconda o outro processo. Linha sem vínculo não mostra a segunda marca. **Vínculo** é o número do `Vinculo` do `vinculo_id` da linha; vazio sem esse id. A ordem padrão é o nome do servidor (A–Z, sem diferença de maiúsculas nem de acento); nome vazio no fim; empate pelo número; o mesmo número, `processo_lp_id` maior primeiro. A coluna Ação é o botão **Analisar**, com `processo` e `processo_lp_id` na URL. Sem id e com mais de uma linha ativa, a página não abre e o flash `warning` mostra `Há mais de uma linha ativa para este processo. Escolha a linha na listagem.` Sem `acoes[]` e sem modais de despacho, assinar ou encaminhar.

### Filtros (combinam entre si)

Os selects são os de [Atribuir Processo](atribuir-processo.md), sem o filtro de status LP na API (a fila já é o status 6):

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao` — coluna `ProcessosSEI.atribuicao` |
| Status | (só no browser) | `todos` (padrão) ou `status_id` das linhas retornadas |
| Coordenação | `filtro_cre` | `todos` (padrão) ou id de `SGDP_COORDENACOES_REGIONAIS` |
| Unidade | `filtro_unidade` | `todos` (padrão) ou id de `SGDP_UNIDADES` |
| Processo, nome ou CPF | `busca` | Com letra, trecho do nome no texto digitado. Só com dígito, trecho do processo ou do CPF. O que não é letra nem dígito não conta na classificação. Cargo não entra. Vazio ou sem letra e sem dígito não filtra. Uma lupa, 400 ms, Enter na hora. Não grava na URL |

Coordenação, Unidade, atribuição e a busca disparam a listagem no servidor. O select de Status continua no browser, sem contador, sobre as linhas já filtradas. A busca também não mostra contador.

Atribuição, Coordenação e Unidade mostram `Nome (N)` e `Todos (N)`. O `N` é o `total` da opção; no Todos de coordenação e de unidade, vêm `total_cre` e `total_unidade`. Sem `total`, o rótulo usa `0`. Opção com zero continua selecionável. A cascata Coordenação → Unidade permanece: o select de unidade lista só as da coordenação escolhida, e o `total` de cada unidade já veio na resposta. **Atualizar**, na barra de filtros, recarrega a página. Paginação.

O `N` é facetado: quantas linhas a tabela teria se aquela opção fosse escolhida, mantendo os outros filtros e soltando só a dimensão daquele select. Atribuição usa a busca + coordenação + unidade. Coordenação usa a busca + atribuição (solta coordenação e unidade). Unidade usa a busca + atribuição + coordenação. Uma coordenação pode aparecer com `(0)` quando a atribuição atual não deixa linha nela.

Lista vazia, sem filtro: `Nenhum processo na Análise Final.`

**Posição** é o `posicao_rank` de Atribuir Processo e Consulta de Processo. Sem vínculo, ou vínculo fora do ranking, a célula mostra **—**. Filtro de atribuição, CRE, unidade, status ou busca não altera o número. O clique no cabeçalho alterna a ordem da lista visível: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

**Interessados**, **Cargo** e **CPF** seguem a lista atribuída: com vínculo gravado no processo, nome, `Cargo.descricao` e CPF do servidor; sem vínculo, o texto de `ProcessosSEI.interessados`, cargo **—** e CPF vazio. Nome e cargo longos ficam em duas linhas, com **ver mais** e **ver menos**. Assunto e data de autuação continuam o snapshot SEI local. A fila não consulta assinatura no SEI.

## Página do processo

Título **Análise Final**. O PDF ocupa o restante da tela (`iframe`). Rodapé: **Voltar**, **Desfavorável**, **Favorável**.

O PDF sai de `gerar_ficha_de_analise_pdf_bytes` com os dados de `buscar_dados_ficha`. Não chama `_persistir_campos_ficha` e não inclui documento no SEI. O card Solicitação mostra **Meses concedidos** com `qtd_meses_concedido` gravado na ficha. Sem número (nulo ou zero), o valor fica vazio. Processo de aposentadoria continua só leitura, o número do ranking, quando existe.

Sem `vinculo_id` em `ProcessoLP`: a página explica que a ficha não pode ser montada e os dois botões ficam desabilitados.

## Parecer

Body: `{ "processo", "decisao": "favoravel" | "desfavoravel" }`.

| Decisão | `status_id` | Histórico |
|---------|-------------|-----------|
| favoravel | 8 Despacho Concessório | `parecer_favoravel` |
| desfavoravel | 7 Indeferido | `parecer_desfavoravel` |

`analista_id` permanece o de antes. Confirmação em modal Bootstrap (“Registrar parecer favorável?” / “Registrar parecer desfavorável?”). Sucesso: flash e redirect para a listagem.

409 se o processo não está no status 6 ou está invalidado. Decidir de novo, já em 7 ou 8, também é 409.

Negação de acesso à fila: `O usuário não possui permissão para a Análise Final.`

## Chegada na fila

O envio da ficha aceito pelo SEI (`enviar_ficha_de_analise`) grava `evento_ficha_analise` e, no mesmo commit, passa `status_id` de 5 (Ficha de análise) para 6. Vale no primeiro envio e na substituição. Se o SEI recusar, a linha fica no 5. Se a ficha antiga for excluída e a nova não entrar, o número é limpo e o status continua 5. Emitir PDF e salvar os campos da ficha não mudam o status. No 6 esta rota de envio recusa. Linha devolvida ao 5 pelo **Retornar p/ Análise** da Análise SGDP pode ser enviada de novo; o SEI aceito leva outra vez ao 6. Esse retorno continua gravando o status 5. Linhas que já estavam no 5 com ficha gravada continuam no 5 até um novo envio aceito.

A certidão com NADA CONSTA também grava o 6 quando o processo está no status 2 ou quando a linha nasce agora. CONSTA grava o 3. Processo que já está no 4, 5, 6, 7 ou 8: a certidão atualiza `evento_certidao_corset` e o status fica. Detalhe: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).

## Fora desta tela

Documento de parecer no SEI. Novo nível de acesso.
