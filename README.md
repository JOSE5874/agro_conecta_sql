# 🌱 Agro Conecta

> Conectando a agricultura familiar às oportunidades da alimentação escolar.

O **Agro Conecta** é um sistema web que conecta agricultores familiares às prefeituras. Ele organiza o cadastro de agricultores (individuais, associações e cooperativas), produtos, prefeituras, escolas e editais públicos de aquisição de alimentos, e indica quais agricultores conseguem atender a cada edital.

---

## Sumário

1. [Funcionalidades](#1-funcionalidades)
2. [Tecnologias](#2-tecnologias)
3. [Pré-requisitos](#3-pré-requisitos)
4. [Como executar o sistema](#4-como-executar-o-sistema)
5. [Como acessar](#5-como-acessar)
6. [Banco de dados](#6-banco-de-dados)
7. [Motor de compatibilidade](#7-motor-de-compatibilidade)
8. [Estrutura do projeto](#8-estrutura-do-projeto)
9. [Problemas comuns](#9-problemas-comuns)
10. [Módulos e equipe](#10-módulos-e-equipe)

---

## 1. Funcionalidades

- **Área do Administrador:** gerencia agricultores, produtos, prefeituras, escolas e editais.
- **Área do Agricultor:** o agricultor escolhe o próprio nome na lista e acessa:
  - painel com resumo do cadastro;
  - edição dos próprios dados;
  - cadastro dos seus produtos (quantidade e preço por kg);
  - editais abertos e sua compatibilidade com cada um.
- **Compatibilidade:** compara o que o agricultor produz com o que o edital pede.

---

## 2. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python | Linguagem da aplicação |
| Flask | Framework web |
| MySQL 8 | Banco de dados relacional |
| mysql-connector-python | Conexão entre Python e MySQL |
| Jinja2 + HTML + CSS | Páginas e estilos |

---

## 3. Pré-requisitos

Antes de começar, instale:

- **Python 3.10 ou superior** (o projeto foi desenvolvido com Python 3.14) → https://www.python.org/downloads/
- **MySQL Server 8.0 ou superior** → https://dev.mysql.com/downloads/
  (a versão 8.0.16+ é necessária para as restrições `CHECK` do banco funcionarem)
- **Git** → https://git-scm.com/

Confirme as instalações:

```bash
python --version
mysql --version
git --version
```

> No Linux/macOS, use `python3` no lugar de `python`.

---

## 4. Como executar o sistema

### Passo 1 — Clonar o repositório

```bash
git clone https://github.com/Myoui-sys/agro_conecta_sql.git
cd agro_conecta_sql
```

### Passo 2 — Criar e ativar o ambiente virtual

**Windows (PowerShell ou CMD):**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Quando o ambiente estiver ativo, o terminal mostra `(.venv)` no início da linha.

### Passo 3 — Instalar as dependências

```bash
pip install -r requirements.txt
```

### Passo 4 — Criar o banco de dados

O script `database/agro_conecta_sistema.sql` cria o banco, as tabelas e os dados de demonstração.

> ⚠️ **Atenção:** a primeira linha do script é `DROP DATABASE IF EXISTS agro_conecta_sistema`. Ele **apaga o banco `agro_conecta_sistema` e todos os dados dele** antes de recriar. Não execute em um banco que contenha dados que você quer manter.

**Opção A — Pelo terminal (funciona em qualquer sistema):**

```bash
mysql -u root -p
```

Digite a senha do MySQL e, dentro do cliente, execute:

```sql
SOURCE database/agro_conecta_sistema.sql;
```

Para conferir:

```sql
USE agro_conecta_sistema;
SHOW TABLES;
```

**Opção B — Pelo MySQL Workbench:**

1. Abra o Workbench e conecte-se ao seu servidor.
2. Vá em **File → Open SQL Script** e escolha `database/agro_conecta_sistema.sql`.
3. Clique no ícone do raio ⚡ para executar o script inteiro.

**Opção C — Linux/macOS/CMD com redirecionamento:**

```bash
mysql -u root -p < database/agro_conecta_sistema.sql
```

> No PowerShell o operador `<` não funciona. Use a Opção A ou B.

### Passo 5 — Configurar a conexão com o banco

A conexão é lida do arquivo **`config.py`**, na raiz do projeto:

```python
BANCO = {
    "host": "localhost",
    "user": "root",
    "port": 3306,
    "password": "root",              # ← troque pela senha do SEU MySQL
    "database": "agro_conecta_sistema",
}
```

Ajuste `user`, `password` e `port` conforme a sua instalação do MySQL.

> O arquivo `.env.example` é apenas um modelo dos parâmetros de conexão. Atualmente a aplicação **não lê** o `.env`; os valores usados são os do `config.py`.

### Passo 6 — Iniciar a aplicação

```bash
python app.py
```

Se tudo estiver certo, o terminal mostrará algo como:

```text
 * Running on http://127.0.0.1:5000
```

Abra **http://127.0.0.1:5000** no navegador. Para parar o servidor, use `Ctrl + C`.

---

## 5. Como acessar

| Endereço | O que abre |
|---|---|
| `/` | Página inicial (escolha entre administrador e agricultor) |
| `/administrador` | Área do Administrador |
| `/agricultores/` | Cadastro de agricultores |
| `/produtos/` | Cadastro de produtos dos agricultores |
| `/prefeitura/` | Prefeituras e suas escolas |
| `/editais/` | Cadastro de editais |
| `/editais/<id>/produtos/` | Produtos solicitados por um edital |
| `/compatibilidade/edital/<id>` | Agricultores compatíveis com um edital |
| `/minha-area/` | Área do Agricultor (escolha do nome) |

O sistema **não possui tela de login com senha**: na Área do Agricultor, o agricultor seleciona o próprio nome em uma lista.

### Dados de demonstração

O script do banco já traz dados para testar sem cadastrar nada:

- 6 prefeituras de Pernambuco (Itacuruba, Ingazeira, Calumbi, Solidão, Salgadinho e Limoeiro);
- agricultores individuais e uma cooperativa (por exemplo, **João Silva**, **Maria Santos** e **Cooperativa Raízes do Agreste**);
- 6 produtos (macaxeira, coentro, banana prata, alface, batata-doce e feijão verde);
- editais com produtos vinculados, incluindo um edital de Limoeiro/PE totalmente compatível com o João Silva;
- uma escola vinculada à Prefeitura de Limoeiro.

---

## 6. Banco de dados

Banco: **`agro_conecta_sistema`** (MySQL, `utf8mb4`), com 7 tabelas:

| Tabela | Finalidade |
|---|---|
| `prefeitura` | Prefeituras cadastradas |
| `agricultores` | Agricultores individuais, associações e cooperativas |
| `produtos` | Catálogo de produtos agrícolas (unidade padrão: kg) |
| `editais` | Editais publicados pelas prefeituras |
| `agricultor_produto` | Produtos de cada agricultor, com quantidade e preço por kg |
| `editais_produto` | Produtos pedidos por cada edital, com quantidade e preço máximo por kg |
| `escolas` | Escolas vinculadas às prefeituras |

### Relacionamentos

| Relacionamento | Cardinalidade |
|---|---|
| Prefeitura → Editais | 1:N |
| Prefeitura → Escolas | 1:N |
| Prefeitura → Agricultores | 1:N |
| Agricultores ↔ Produtos (`agricultor_produto`) | N:N |
| Editais ↔ Produtos (`editais_produto`) | N:N |

### Principais regras de negócio

- Uma prefeitura pode publicar vários editais e ter várias escolas.
- Agricultores podem ser **individuais**, **associações** ou **cooperativas**.
- CPF, CAF e CNPJ são únicos quando informados.
- Cadastros não são apagados: agricultores são **inativados** e editais são **cancelados**.
- Cada edital tem data de abertura e de encerramento (o encerramento não pode ser anterior à abertura).
- Cada edital pode exigir ou não o **CAF** do agricultor (`exige_caf`).
- O sistema organiza cadastros e editais, mas **não controla o processo de inscrição** dos agricultores.

---

## 7. Motor de compatibilidade

Para cada par agricultor × edital, o sistema verifica:

1. O agricultor precisa estar **ativo**.
2. O edital precisa estar **aberto** e dentro do prazo.
3. Se o edital exige CAF, o agricultor precisa **ter CAF**.
4. Só contam os produtos **ativos** do agricultor.
5. Para cada produto pedido pelo edital:
   - ✅ **atendido:** o agricultor tem o produto, na quantidade pedida e com preço até o máximo do edital;
   - ⚠️ **quantidade insuficiente;**
   - ⚠️ **preço acima do máximo;**
   - ❌ **faltante:** o agricultor não possui o produto.

Resultado final: **compatível** (atende tudo), **parcial** (atende parte dos produtos) ou **incompatível** (não atende nenhum produto ou não cumpre um requisito).

---

## 8. Estrutura do projeto

```text
agro_conecta_sql/
│
├── app.py                      # Inicia o Flask e registra os módulos
├── config.py                   # Conexão com o MySQL e chave secreta
├── db.py                       # Funções de acesso ao banco
├── requirements.txt            # Dependências Python
├── .env.example                # Modelo de parâmetros de conexão
├── README.md
│
├── database/
│   └── agro_conecta_sistema.sql    # Criação do banco, tabelas e dados iniciais
│
├── modulos/
│   ├── agricultores.py         # Cadastro de agricultores
│   ├── area_agricultor.py      # Área do agricultor
│   ├── prefeitura.py           # Prefeituras e escolas
│   ├── produtos.py             # Cadastro de produtos
│   ├── editais.py              # Cadastro de editais
│   ├── edital_produtos.py      # Produtos solicitados por edital
│   └── compatibilidade.py      # Tela de compatibilidade
│
├── servicos/
│   └── compatibilidade.py      # Motor de compatibilidade
│
├── templates/                  # Páginas HTML (Jinja2)
│   ├── base.html
│   ├── inicio.html
│   ├── administrador/
│   ├── agricultores/
│   ├── area_agricultor/
│   ├── prefeitura/
│   ├── produtos/
│   ├── editais/
│   └── compatibilidade/
│
└── static/
    ├── estilo.css
    └── logo.png
```

---

## 9. Problemas comuns

| Erro | Causa provável | Solução |
|---|---|---|
| `Access denied for user 'root'` | Senha incorreta no `config.py` | Ajuste `password` (e `user`) em `config.py` |
| `Can't connect to MySQL server` | MySQL desligado ou porta errada | Inicie o serviço do MySQL e confira `host` e `port` |
| `Unknown database 'agro_conecta_sistema'` | Script SQL ainda não executado | Execute o Passo 4 |
| `ModuleNotFoundError: No module named 'flask'` | Ambiente virtual desativado ou dependências não instaladas | Ative o `.venv` e rode `pip install -r requirements.txt` |
| `Address already in use` (porta 5000) | Outro programa usa a porta | Feche-o ou altere para `app.run(debug=True, port=5001)` no `app.py` |
| `python` não reconhecido | Python fora do PATH | Reinstale marcando **Add Python to PATH**, ou use `py` (Windows) / `python3` (Linux/macOS) |
| Script SQL apagou meus dados | O script faz `DROP DATABASE` | Faça backup antes e use o script apenas em banco novo |

---

## 10. Módulos e equipe

O projeto foi dividido em quatro módulos, cada um com uma equipe responsável, além do núcleo de coordenação.

### 1 — Módulo Agricultores
*Cadastro de agricultores, associações e cooperativas, e Área do Agricultor.*

- Yuri
- Ewerton
- Augusto
- Danilo

### 2 — Módulo Cadastro de Prefeitura (e Escolas)
*Cadastro de prefeituras e das escolas vinculadas a elas.*

- Lucas
- Paulo
- Narayana

### 3 — Módulo Cadastro de Produtos
*Catálogo de produtos e produtos disponíveis por agricultor.*

- Dhiego
- Eduarda Santana
- Bruno
- Heloisa

### 4 — Módulo Cadastro de Editais
*Cadastro de editais, produtos solicitados e compatibilidade.*

- Cássio
- Ebe
- Adrielly
- Eduarda Lima
- jose francisco
- 
### Núcleo

- Dacyrrôse Melo
- Laura Sofia

---

## Repositório

GitHub: https://github.com/Myoui-sys/agro_conecta_sql

---

**Projeto Integrador — Curso de Programador de Sistemas**
**Senac Pernambuco**

**Agro Conecta — Conectando a agricultura familiar às oportunidades da alimentação escolar.**
