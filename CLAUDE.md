# Portal SGDP — instruções para o Claude Code

## Portal e API

O Portal e a API são pastas irmãs na Área de Trabalho: este projeto é o Portal, e a API fica em `../sgdp`. Para trabalhar nos dois, abra o Claude Code aqui com `claude --add-dir ../sgdp` e leia também `../sgdp/CLAUDE.md`, que não é carregado sozinho.

O back do Portal (rotas e services) só repassa: chama a API do SGDP ou a API do SEI e devolve a resposta. Validação, regra de negócio e acesso ao banco ficam na API.

Mudou o payload ou a resposta de um endpoint? Atualize os dois lados no mesmo passo: service e rota da API, service e rota do Portal e o `_scripts.html` que chama a rota.

## Referência

Código novo segue o estilo destes dois sistemas:

- Férias Coletivas: `app/services/sistema_de_ferias_coletivas/sistema_de_ferias_coletivas.py`, `app/routes/sistema_de_ferias_coletivas/sistema_de_ferias_coletivas.py` e `app/templates/sistema_de_ferias_coletivas/`
- Gratificação de Formação Avançada: `app/services/sistema_de_gratificacao_de_formacao_avancada/sistema_de_gratificacao_de_formacao_avancada.py`, `app/routes/sistema_de_gratificacao_de_formacao_avancada/sistema_de_gratificacao_de_formacao_avancada.py` e `app/templates/sistema_de_gratificacao_de_formacao_avancada/`

## Como escrever o código

- Simples e direto, escrito supondo que o usuário preenche tudo certo.
- Sem constantes de topo de arquivo (status, listas de campos, mapas, tabelas de rotas). O valor vai escrito onde é usado, e um mapa vira `if/elif`. Continuam existindo: os imports, o blueprint e os valores que vêm da configuração ou do `.env` (URLs, tokens, senhas), que nunca são escritos no código. `const` de variável local dentro de função, no JS, é normal.
- Um texto que também é gravado ou lido na API, como um status (`"Concluído"`) ou uma etapa da esteira (`"aguardando_concessao"`), é escrito exatamente igual nos dois projetos.
- Menos funções: uma função auxiliar só existe se for usada em dois ou mais lugares; senão o código fica dentro de quem o usa.
- Sem validação no JavaScript nem no back do Portal. Atributos do HTML (`required`, `type="date"`) podem ser usados, porque não custam código. Quando a API responder `"status": "error"`, a página mostra o `message` num alert, e isso fica numa função só.
- Sem `try/except` em cada função. Falha inesperada (a API fora do ar, por exemplo) é tratada num lugar só, do jeito que os sistemas de referência fazem.
- Comentários curtos, em português simples, dizendo o que o bloco faz.
- Não reorganize nem refatore arquivos de outros sistemas sem que isso seja pedido.

## Ordem dentro dos arquivos

Ao criar uma função num arquivo que já existe, coloque-a na seção certa, e não no fim do arquivo.

### Scripts de front-end (`_scripts.html`)

1. **Estado** — os `let` de topo que a página altera (página atual, itens selecionados), se houver.
2. **UI e modais** — abrir e fechar modais; depois tabela, busca, parcelas e os helpers de DOM.
3. **Utilitários** — só formatação e contas simples (ex.: `formatarCpf`, `calcularDias`).
4. **Chamadas** — a função que faz o `fetch` e mostra o erro, e as funções que chamam as rotas do Portal.
5. **Inicialização** — o `DOMContentLoaded` fecha o arquivo.

Dentro de cada camada, agrupe por assunto (um modal, a tabela, as parcelas) em subseções.

### Rotas e services (Python)

Imports → blueprint (nas rotas) → uma seção por funcionalidade. Dentro de cada seção, auxiliares (quando existirem) primeiro e services ou endpoints por último. Nas rotas, a lista `from … import (...)` dos services segue a ordem das seções.

### Comentários de seção

Use o estilo de banner que o arquivo já usa.

JS — camada com `=`, subseção com `-`:

```js
/* ===========================================================================
 *  2. UI e modais — manipulação do DOM e interações da página
 * ========================================================================= */

/* ---------------------------------------------------------------------------
 *  Modal de cadastro de férias
 * ------------------------------------------------------------------------- */
```

Python — `# ` seguido de 161 `=` (subseção com `-`), ou a linha de 192 `#` nos arquivos que já usam esse estilo:

```python
# =================================================================================================================================================================
# Cadastro de férias
# =================================================================================================================================================================

# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Auxiliares
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
```
