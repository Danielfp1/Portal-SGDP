# Licença Prêmio — Análise do Superintendente

**Data:** 30/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

Tela do status 6 (nome gravado: **Análise Secretária**). O título da tela é **Análise do Superintendente**. A listagem segue o visual de Processos Atribuídos a Mim. **Analisar** abre o PDF da ficha já gravada. **Favorável** e **Desfavorável** só mudam `status_id` no banco. Nada entra no SEI.

Deferir e indeferir continuam com a SUPLIC, nos despachos dos status 8 e 7.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Análise do Superintendente**, no bloco do desenvolvedor, ao lado de Processos Atribuídos a Mim |
| Quem vê o card ativo | Desenvolvedor (11), ou quem tem vínculo vigente de superintendente na SGDP (`funcao_id` 359, `unidade_id` 175), mesmo com outro `nivel_acesso_id` e com `LP_LIBERADO_PARA_UNIDADES = False` |
| Quem vê o card inativo | Demais perfis. No 9 sem o vínculo, o card fica inativo com o aviso do vínculo |
| Visualizar | `acesso_analise_superintendente_lp` / `_negar_visualizar_analise_superintendente_lp` |
| Registrar parecer | `pode_registrar_parecer_analise_superintendente_lp` / `_negar_registrar_parecer_analise_superintendente_lp` (não vale para 11) |
| Vínculo do superintendente | `funcao_id` **359** e `unidade_id` **175** na modulação vigente |
| Clique | API revalida em cada rota; POST `decidir` bloqueado para Desenvolvedor |

## Rotas

| Camada | Método | Caminho |
|--------|--------|---------|
| Portal | GET | `/sistema_de_licenca_premio/analise_superintendente` |
| Portal | POST | `/sistema_de_licenca_premio/analise_superintendente/listar` |
| Portal | GET | `/sistema_de_licenca_premio/analise_superintendente/processo?processo=` |
| Portal | GET | `/sistema_de_licenca_premio/analise_superintendente/pdf?processo=` |
| Portal | POST | `/sistema_de_licenca_premio/analise_superintendente/decidir` |
| API | POST | `/api/sistema_de_licenca_premio/analise_superintendente/listar` |
| API | POST | `/api/sistema_de_licenca_premio/analise_superintendente/decidir` |

O número do processo abre o SEI pelo BFF `POST /sistema_de_licenca_premio/get_link_processo`.

## Fila

`status_id = 6` e `invalidado = false`. Não filtra `analista_id`: o processo aparece mesmo se o analista for outra pessoa.

Colunas: Processo, Status, **Posição**, Data início, Interessados, CPF, Assunto, Observação, Ação. Filtros de status e número no browser. **Atualizar**, na barra de filtros, recarrega a página. Paginação. A coluna Ação é o botão **Analisar**. Sem `acoes[]` e sem modais de despacho, assinar ou encaminhar.

**Posição** é o `posicao_rank` de Atribuir Processo e Consulta de Processo. Sem vínculo, ou vínculo fora do ranking, a célula mostra **—**. Filtro de status ou número não altera o número. O clique no cabeçalho alterna a ordem da lista visível: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

**Interessados** e **CPF** seguem a lista atribuída: com vínculo gravado no processo, nome e CPF do servidor; sem vínculo, o texto de `ProcessosSEI.interessados` e CPF vazio. Assunto e data de autuação continuam o snapshot SEI local. A fila não consulta assinatura no SEI.

## Página do processo

Título **Análise do Superintendente**. O PDF ocupa o restante da tela (`iframe`). Rodapé: **Voltar**, **Desfavorável**, **Favorável**.

O PDF sai de `gerar_ficha_de_analise_pdf_bytes` com os dados de `buscar_dados_ficha`. Não chama `_persistir_campos_ficha` e não inclui documento no SEI.

Sem `vinculo_id` em `ProcessoLP`: a página explica que a ficha não pode ser montada e os dois botões ficam desabilitados.

## Parecer

Body: `{ "processo", "decisao": "favoravel" | "desfavoravel" }`.

| Decisão | `status_id` | Histórico |
|---------|-------------|-----------|
| favoravel | 8 Despacho Concessório | `parecer_favoravel` |
| desfavoravel | 7 Indeferido | `parecer_desfavoravel` |

`analista_id` permanece o de antes. Confirmação em modal Bootstrap (“Registrar parecer favorável?” / “Registrar parecer desfavorável?”). Sucesso: flash e redirect para a listagem.

409 se o processo não está no status 6 ou está invalidado. Decidir de novo, já em 7 ou 8, também é 409.

## Fora desta tela

Passagem do status 5 para o 6. Documento de parecer no SEI. Novo nível de acesso ou renomear o nível 9. Troca do texto gravado “Análise Secretária”.
