# Trabalho - Tech Cursos

A proposta do projeto é com base no protótipo mobile do app Tech Cursos, desenvolvido no Figma, criar a versão para Desktop (Windows e Linux) do Tech Cursos com adaptações e melhorias conforme necessário.

# Integrantes

Lidia Cruz de Araújo e Paulo Ricardo Rodrigues Silva

# Proposta do projeto

O **Tech Cursos** é uma aplicação desktop desenvolvido para atuar como uma plataforma para hospedagem e venda de cursos de informática online.

# Tecnologias utilizadas

| Linguagem de Programação | Python (v3.14) |
| --- | --- |
| Framework/biblioteca de Interface | PySlide6 |
| Arquiterura | MVC |
| Banco de Dados | Supabase (PostgreSQL, autenticação e armazenamento de imagens) |
| Armazenamento (vídeos) | YouTube (não listados) |
| Versionamento | Git + Github |
| Ambiente | venv |

# Estrutura

## Estrutura de Pastas

```markdown
techcursos/
│
├── main.py
│
├── config/
│   └── database.py
│
├── models/
│   ├── user.py
│   ├── course.py
│   ├── class.py
│   └── registry.py
│
├── repositories/
│   ├── user_repository.py
│   ├── course_repository.py
│   └── registry_repository.py
│
├── services/
│   ├── user_service.py
│   ├── course_service.py
│   └── registry_service.py
│
├── controllers/
│   ├── login_controller.py
│   ├── course_controller.py
│   └── student_controller.py
│
├── views/
│   ├── login/
│   ├── home/
│   ├── courses/
│   └── student/
│
├── resources/
│   ├── icons/
│   └── styles/
│
├── requirements.txt
├── README.md
└── .gitignore
```

## Estruturação do Banco de Dados

### Tabelas

- usuario
    
    
    | Campo | Tipo | Observação |
    | --- | --- | --- |
    | id_usuario | INT | PK |
    | nome | VARCHAR(100) | Nome |
    | email | VARCHAR(150) | Único |
    | senha | VARCHAR(255) | Senha armazenada com hash |
    | tipo | VARCHAR(20) | Aluno ou Admin |
    | data_cadastro | TIMESTAMP | Data do cadastro |
- categoria
    
    
    | Campo | Tipo |
    | --- | --- |
    | id_categoria | INT |
    | nome | VARCHAR(80) |
    | descricao | TEXT |
- curso
    
    
    | Campo | Tipo | Observação |
    | --- | --- | --- |
    | id_curso | INT | PK |
    | id_categoria | INT | FK |
    | nome | VARCHAR(150) | Nome do curso |
    | descricao | TEXT | Descrição |
    | carga_horaria | INT | Horas |
    | nivel | VARCHAR(30) | Básico/Intermediário/Avançado |
    | preco | DECIMAL(10,2) | Valor |
    | ativo | BOOLEAN | Disponível ou não |
- aula
    
    
    | Campo | Tipo |
    | --- | --- |
    | id_aula | INT PK |
    | id_curso | INT FK |
    | titulo | VARCHAR(150) |
    | descricao | TEXT |
    | ordem | INT |
    | duracao_minutos | INT |
- matricula
    
    
    | Campo | Tipo |
    | --- | --- |
    | id_matricula | INT PK |
    | id_usuario | INT FK |
    | id_curso | INT FK |
    | data_matricula | TIMESTAMP |
    | status | VARCHAR(20) |
- progresso
    
    
    | Campo | Tipo |
    | --- | --- |
    | id_progresso | INT PK |
    | id_matricula | INT FK |
    | id_aula | INT FK |
    | concluida | BOOLEAN |
    | data_conclusao | TIMESTAMP |

### Relacionamentos

```
USUARIO 1 ─── N MATRICULA
CURSO   1 ─── N MATRICULA

CATEGORIA 1 ─── N CURSO

CURSO 1 ─── N AULA

MATRICULA 1 ─── N PROGRESSO
AULA       1 ─── N PROGRESSO
```

# Features

## Sessão do usuário

Após o login, a aplicação guarda somente o refresh token no cofre nativo do
sistema (Gerenciador de Credenciais do Windows ou Secret Service/KWallet no
Linux). Ao iniciar, a sessão é renovada e validada pelo Supabase antes de abrir
a área autenticada. Se um cofre seguro não estiver disponível, a aplicação não
salva credenciais em arquivo nem mantém uma sessão sem validação.

