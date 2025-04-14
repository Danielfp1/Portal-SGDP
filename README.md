# Sistemas de automações

## Descrição

Sistemas para automação de tarefas de rotina.

## Estrutura do projeto

### Árvore de diretórios

```
├── app
│   ├── config
│   ├── routes
│   ├──├── base
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── services
│   ├──├── base
│   ├──├── sistema_x
│   ├──├── sistema_y
│   ├── templates
│   ├──├── base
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
  - `routes`: rotas da aplicação para validar e redirecionar as requisições.
  - `services`: lógica e interações com o banco.
  - `utils`: funções utilitárias gerais que não são específicas o suficiente para serem um serviço.
  - `templates`: templates HTML. Os componentes de cada página possuem o nome iniciando com `_`.

## Instalação do projeto pelo Python

1. Clone o repositório.
2. Crie um ambiente virtual com o Python na versão 3.12.4.

```bash
python -m venv venv
venv/Scripts/activate
```

ou

```bash
py -3.12 -m venv venv
venv/Scripts/activate
```

3. Define as variáveis de ambiente no arquivo `.env`, preenchendo os valores vazios e substituindo `user` e `password` pelo usuário e senha do banco de dados.

```bash
# Configurações de desenvolvimento
API_BASE_URL=https://sgdp.educacao.go.gov.br
ATUALIZACAO_AUTOMATICA=True
HABILITAR_WEBVIEW=True
MOSTRAR_SISTEMAS_EM_DESENVOLVIMENTO=False
DEBUG=False

# Não alterar as configurações abaixo
SECRET_KEY=
GEVENT_SUPPORT=True
USUARIO_SEI_SUPERINTENDENTE_SGDP=
SENHA_SEI_SUPERINTENDENTE_SGDP=
USUARIO_RHNET_SUPERINTENDENTE_SGDP=
SENHA_RHNET_SUPERINTENDENTE_SGDP=
USUARIO_SEI_GERENTE_GEFOP=
SENHA_SEI_GERENTE_GEFOP=
EMAIL_PSS=
EMAIL_PSS_KEY=
ACESSO_WORDPRESS_EDUCACAO=
SENHA_WORDPRESS_EDUCACAO=
USUARIO_PORTAL_SGDP_DESENVOLVEDOR=
SENHA_PORTAL_SGDP_DESENVOLVEDOR=
```

Obs: A SECRET_KEY pode ser gerada com:

```bash
import os
os.urandom(12).hex()
```

4. Instale as dependências

```bash
pip install -r requirements.txt
```

4. Inicie o servidor

```bash
python main.py
```

## Instalação do Executável

1. Setar as variáveis de ambiente `DEBUG` e `HABILITAR_WEBVIEW` corretamente para o ambiente de produção e iniciar a aplicação para atualizar as chaves de `.key`.
2. Execute o comando abaixo para gerar o executável em `dist`.

```bash
pyinstaller --noconfirm --onedir --windowed `
    --icon "app/templates/base/template/favicon.ico" `
    --clean --optimize=1 `
    --add-data "app;app" `
    --add-data ".key;." `
    "main.py"
```

3. Pelo programa `Inno Setup`, execute o script `installer.iss` para gerar o instalador em `Output`.

4. Substitua os instaladores antigos em `Z:\SUPGDP\SISTEMA_SGDP\Enzo\PORTAL\Portal-SGDP-Setup.exe` e `Z:\SUPGDP\PSS_REGIONAIS\SISTEMA\PORTAL\Portal-SGDP-Setup.exe`.