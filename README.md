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
│   ├── services
│   ├── templates
│   ├── utils
├── docs
│   ├── base
│   ├── error
│   ├── home
│   ├── login
│   ├── sistema_de_atualizacao_do_banco
│   ├── sistema_gerenciamento_de_projetos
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
- `docs`: documentação de cada sistema.

## Instalação

1. Clone o repositório
2. Crie um ambiente virtual com o Python na versão 3.12.4.
3. Define as variáveis de ambiente no arquivo `.env`.

```bash
SECRET_KEY=
DEBUG=
DATABASE_URI=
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