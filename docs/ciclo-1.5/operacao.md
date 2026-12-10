# Operação do PostgreSQL local (Ciclo 1.5)

Fluxo permitido: **produção → dump → ambiente local novo**. Não há sincronização inversa.

O túnel `127.0.0.1:5432` continua apontando para produção. Desenvolvimento usa **somente** `127.0.0.1:55432`.

## Identificar o ambiente

```bash
echo "$APP_ENV"
# deve ser: development
```

A aplicação recusa `APP_ENV` ausente, porta `5432`, banco `scraper_unificado` e usuário `scraper` quando `APP_ENV=development`.

## Iniciar o PostgreSQL local

```bash
podman start juris-intelligence-postgres-dev
podman exec juris-intelligence-postgres-dev pg_isready -h /var/run/postgresql -U juris_dev_restore
```

## Parar o container sem remover dados

```bash
podman stop juris-intelligence-postgres-dev
```

Não use `podman rm -v`, `podman volume rm`, `podman compose down -v` nem prune de volumes.

## Estado do container

```bash
podman ps -a --filter name=juris-intelligence-postgres-dev
podman volume inspect juris-intelligence-pgdata-dev
ss -ltn | grep 55432
```

A publicação deve ser `127.0.0.1:55432`.

## Dashboard em desenvolvimento

```bash
cd "/home/Thomaschf/Área de trabalho/Analises Clientes"
source .venv/bin/activate
unset DATABASE_URL PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD
export APP_ENV=development
python app/dashboard.py
```

Abre em `http://127.0.0.1:8050`. A senha está só em `.env.development` (modo `600`), fora do Git.

O Flask não deve carregar `.env` (túnel). `FLASK_SKIP_DOTENV=1` é definido pela configuração.

## Testes

```bash
unset DATABASE_URL PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD
export APP_ENV=development
pytest
```

Os testes de integração pulam se o container local estiver parado. Não há tentativa de produção.

## Verificar a conexão (sem imprimir senha)

```bash
unset DATABASE_URL PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD
export APP_ENV=development
python -c "from jusbr_analises.db import ler_sql; print(ler_sql('SELECT current_database() AS db, inet_server_port() AS porta'))"
```

Esperado: banco `juris_intelligence_dev`. Porta TCP da sessão da aplicação: `55432`.

## Preservar o dump

Arquivo original (não sobrescrever):

`~/Backups/juris-intelligence/dumps/jusbr_instituicao_processo_20261210T0019Z.dump`

## Atualizar a cópia no futuro

1. Autorização nova para dump em produção.
2. Novo arquivo com timestamp (nunca sobrescrever o dump anterior).
3. Validar tamanho e SHA-256.
4. Autorização nova para restaurar.
5. Preferir **novo** volume/container se a restauração anterior já existir — não `pg_restore --clean`, não `DROP`.

## Evitar produção por engano

- Não use `127.0.0.1:5432` neste projeto.
- Não carregue `.env` (túnel).
- Use `APP_ENV=development` e `.env.development`.
- A dashboard usa o usuário `juris_dev_reader` (somente leitura).
