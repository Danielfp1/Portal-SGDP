# Portal SGDP — instruções para o Claude Code

## Organização do código: scripts, rotas e services

Todo código novo ou alterado segue a ordem abaixo. Ao criar uma função num arquivo que já existe, coloque-a na camada e na seção certas, e não no fim do arquivo. Reorganizar por inteiro um arquivo antigo que ainda não segue o padrão só quando isso for pedido: gera diffs grandes e difíceis de revisar.

A referência pronta é o Sistema de Férias: `app/templates/sistema_de_ferias/*/_scripts.html`, `app/routes/sistema_de_ferias/` e `app/services/sistema_de_ferias/`.

Reorganizar é só mover blocos inteiros (a função com o comentário colado nela). Não renomeie, divida nem altere o corpo de funções para encaixá-las no padrão.

### Scripts de front-end (`_scripts.html`)

1. **Constantes e estado** — `const`/`let` de topo, antes de todas as funções. Uma constante que lê outra ao ser criada vem depois dela (ex.: `ACOES_CONFIRMACAO` usa `ROTAS`).
2. **UI e modais** — manipulação do DOM. Primeiro abrir e fechar modais; depois as interações ligadas ao HTML (parcelas, seleção, tabela, busca) e os helpers de DOM (`el`, `definirHint`, `alternarOverlay`).
3. **Utilitários** — máscaras de input, validações de condições, regras de negócio locais e transformações de dados (ex.: `formatarCpf`, `calcularDias`, a regra dos 364 dias do período aquisitivo, `validarParcelas`, montagem do payload).
4. **Chamadas** — funções que chamam rotas do Portal ou a API: `pedirJson`, `erroDe` e as que fazem `fetch`.
5. **Inicialização** — o `DOMContentLoaded` fecha o arquivo.

Uma função mista fica na camada do seu propósito: abrir um modal que busca dados antes continua em "UI e modais". A camada de chamadas reúne as funções cuja razão de existir é a requisição (enviar cadastro, confirmar férias, buscar vínculos).

Dentro de cada camada, agrupe por assunto (um modal, a tabela, as parcelas) em subseções.

### Rotas e services (Python)

- Ordem: imports → constantes (e o blueprint, nas rotas) → auxiliares gerais → uma seção por funcionalidade. Dentro de cada seção, auxiliares primeiro e services ou endpoints por último.
- O que é lido na importação vem antes de quem usa: o blueprint antes das rotas; um mapa como `ETAPAS` depois das funções que ele referencia.
- Auxiliar usado por mais de uma seção fica em "Auxiliares gerais" ou na primeira seção que precisa dele.
- Nas rotas, a lista `from … import (...)` dos services segue a ordem das seções.

### Comentários de seção

Use o estilo de banner que o arquivo já usa.

JS — camada com `=`, subseção com `-`:

```js
/* ===========================================================================
 *  1. UI e modais — manipulação do DOM e interações da página
 * ========================================================================= */

/* ---------------------------------------------------------------------------
 *  Modal de cadastro de férias
 * ------------------------------------------------------------------------- */
```

Python — `# ` seguido de 161 `=` (subseção com `-`), ou a linha de 192 `#` nos arquivos que já usam esse estilo:

```python
# =================================================================================================================================================================
# Cadastro, consulta e edição de férias
# =================================================================================================================================================================
```
