# Download do instalador Portal-SGDP (navbar sgdp web)

**Data:** 25/06/2026 (atualizado em 03/07/2026 — GitHub removido, tudo centralizado no GitLab)  
**Repositório principal:** `sgdp`  
**Relacionado:** `Portal-SGDP` (publica o instalador como Generic Package no GitLab interno)

## Objetivo

Permitir que um usuário **logado no sgdp web** baixe o instalador desktop (`.exe`) mais recente do Portal-SGDP, publicado como **Generic Package** no GitLab interno (`git.educacao.go.gov.br`), pelo menu da navbar, com barra de progresso e opção de cancelar o download.

**Público:** desenvolvedores e equipe de infra que mantêm a shell web do SGDP.

## Por que GitLab e não GitHub

O download pela navbar usava a API do GitHub (`SGDP-TI/Portal-SGDP`), mas o servidor `sgdp` não alcança `release-assets.githubusercontent.com` (CDN onde o GitHub guarda o binário dos assets de release) — o firewall corporativo bloqueia esse host, mesmo baixando pela API oficial (a API sempre redireciona pra esse CDN, não tem como evitar do lado do código).

Testado e confirmado a partir do servidor: `git.educacao.go.gov.br` responde rápido e autentica normalmente. O GitLab self-hosted serve a **Generic Package Registry** direto do mesmo host, sem redirecionar pra CDN externo — por isso a fonte do instalador da navbar foi migrada pra lá.

