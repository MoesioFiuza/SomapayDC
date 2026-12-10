# Juris Intelligence — interface

Dash + Plotly. Nome do produto em `app/identity.py`.

```bash
podman start juris-intelligence-postgres-dev
unset DATABASE_URL PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD
export APP_ENV=development
python app/dashboard.py
```

Abre em `http://127.0.0.1:8050`. Usa `127.0.0.1:55432` (`juris_dev_reader`). Não carregue `.env` do túnel.
