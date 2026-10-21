# Perfis de nível por sistema

**Data:** 08/10/2026  
**Repositórios:** `Portal-SGDP`, `sgdp`

## O que muda na tela

No Sistema de Acessos, o modal Novo acesso (criar e editar) monta o select de nível a partir do sistema escolhido.

- Sistema com linha em `SGDP_SISTEMA_ACESSOS_PERFIS`: o select lista só esses perfis, na ordem do `nivel_acesso_id`. O valor gravado continua sendo esse id.
- Sistema sem linha: o select segue a escada genérica de `SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS` (`descricao`).
- Trocar o sistema reconstrói o select. Se o id atual não estiver na lista nova, o select volta ao placeholder.
- No editar, o id atual fica selecionado quando ele está na lista. Acesso antigo cujo id não tem perfil continua na coluna com a `descricao` global; ao editar, esse id não vem selecionado.

A coluna Nível e a busca da listagem usam o `rotulo` quando existe. Sem rótulo, continuam na `descricao`.

## Tabela

`SGDP_SISTEMA_ACESSOS_PERFIS`

| Coluna | Papel |
|--------|--------|
| `sistema_id` | FK para `SGDP_SISTEMA_ACESSOS_SISTEMAS` |
| `nivel_acesso_id` | FK para `SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS` |
| `rotulo` | Nome mostrado no select, na coluna e na busca |

Único em (`sistema_id`, `nivel_acesso_id`). A `descricao` global dos níveis não muda. `verificar_acesso` continua buscando "Usuário", "Analista 2" etc.

A migration `f3a8c1d04e27` cria a tabela e grava os nove perfis do Licença Prêmio (`sistema_id` 48):

| `nivel_acesso_id` | `rotulo` |
|-------------------|----------|
| 2 | SUPLIC |
| 3 | Atribuidor SUPLIC |
| 5 | CORSET |
| 6 | GEVAN |
| 7 | GEFOP |
| 8 | GEMOS |
| 9 | Analista Final |
| 10 | SGDP |
| 11 | Desenvolvedor |

Os ids 1 e 4 não têm linha. Quem aplica a migration é o operador do banco. Sem ela, a home do Sistema de Acessos falha ao ler a tabela.

Renomear um perfil depois é `UPDATE` do `rotulo` em `app/scripts/sistema_de_acessos/`. Linha nova só para um id que o código já trata. Não há tela para cadastrar ou renomear.

## Onde está no código

| Peça | Arquivo |
|------|---------|
| Modelo | `app/models/sistema_de_acessos/PerfilAcesso.py` (Portal e API) |
| Leitura no Portal | `app/services/sistema_de_acessos/perfis_acesso.py` |
| Select do modal | `app/templates/sistema_de_acessos/home/_modal_novo_acesso/_scripts.html` |
| Gravação | `conceder_acesso_to_usuario` em `app/services/sistema_de_acessos/sistema_de_acessos.py` |
| Debug LP | `_opcoes_niveis` em `sgdp/app/services/api/sistema_de_licenca_premio/debug_sandbox_lp.py` |

`listar_perfis_do_sistema` devolve os perfis de um sistema. `rotulo_do_nivel` devolve o rótulo de um par, ou nada se não houver linha. `nivel_pode_ser_gravado` aceita qualquer id da escada quando o sistema não tem perfil; com perfil, recusa id de fora. A recusa volta em flash de erro e não faz commit.

O sandbox de debug do Licença Prêmio oferece os ids de `NIVEIS_DEBUG_LP`. O texto vem do `rotulo`. Sem linha, usa o texto que já está na tupla. Quem pode abrir a barra e o gate da API: [debug-sandbox.md](../licenca-premio/debug-sandbox.md).

O que cada perfil do Licença Prêmio pode fazer continua no código, pelo id.
