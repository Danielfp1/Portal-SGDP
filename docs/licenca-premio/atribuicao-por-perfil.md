# Licença Prêmio — Restrição de atribuição por perfil

**Data:** 18/06/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A funcionalidade **Atribuir Processo** do Sistema de Licença Prêmio respeita o **nível de acesso** do usuário logado. Papéis são **exclusivos** (igualdade de ID). Com `LP_LIBERADO_PARA_UNIDADES = True`, o Portal libera o card e as rotas para o **Atribuidor SUPLIC (3)** e o **Desenvolvedor (11)**. Antes do lançamento, só o 11 via o card ativo. Na API (`sgdp`), a listagem autoriza Atribuidor (3) e Desenvolvedor (11), com regras distintas de elegibilidade no select.
A funcionalidade **Atribuir Processo** do Sistema de Licença Prêmio respeita o **nível de acesso** do usuário logado. Papéis são **exclusivos** (igualdade de ID). Com `LP_LIBERADO_PARA_UNIDADES = True`, o Portal libera o card e as rotas para o **Atribuidor SUPLIC (3)** e o **Desenvolvedor (11)**. Antes do lançamento, só o 11 via o card ativo. Na API (`sgdp`), a listagem autoriza Atribuidor (3) e Desenvolvedor (11), com regras distintas de elegibilidade no select.

## Níveis de acesso (sistema LP, id 48)

| Constante | `nivel_acesso_id` | Papel LP | Card Atribuir | Pode atribuir na API? |
|-----------|-------------------|----------|---------------|------------------------|
| `USUARIO_LP_ANALISTA_SUPLIC` | 2 | Usuário analista (SUPLIC) | Não | Não |
| `USUARIO_LP_ATRIBUIDOR_SUPLIC` | 3 | Atribuidor (SUPLIC) | Sim | Sim |
| Constante | `nivel_acesso_id` | Papel LP | Card Atribuir | Pode atribuir na API? |
|-----------|-------------------|----------|---------------|------------------------|
| `USUARIO_LP_ANALISTA_SUPLIC` | 2 | Usuário analista (SUPLIC) | Não | Não |
| `USUARIO_LP_ATRIBUIDOR_SUPLIC` | 3 | Atribuidor (SUPLIC) | Sim | Sim |
| `USUARIO_LP_DESENVOLVEDOR` | 11 | Desenvolvedor | Sim | Sim |

O ID 4 (`Usuário 3`) **não é mais** Atribuidor.

### Mapa dos cards na home (Portal)

11 passa em tudo. Sem card quando sem acesso.

| Card | Quem vê |
|------|---------|
| Atribuir Processo | 3 |
| Consulta de Processo | 2, 3, 5, 6, 8, 9, 10 (todos menos GEFOP) |
| Ficha de análise | 2, 3 |
| Processos Atribuídos a Mim | 2, 3, 6, 8 |
| Análise Final | 9, 10 |
| Despachos Concessórios | 9 |
| Ocorrência GEVAN | 2, 3, 5, 6, 8, 9, 10 |
| Ocorrência GEFOP | 7 |
| Lançar e Comunicar | 7, 10 |
| Análise SGDP | 9, 10 |

Helpers: `acesso_consulta_processo_lp()`, `acesso_processos_atribuidos_a_mim_lp()`, `acesso_acoes_despacho_suplic_lp()`, `acesso_analise_final_lp()` (Análise Final e Análise SGDP), `acesso_card_ocorrencia_gevan_lp()`, `acesso_card_ocorrencia_gefop_lp()`, `acesso_card_lancar_comunicar_lp()`, `acesso_despachos_concessorios_lp()`, `acesso_exclusivo_lp(3)` (Atribuir). O 11 entra em todos pelo `acesso_exclusivo_lp`.

### Quem cada atribuidor pode selecionar

| Perfil do caller | Papéis elegíveis no select |
|------------------|----------------------------|
| Atribuidor (3) | Usuário analista (2), Atribuidor (3) |
| Desenvolvedor (11) | Usuário analista (2), Atribuidor (3), Desenvolvedor (11) |

**Atribuições legadas:** registros em `ProcessosSEI.atribuicao` cujo servidor não possui mais acesso ao LP (`nivel_acesso_id = None`) permanecem visíveis e selecionáveis, para não quebrar dados históricos.

## Fluxo de verificação (API — sgdp)

```mermaid
flowchart TD
    request[Requisição listar_processos_atribuicao] --> jwt[JWT: CPF do caller]
    jwt --> acesso[Consulta Acesso sistema_id=48]
    acesso --> usuarioCaller{usuario_caller em 3 ou 11?}
    usuarioCaller -->|Não| err403[403 sem permissão]
    usuarioCaller -->|Sim| usuarios[Define usuarios_elegiveis]
    usuarios --> lista[Lista usuarios e processos filtrados]
```

### Funções principais

Arquivo: `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py`