O GitHub foi removido por completo do Portal-SGDP: o fallback do **app desktop** (rota `/update`, usado quando `Z:\` está inacessível) também passou a baixar do mesmo Generic Package no GitLab, em vez de manter uma segunda integração paralela.

## Diferença em relação ao app desktop

Esta funcionalidade **não** é o fluxo de atualização do **Portal-SGDP** (PyWebView). São caminhos distintos:

| Aspecto | sgdp web (este doc) | Portal-SGDP desktop |
|---------|---------------------|---------------------|
| Onde roda | Browser (qualquer sistema no sgdp web) | App instalado no Windows |
| Entrada | Navbar → **Baixar App Portal SGDP** | Rota `/update` e modal de atualização |
| Fonte do `.exe` | Sempre GitLab (Generic Package mais recente) | Rede `Z:\` se acessível e com `Portal*.exe`; senão GitLab (mesmo Generic Package) |
| Comportamento | Salva o arquivo no Downloads do browser | Baixa e **abre** o instalador localmente |
| Arquivo principal | `sgdp/app/routes/base/download_portal.py` | `Portal-SGDP/app/routes/base/update.py` |

### Fluxo Portal desktop (`GET /update`)

1. Frontend chama `GET /update?verificar=1` — se `Z:\` inacessível, exibe aviso no modal antes do download.
2. `GET /update` resolve o diretório pela regional (`CENTRALIZADA` vs regionais).
3. Se a pasta estiver acessível e existir `Portal*.exe`, abre o mais recente da rede.
4. Caso contrário (pasta inacessível **ou** sem executável), baixa o pacote mais recente do GitLab (`Portal-SGDP/app/utils/gitlab_utils.py`, `download_exe()`) e abre o `.exe` salvo em Downloads.

### Publicação do instalador (build)

O script `Portal-SGDP/app/scripts/sistema_de_acessos/script_gerar_instalador_e_substituir.py` grava o `.exe` nas três pastas já previstas no README do projeto e publica no GitLab, única fonte online usada tanto pela navbar do sgdp web quanto pelo fallback do `/update`.

| Pasta na rede | Arquivo | Uso |
|---------------|---------|-----|
| `Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\` | `Portal-SGDP-Setup {versao}.exe` | Histórico + upload GitLab |
| `Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL\` | `Portal-SGDP-Setup {versao}.exe` | `/update` (regionais) |
| `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\INSTALADOR\` | `Portal-SGDP-Setup {versao}.exe` | `/update` (CENTRALIZADA) |

Depois de copiar para as três pastas, o script chama `upload_exe(caminho, versao)` (`Portal-SGDP/app/utils/gitlab_utils.py`), que publica o Generic Package no GitLab.

## Por que proxy no Flask

O instalador é publicado como **Generic Package** num projeto GitLab privado. O navegador não pode acessar o pacote diretamente sem expor credenciais. O Flask atua como proxy seguro:

- `GITLAB_TOKEN` fica apenas no `.env` do servidor `sgdp`
- O browser chama `GET /baixar/portal-sgdp` (sessão autenticada)
- O servidor busca o pacote mais recente na API do GitLab e repassa o stream ao cliente

## Arquitetura

```mermaid
sequenceDiagram
    participant User
    participant Navbar
    participant Modal as modalDownload_JS
    participant Flask as GET_baixar_portal_sgdp
    participant GitLab as GitLab_Generic_Package_Registry

    User->>Navbar: Baixar App Portal SGDP
    Navbar->>Modal: modalDownload(titulo, url, opcoes)
    Modal->>Flask: fetch com AbortSignal
    Flask->>GitLab: GET packages (mais recente) + stream do arquivo
    GitLab-->>Flask: chunks (sem redirect pra CDN)
    Flask-->>Modal: stream + Content-Length
    Modal->>User: blob salvo como .exe
```

## Configuração

| Variável | Onde | Obrigatório |
|----------|------|-------------|
| `GITLAB_TOKEN` | `.env` do `sgdp` | Sim — token com acesso de leitura (`read_api`) ao projeto GitLab do instalador |

Sem `GITLAB_TOKEN`, `stream_instalador()` lança exceção e a rota retorna **500** com JSON `{"status":"error","message":"..."}` (mensagem exibida no `modalAviso`).

Host, projeto e nome do pacote estão fixos no utilitário (mesmo projeto em dev e produção):

- `GITLAB_URL = "https://git.educacao.go.gov.br"`
- `PROJECT_ID = "94"`
- `PACKAGE_NAME = "portal-sgdp-installer"`

O arquivo usado é o primeiro `.exe` do pacote mais recente (por `created_at`); se não houver `.exe`, usa o primeiro arquivo da lista.

## Backend

| Peça | Arquivo | Responsabilidade |
|------|---------|------------------|
| Utilitário GitLab | `sgdp/app/utils/gitlab_utils.py` | `pegar_versao_mais_recente()`, `stream_instalador()` — chunks de 8 KB |
| Rota | `sgdp/app/routes/base/download_portal.py` | `GET /baixar/portal-sgdp`, `@login_required`, `Response` streaming |
| Registro | `sgdp/app/config/config.py` | Blueprint `download_portal_page` importado e registrado após `home_page` |

### Rota `GET /baixar/portal-sgdp`

- Exige usuário autenticado (`@login_required`)
- Chama `stream_instalador()` e devolve `Response` com:
  - `Content-Type: application/octet-stream`
  - `Content-Disposition: attachment; filename="..."`
  - `Content-Length` (tamanho do arquivo no GitLab)
- Erros são logados via `logging` e `registrar_log` (traceback completo no servidor)
- Em falha, retorna **JSON** `500` com `{"status":"error","message":"..."}` — sem expor token nem stack trace ao browser

## Frontend

| Peça | Arquivo | Responsabilidade |
|------|---------|------------------|
| Agregador | `sgdp/app/templates/base/template/_modais/_modais.html` | `{% include ... _modal_download ... %}` |
| Modal HTML | `sgdp/app/templates/base/template/_modais/_modal_download/_modal_download.html` | Barra de progresso + botão **Cancelar** |
| Scripts | `sgdp/app/templates/base/template/_modais/_modal_download/_scripts.html` | `modalDownload(titulo, url, opcoes)` — genérico e reutilizável |
| Entrada | `sgdp/app/templates/base/template/_navbar/_navbar.html` | Item no dropdown do usuário (telas grandes) |

O botão na navbar usa `data-download-url` com `url_for('download_portal_page.baixar_portal_sgdp')` e chama `modalDownload` no `onclick`, evitando conflito de aspas entre Jinja e JavaScript.

### API JavaScript `modalDownload`

```javascript
modalDownload(titulo, url, {
  mensagemErro: 'Erro ao baixar o instalador do Portal SGDP.',
  nomeArquivoFallback: 'Portal-SGDP-Setup.exe'
})
```

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `titulo` | string | Título exibido no cabeçalho do modal |
| `url` | string | URL da rota Flask (ex.: `/baixar/portal-sgdp`) |
| `opcoes.mensagemErro` | string | Fallback se a resposta de erro não for JSON |
| `opcoes.nomeArquivoFallback` | string | Nome do arquivo se `Content-Disposition` ausente |

Fluxo resumido:

1. Abre modal com barra indeterminada (**Preparando...**)
2. `fetch(url, { signal })` com streaming via `ReadableStream`
3. Atualiza barra conforme `Content-Length` e bytes recebidos
4. Monta `Blob`, dispara download no browser e fecha o modal após ~1 s

## Cancelamento

O usuário pode interromper o download pelo botão **Cancelar**. Não há endpoint de cancelamento no servidor — o aborto é no browser.

| Mecanismo | Quando |
|-----------|--------|
| `AbortController` + `fetch(..., { signal })` | Interrompe a requisição HTTP |
| `downloadReader.cancel()` | Interrompe leitura do stream após headers |
| `cancelarDownload()` | Chama `abort()`, `reader.cancel()` e fecha o modal |

| Momento | Botão Cancelar | Efeito |
|---------|----------------|--------|
| Preparando / baixando | Habilitado | Aborta fetch, fecha modal, **sem** `modalAviso` |
| Concluído (100%) | Desabilitado | Evita cancelar após sucesso |
| Erro de rede/servidor | — | Modal fecha + `modalAviso` com `message` do servidor (JSON) ou fallback |

Erros de cancelamento voluntário (`AbortError`) são ignorados no `catch` — não devem ser confundidos com falha real.

O modal usa `data-bs-backdrop="static"` e `keyboard=false`: durante o download, a saída controlada é o botão **Cancelar**.

## Troubleshooting

### Erro no browser (sem SSH)

Em falha, `GET /baixar/portal-sgdp` responde `500` com `Content-Type: application/json`. O modal exibe o campo `message`. No DevTools → Network → Response:

```json
{"status": "error", "message": "GITLAB_TOKEN não configurado no servidor."}
```

| Mensagem no modal | Causa provável | Ação |
|-------------------|----------------|------|
| `GITLAB_TOKEN não configurado no servidor.` | Variável ausente no `.env` ou serviço não reiniciado | Adicionar `GITLAB_TOKEN` em `/var/www/portal-sgdp-web/.env` e `systemctl restart portal-sgdp-web` |
| `Nenhum instalador publicado no GitLab.` | Nenhum Generic Package com o nome `portal-sgdp-installer` no projeto | Republicar instalador via script do Portal-SGDP |
| `GitLab recusou o acesso (token inválido ou expirado).` | Token vencido ou incorreto (HTTP 401) | Gerar novo token e atualizar `GITLAB_TOKEN` |
| `GitLab recusou o download (verifique permissões do token no projeto).` | Token sem acesso ao projeto (HTTP 403) | Conferir se o token/usuário é membro do projeto no GitLab |
| `Instalador não encontrado no pacote mais recente do GitLab.` | Arquivo removido ou pacote inexistente (HTTP 404) | Verificar o pacote no GitLab |
| `Falha ao baixar o instalador do GitLab. Contate o suporte.` | Outro erro (timeout, rede) | Ver logs no servidor |

### Logs no servidor

```bash
journalctl -u portal-sgdp-web --since today --no-pager | grep -iE "instalador|gitlab|error|pacote"
tail -100 /var/www/portal-sgdp-web/tmp/.log
```

Logs úteis em `gitlab_utils.py`: pacote e arquivo selecionados, início/fim do download, `Download concluído`.

## Reutilização

O modal `_modal_download` é **genérico**. Qualquer template que inclua `base/template/_modais/_modais.html` (via `template.html`) pode invocar `modalDownload` com outra rota Flask que devolva arquivo em streaming com `Content-Length`.

Hoje o único caller é o item **Baixar App Portal SGDP** na navbar.

## Verificação manual

1. **Sucesso:** login no sgdp web → menu do usuário → **Baixar App Portal SGDP** → barra progride → `.exe` salvo → modal fecha após ~1 s
2. **Cancelar:** iniciar download → **Cancelar** no meio → modal fecha, arquivo não salvo (ou incompleto descartado), sem aviso de erro
3. **Falha:** remover ou invalidar `GITLAB_TOKEN` → tentar baixar → `modalAviso` com mensagem específica (ex.: token não configurado)

## Arquivos de referência

| Repositório | Caminho |
|-------------|---------|
| sgdp | `app/utils/gitlab_utils.py` |
| sgdp | `app/routes/base/download_portal.py` |
| sgdp | `app/config/config.py` |
| sgdp | `app/templates/base/template/_modais/_modal_download/` |
| sgdp | `app/templates/base/template/_modais/_modais.html` |
| sgdp | `app/templates/base/template/_navbar/_navbar.html` |
| Portal-SGDP | `app/utils/gitlab_utils.py` (publica e baixa o Generic Package, usado também pelo `/update`) |
| Portal-SGDP | `app/routes/base/update.py` (fluxo desktop, não este) |
| Portal-SGDP | `app/scripts/sistema_de_acessos/script_gerar_instalador_e_substituir.py` |
