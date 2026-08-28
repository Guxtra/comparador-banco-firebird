# 🔍 Comparador de Estrutura de Bancos Firebird

Ferramenta que comparei estrutura de dois bancos Firebird 2.5 para descobrir exatamente o que se perdeu depois de uma atualização de versão que deu errado.

## O problema que me fez criar isso

Numa atualização de banco (de uma versão mais antiga para outra mais recente do sistema), o processo corrompeu parcialmente o banco: algumas tabelas, índices e outras estruturas simplesmente sumiram. Eu tinha em mãos um backup do banco completo (antes do problema) e o banco quebrado (depois). Precisava descobrir, com precisão, o que exatamente estava faltando — sem depender de comparar visualmente centenas de tabelas.

Em vez de fazer isso na mão, escrevi esse comparador em Python: ele conecta nos dois bancos, lê a estrutura de cada um (tabelas, campos, índices, procedures, triggers e generators) e gera um relatório apontando as diferenças.

## O que ele faz

- Conecta diretamente em dois bancos Firebird (sem precisar abrir `isql` no terminal)
- Compara tabelas, campos, índices, stored procedures, triggers e generators/sequences
- Aponta o que existe no banco de referência e está faltando no outro
- Mostra o resultado numa interface simples, com barra de progresso
- Permite exportar o relatório em `.txt`
- Também pode ser empacotado como `.exe` para rodar sem precisar de Python instalado

## Como funciona (por baixo dos panos)

O script usa a lib [`fdb`](https://pypi.org/project/fdb/), driver Python nativo para Firebird, para consultar diretamente as tabelas de sistema do banco (`RDB$RELATIONS`, `RDB$RELATION_FIELDS`, `RDB$INDICES`, etc.). Isso monta um "retrato" da estrutura de cada banco em memória, que depois é comparado com operações de conjunto para achar o que está faltando.

A interface é feita em `tkinter` (nativo do Python, sem dependência extra), rodando a extração em uma thread separada para não travar a janela durante a leitura de bancos grandes.

## Tecnologias

- Python 3
- [fdb](https://pypi.org/project/fdb/) — driver Firebird para Python
- tkinter — interface gráfica
- PyInstaller — geração do executável

## Como rodar

```bash
pip install fdb
python comparador_firebird.py
```

Você vai precisar da `fbclient.dll` (32 ou 64-bit, conforme seu Python e Firebird) acessível no PATH do Windows ou na mesma pasta do script. Ela vem com qualquer instalação do Firebird e é redistribuível pela própria licença do projeto — não incluí ela aqui no repositório para manter o repo leve; baixe direto do [site oficial do Firebird](https://firebirdsql.org/).

## Gerando o executável (.exe)

```bash
pyinstaller --onefile --windowed --add-binary "fbclient.dll;." --collect-all fdb comparador_firebird.py
```

O executável final fica em `dist/comparador_firebird.exe`.

## Segurança e boas práticas

- O programa **não salva nem transmite** usuário/senha em nenhum lugar — eles ficam só em memória durante a execução, digitados a cada uso.
- `SYSDBA` / `masterkey` que aparecem pré-preenchidos são o usuário e senha **padrão de fábrica** do Firebird (documentados publicamente pelo próprio projeto), só para agilizar testes locais — troque para as credenciais reais do seu ambiente.
- Este repositório **não contém nenhum arquivo `.fdb`/`.gdb`** (banco de dados real) nem dados de clientes. O `.gitignore` já bloqueia esses arquivos por padrão, para evitar que sejam enviados sem querer.
- Se for usar em produção, considere não deixar usuário/senha padrão sequer sugeridos no código.

## Por que esse projeto

Foi minha primeira vez lidando com diagnóstico de corrupção de banco de dados em ambiente real de trabalho, e resolvi documentar e organizar o que aprendi na forma de uma ferramenta reutilizável — tanto para estudar Python e SQL na prática quanto para ter algo concreto de mostrar.

## Autor

Gustavo — [github.com/Guxtra](https://github.com/Guxtra)

---

# 🔍 Firebird Database Structure Comparator

*(English version)*

A tool I built to compare the structure of two Firebird 2.5 databases and pinpoint exactly what was lost after a failed version upgrade.

## The problem that led to this

During a database version upgrade, the process partially corrupted the database: some tables, indexes, and other structures simply disappeared. I had a full backup of the database (before the issue) and the broken one (after). I needed to find out, precisely, what was missing — without manually eyeballing hundreds of tables.

Instead of doing that by hand, I wrote this comparator in Python: it connects to both databases, reads the structure of each (tables, fields, indexes, stored procedures, triggers, and generators), and generates a report pointing out the differences.

## What it does

- Connects directly to two Firebird databases (no need to open `isql` manually)
- Compares tables, fields, indexes, stored procedures, triggers, and generators/sequences
- Flags what exists in the reference database and is missing in the other
- Shows results in a simple interface with a progress bar
- Lets you export the report as `.txt`
- Can also be packaged as a standalone `.exe`, no Python installation required

## How it works under the hood

The script uses [`fdb`](https://pypi.org/project/fdb/), a native Python driver for Firebird, to query the database's system tables directly (`RDB$RELATIONS`, `RDB$RELATION_FIELDS`, `RDB$INDICES`, etc.). This builds an in-memory "snapshot" of each database's structure, which is then compared using set operations to find what's missing.

The interface is built with `tkinter` (built into Python, no extra dependency), running the extraction on a separate thread so the window doesn't freeze while reading large databases.

## Tech stack

- Python 3
- [fdb](https://pypi.org/project/fdb/) — Firebird driver for Python
- tkinter — GUI
- PyInstaller — executable packaging

## Running it

```bash
pip install fdb
python comparador_firebird.py
```

You'll need `fbclient.dll` (32 or 64-bit, matching your Python and Firebird) available on your Windows PATH or in the same folder as the script. It ships with any Firebird installation and is redistributable under Firebird's own license — it's not included in this repo to keep it lightweight; grab it from the [official Firebird site](https://firebirdsql.org/).

## Building the executable

```bash
pyinstaller --onefile --windowed --add-binary "fbclient.dll;." --collect-all fdb comparador_firebird.py
```

The final executable will be at `dist/comparador_firebird.exe`.

## Security notes

- The app **never stores or transmits** username/password anywhere — they only live in memory during runtime, entered fresh each session.
- The pre-filled `SYSDBA` / `masterkey` values are Firebird's **publicly documented default** credentials, just to speed up local testing — swap them for your real environment's credentials.
- This repository **contains no `.fdb`/`.gdb` files** (actual databases) or client data. The `.gitignore` already blocks these files by default to prevent accidental uploads.
- If used in production, consider removing the default credential suggestions from the code entirely.

## Why this project

This was my first time diagnosing real database corruption in a work environment, and I decided to document and turn what I learned into a reusable tool — both to practice Python and SQL hands-on, and to have something concrete to show.

## Author

Gustavo — [github.com/Guxtra](https://github.com/Guxtra)
