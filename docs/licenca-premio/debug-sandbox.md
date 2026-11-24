# Sandbox de debug LP

Barra no layout do Licença Prêmio (`utils/_debug_sandbox_lp.html`) para trocar o perfil LP da sessão, o processo de teste, o status dessa linha e o `eventos_json`.

## Quem vê

- Allowlist `USUARIOS_DEBUG_LP_IDS` (124, 15, 185), ou
- Desenvolvedor (nível 11) via `possui_acesso_desenvolvedor_lp()`, ou
- Sticky de sessão Flask (`lp_sandbox_liberado`) depois de ter sido liberado — trocar o perfil no sandbox não remove o HTML na mesma sessão.

Gate: `pode_usar_debug_sandbox_lp()` (Portal) e o mesmo critério na API (`debug_sandbox_lp.py`).

## Visibilidade

- Default: barra **oculta** (demo sem explicar o que é).
- Atalho **Ctrl+Alt+D** alterna mostrar/esconder.
- Preferência em `sessionStorage` (`lp-debug-sandbox-visivel`) — vale na aba; some ao fechar.
- O estado da API só é carregado na primeira vez que a barra fica visível.

## Processo de teste

O seletor aceita só `PROCESSOS_DEBUG_LP`: `202500006057372`, `202400006072677` e `202600006083562`. A aba guarda a escolha em `sessionStorage` (`lp-debug-sandbox-processo`). Aba nova abre em `PROCESSO_DEBUG_LP` (`202500006057372`). Status e JSON gravam na linha ativa mais recente desse número. Sem linha ativa, a barra cria uma. Outro número a API recusa.