| Função | Responsabilidade |
|--------|------------------|
| `_obter_id_usuario_lp_do_caller()` | Lê CPF do JWT e retorna o papel LP (`nivel_acesso_id` no sistema 48) |
| `_obter_id_usuario_lp_servidor(servidor_id)` | Papel LP de um servidor específico |
| `_elegivel_por_usuario_atribuicao()` | Decide se servidor aparece no select |
| `_listar_usuarios_atribuicao_lp(..., usuarios_elegiveis)` | Lista usuários filtrados por papel |
| `listar_processos_atribuicao_service()` | Valida caller e retorna 403 se não autorizado |

### Resposta da API

Sucesso inclui o campo `usuarios_elegiveis_atribuicao` e, em cada usuário:

- `usuario_id` (`SGDP_SISTEMA_ACESSOS_USUARIOS.id` — valor do select / `analista_id`)
- `id_sei` (para SOAP e espelho em `ProcessosSEI.atribuicao`)
- `nivel_acesso_id`
- `elegivel_para_atribuicao`
- `atribuicao_existente`
- `acesso_ao_sistema`

Erro de permissão:

```json
{
  "status": "error",
  "message": "O usuário não possui permissão para atribuir processos."
}
```

HTTP **403**.

## Endpoint de atribuição (OK)

Arquivo: `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py`  
Função: `atribuir_processo_lp_service`  
Rota API: `POST /api/sistema_de_licenca_premio/atribuir_processo`  
Proxy Portal: `POST /sistema_de_licenca_premio/atribuir_processo/atribuir`

Request:

```json
{ "processo": "…", "analista_id": 123 }
```

Fluxo:

1. Valida caller (nível 3 ou 11) e elegibilidade do `analista_id`.
2. Exige `id_sei` do analista.
3. Chama `POST /api/sei_api/atribuir_processo` (`IdUnidade=12479`, `IdUsuario=id_sei`).
4. Se o SEI falhar → HTTP 502; **não** grava no SGDP.
5. Upsert em `SGDP_SISTEMA_LP_PROCESSOS` (`analista_id`, `status_id=1` na criação).
6. Atualiza `ProcessosSEI.atribuicao` no snapshot atual com o `id_sei`.

No template, o `option.value` do select é `usuario_id` (não mais `id_sei`).

## Comportamento no Portal-SGDP

### Home — card condicional

Arquivo: `app/templates/sistema_de_licenca_premio/home/home.html`

- Variável `pode_atribuir` vem de `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)` na `home_page` (3 e 11 com `LP_LIBERADO_PARA_UNIDADES`)
- Variável `pode_atribuir` vem de `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)` na `home_page` (3 e 11 com `LP_LIBERADO_PARA_UNIDADES`)
- Se **sim:** card ativo com link para `/atribuir_processo`
- Se **não:** o card **não aparece** (mesmo padrão dos demais cards da home LP)
- Se **não:** o card **não aparece** (mesmo padrão dos demais cards da home LP)

### Rotas protegidas

Arquivo: `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py`

Piso `@acesso_requerido(..., "Usuário")` + gate exclusivo `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)` (não usar `>=` do decorator global).

| Rota | Quem acessa hoje |
|------|------------------|
| `/` (home) | Qualquer acesso ao sistema LP |
| `/atribuir_processo` | 3 e 11 |
| `/atribuir_processo/listar` | 3 e 11 |
| `/atribuir_processo/atribuir` | 3 e 11 |
| `/atribuir_processo` | 3 e 11 |
| `/atribuir_processo/listar` | 3 e 11 |
| `/atribuir_processo/atribuir` | 3 e 11 |

A tela (colunas, filtros, status de ProcessoLP) está em [atribuir-processo.md](atribuir-processo.md).

## Commits de referência (18/06/2026)

### sgdp

| Commit | Mensagem |
|--------|----------|
| `9425b49` | `refactor(sistema de licença prêmio): Restringe atribuição por perfil` |
| `5639234` | `fix(sistema de licença prêmio): Propaga erro de permissão` |

### Portal-SGDP

| Commit | Mensagem |
|--------|----------|
| `a6452e3` | `fix(Sistema de Licença Prêmio): Ajusta acesso à atribuição` |
| `66fb48a` | `feat(Sistema de Licença Prêmio): Exibe card de atribuição conforme permissão` |
| `0446bb8` | `fix(Sistema de Licença Prêmio): Ajusta lista de usuários para atribuição` |

## Verificação manual sugerida

1. Entrar no LP com perfil **Usuário analista (2):** card "Atribuir Processo" não aparece; rota `/atribuir_processo` bloqueada pelo gate exclusivo.
2. Entrar com perfil **Atribuidor (3):** card ativo; listagem e atribuição liberadas (API e Portal).
1. Entrar no LP com perfil **Usuário analista (2):** card "Atribuir Processo" não aparece; rota `/atribuir_processo` bloqueada pelo gate exclusivo.
2. Entrar com perfil **Atribuidor (3):** card ativo; listagem e atribuição liberadas (API e Portal).
3. Entrar com perfil **Desenvolvedor (11):** card ativo; listagem inclui níveis 2, 3 e 11.
4. Chamar a API de listagem com token de usuário nível 2: resposta **403**.

## Relacionado

- Tela e listagem: [atribuir-processo.md](atribuir-processo.md)
- Redirecionar para tela de login em 401 na API é escopo distinto: trata autenticação (401), não permissão (403).