O token de acesso do Supabase expira conforme a configuração do projeto
(normalmente após 1 hora) e é renovado automaticamente enquanto a aplicação
está aberta. A sessão persistente não tem um prazo fixo definido pelo código:
ela pode ser encerrada pelo usuário, revogada ou limitada pelas políticas de
sessão configuradas no Supabase.

## Gerar instaladores

Os instaladores x86_64 são gerados em runners nativos por meio do workflow
`.github/workflows/build-installers.yml`, manualmente ou ao enviar uma tag
como `v1.0.0`; os arquivos gerados ficam nos artefatos da execução do GitHub
Actions. Para gerar manualmente, configure `SUPABASE_URL` e
`SUPABASE_PUBLISHABLE_KEY` no ambiente, instale as dependências de
`requirements-build.txt`, execute `python packaging/write_public_config.py` e
depois o PyInstaller com `packaging/tech-cursos.spec`. A pasta `resources` é
incluída no aplicativo; o arquivo `.env` e outros segredos não são empacotados.

Antes de executar o workflow, cadastre `SUPABASE_URL` e
`SUPABASE_PUBLISHABLE_KEY` em **Settings > Secrets and variables > Actions >
Variables** no GitHub. A chave `sb_publishable_` é pública e é incluída no
aplicativo para que o usuário não precise criar um `.env`. O workflow falha se
essas variáveis não estiverem configuradas ou se a chave não tiver o prefixo
esperado. Nunca use `sb_secret_` ou `service_role` no aplicativo cliente.

No Windows, compile `packaging/windows/tech-cursos.iss` com o Inno Setup 6,
passando a versão, por exemplo, `iscc /DAppVersion=1.0.0 packaging\windows\tech-cursos.iss` (crie antes a pasta `artifacts` se ainda
não existir). O instalador usa
`C:\Program Files\Tech Cursos` como destino inicial e apresenta a página para
o usuário escolher outro diretório. A instalação requer permissão de
administrador.

No Linux, em um runner Ubuntu 22.04 x86_64, execute
`APP_VERSION=1.0.0 bash packaging/linux/build-deb.sh` para criar o `.deb`.
Os pacotes Linux requerem glibc 2.35 ou superior (por exemplo, Ubuntu 22.04
ou posterior).
O pacote Debian instala os arquivos em `/opt/tech-cursos` e cria o lançador em
`/usr/bin/tech-cursos`; o gerenciador de pacotes administra esses caminhos.

Para configurar o Supabase em uma instalação, defina `SUPABASE_URL` e
`SUPABASE_PUBLISHABLE_KEY` no ambiente ou em um `.env` de desenvolvimento. Na
execução a partir do código-fonte, o app continua lendo o `.env` da raiz do
projeto; os instaladores já levam a configuração publicável criada pelo
workflow. Um `.env` do usuário, se existir, pode substituir essa configuração.
Para manter compatibilidade com o `.env` local existente, o app também aceita
`SUPABASE_KEY` se `SUPABASE_PUBLISHABLE_KEY` não estiver definido.
Use somente uma chave `sb_publishable_` no aplicativo cliente; nunca distribua
uma chave `sb_secret_` ou `service_role`. O conteúdo esperado do arquivo é:

```
SUPABASE_URL=https://seu-projeto.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_sua-chave-publica
```

# Tarefas

- [x]  Criar documentação e planejamento iniciais.
- [x]  Criar repositório.
- [x]  Criar estrutura base de pastas.
- [x]  Criar venv e instalar bibliotecas necessárias.
- [x]  Fazer primeiro commit.
- [x]  Criar canal no YouTube para hospedagem dos vídeos não listados.
- [x]  Criar e configurar projeto no Supabase.
- [x]  Criar todos os vídeos dos 4 cursos.
    - [x]  Gerar os vídeos do curso Dominando o Uso de IA.
    - [x]  Gerar os vídeos do curso Desmistificando Estrutura de Dados.
    - [x]  Gerar os vídeos do curso Programação com Python.
    - [x]  Gerar os vídeos do curso Produtividade digital.
- [x]  Fazer upload dos vídeos para o Youtube e atualização dos links de acesso no banco de dados.

## Opcionais

- [x]  Criar instalador da aplicação para Windows e Linux.