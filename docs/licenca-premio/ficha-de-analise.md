# Ficha de Análise — Licença Prêmio

**Data:** 09/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

A **Ficha de Análise** é o documento principal gerado durante a análise de um processo de Licença-Prêmio pela SUPLIC. Ela substitui o formulário do antigo sistema legado em Access que gerava o mesmo PDF.

O cálculo no PDF usa os quinquênios já persistidos (`buscar_quinquenios`). A tela **Cálculo** da home não muda nesta entrega.

## Onde acessar

```
GET /sistema_de_licenca_premio/ficha_de_analise?vinculo_id=<id>&processo=<protocolo-sei>
```

Entrada principal: botão **Gerar ficha de análise** em [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md) (status 5). Sem `vinculo_id` na query, com `processo` presente: flash `error` e redirect para a listagem.

O card da home continua apontando para a mesma rota (sem query). **Enviar ao SEI** só aparece quando `vinculo_id` e `processo` vêm na URL.

`voltar_href`: listagem, se a tela abriu pela query; senão, home do LP.

## Campos e fontes

### Card 1 — Servidor (somente leitura)

| Campo exibido | Fonte |
|---|---|
| Nome | `Servidor.nome` |
| CPF | `Servidor.cpf` |
| Cargo | `Vinculo.cargo.descricao` |
| Lotação | `Modulacao.unidade.nome_folha` |
| CRE | `Modulacao.unidade.coordenacao_regional.nome` |
| Nomeação | `Vinculo.data_inicio` (data de início do vínculo = posse/nomeação) |
| Idade | Calculada de `Servidor.data_nascimento` |

Esses dados são carregados via `POST /sistema_de_licenca_premio/buscar_dados_ficha` ao abrir a página.

### Card 2 — Dados do Processo

| Campo | Origem | Editável |
|---|---|---|
| Nº Processo SEI | Query param `?processo=` | Não (readonly) |
| Nº Evento (Requerimento) | `ProcessoLP.eventos_json.evento_requerimento` | Sim — obrigatório se ausente |
| Processo de Aposentadoria | `RankingLP.processo_aposentadoria` | Sim (pode corrigir). Sem valor: campo em branco, sem placeholder |
| Qtd Licenças (meses) | `ProcessoLP.qtd_meses_solicitado` | Sim |
| Data inicial do gozo | — | Sim (analista preenche) |
| Tipo (Adm./Judicial) | — | Sim — radio manual (futuro: derivar de `ProcessosGoiasprev.classficacao`) |
| Gera Contrato | — | Sim — checkbox |
| Habilitação | — | Sim — texto livre do analista |
| Motivação / Observação | — | Sim — observação livre do analista |

> **Nº Evento**: se `evento_requerimento` estiver nulo no `ProcessoLP.eventos_json`, um aviso amarelo aparece solicitando que o analista preencha. O número é necessário para o **Despacho Concessório**.

### Card 3 — Movimentações

Datas dos atos administrativos. Campos: Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção, Cancela Opção.

**Nomeia** é pré-preenchido com `Vinculo.data_inicio` (editável). No PDF, a data sai em `DD/MM/YYYY` (`formatar_data_br`).

## Geração do PDF (preview)

Rota: `POST /sistema_de_licenca_premio/emitir_ficha_de_analise`

**Emitir PDF** só pré-visualiza no modal. Não escreve no SEI.

O PDF é montado por `gerar_ficha_de_analise_pdf_bytes` que:

1. Re-busca dados do servidor via `buscar_dados_do_servidor_service(vinculo_id)`.
2. Busca afastamentos via API (`buscar_afastamentos_lp_novo`).
3. Busca averbações via API (`buscar_lp_averbacoes`).
4. Busca quinquênios via `buscar_quinquenios_calculo_service(vinculo_id)`. O PDF usa `status_q` (coluna Status) e `usufruida` (X na coluna Usufruída).
5. Grava `analista_nome` da sessão (`session["servidor"]["nome"]`) — quem emite o PDF; ignora o hidden do formulário se vier vazio.
6. Combina com os campos do formulário enviados via POST JSON.
7. Número do vínculo no PDF: `Vinculo.vinculo` (número RH), não o `vinculo_id`.
8. **Gera / não gera contrato:** marca **X** no quadrado correspondente ao checkbox do formulário.

## Enviar ao SEI

Rota Portal: `POST /sistema_de_licenca_premio/enviar_ficha_de_analise`  
API: `POST /api/sistema_de_licenca_premio/enviar_ficha_de_analise`

O Portal gera o mesmo PDF do preview, envia em base64 para a API LP e a API inclui documento **Tipo R** no SEI (unidade `12479`). O Portal **não** chama `/api/sei_api` direto.

| Item | Valor |
|------|--------|
| `Tipo` | `R` |
| `IdSerie` | `808` (anexo PDF; mesma série da modulação GEMOS) |
| `NomeArvore` | `Ficha de Análise` |
| `NomeArquivo` | `ficha_de_analise.pdf` |
| `NivelAcesso` | `0` |
| Chave | `eventos_json.evento_ficha_analise` |

A API revalida perfil SUPLIC, `status_id = 5`, `analista_id` = caller, `vinculo_id` do `ProcessoLP` e ausência de `evento_ficha_analise`. Já existe o evento → HTTP 409. Falha no SEI → rollback. **Não** altera `status_id`.

Sucesso: flash `success` com link do documento e redirect para Processos Atribuídos a Mim. Erro: alerta inline na ficha (sem `alert()`).

## Endpoints BFF

| Rota | Método | Descrição |
|---|---|---|
| `/sistema_de_licenca_premio/ficha_de_analise` | GET | Abre a tela |
| `/sistema_de_licenca_premio/buscar_dados_ficha` | POST | Retorna dados consolidados para pré-preenchimento |
| `/sistema_de_licenca_premio/emitir_ficha_de_analise` | POST | Gera e retorna o PDF (preview) |
| `/sistema_de_licenca_premio/enviar_ficha_de_analise` | POST | Gera o PDF e inclui no SEI |

## Fluxo

```
Processos Atribuídos a Mim (status 5)
    → clica "Gerar ficha de análise"
    → GET /ficha_de_analise?vinculo_id=&processo=
    → JS busca dados consolidados (servidor + ProcessoLP + RankingLP)
    → analista ajusta o necessário
    → Emitir PDF → preview no modal
    → Enviar ao SEI → PDF no processo + evento_ficha_analise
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
- [Enviar ficha de análise (API)](../../../sgdp/docs/licenca-premio/ficha-de-analise.md)
