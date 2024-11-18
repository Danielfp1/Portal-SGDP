# Sistemas de automações

## Descrição

Sistemas para automação de tarefas de rotina.

## Estrutura do projeto

### Árvore de diretórios

```
├── app
│   ├── config
│   ├── models
│   ├── routes
│   ├──├── portal
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── scripts
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── services
│   ├──├── login
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── templates
│   ├──├── base
│   ├──├── error
│   ├──├── home
│   ├──├── login
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── utils
├── docs
│   ├── sistema_x
│   ├── sistema_y
main.py
```

### Descrição dos diretórios

- `main.py`: ponto de entrada da aplicação.
- `app`: diretório principal da aplicação.
  - `config`: configurações no geral.
  - `models`: modelos do banco de dados.
  - `routes`: rotas da aplicação.
  - `services`: lógica de negócio.
  - `utils`: funções utilitárias gerais que não são específicas o suficiente para serem um serviço.
  - `templates`: templates HTML. Os componentes de cada página possuem o nome iniciando com `_`.
  - `scripts`: scripts relacionados a um sistema que não são parte da aplicação principal.
- `docs`: documentação de cada sistema.

## Instalação

1. Clone o repositório
2. Crie um ambiente virtual com o Python na versão 3.12.4.
3. Define as variáveis de ambiente no arquivo `.env`.

```bash
WEBVIEW=
DEBUG=
SECRET_KEY=
DATABASE_URI=
GEVENT_SUPPORT=True
```

4. Instale as dependências

```bash
pip install -r requirements.txt
```

4. Inicie o servidor

```bash
python main.py
```

## Instalação pelo auto-py-to-exe

### Gerando executável

1. Instale o `auto-py-to-exe` com `pip install auto-py-to-exe` e execute com `auto-py-to-exe` no terminal.
2. Selecione as opções `One Directory`, `Window Based`.
3. Selecione o ícone em `app/template/base/favicon.ico`.
4. Selecione os arquivos `tmp` (folder) e `.key` (file).
5. Em Advanced habilite `--clean` e `--optimize=1`.

### Gerando instalador

1. Instale o programa `Inno Setup`.
2. Gere um novo script pelo assistente.
3. Desabilite a permissão do usuário de mudar o diretório de instalação para evitar problemas de permissão.
4. Adicione o executável gerado pelo `auto-py-to-exe` e a pasta `_internal`.
5. Configure a instalação apenas para o usuário atual para evitar problemas de permissão.
6. Mude a lingua para português.
7. Altere o local de saída do instalador.
8. Altere a flag `unchecked` em ``Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkablealone` do ícone Desktop para `checkablealone`.
8. No script, altere a localização dos arquivos de `DestDir: "{app}"` para `DestDir: "{app}\_internal"`.
9. Compile o script.