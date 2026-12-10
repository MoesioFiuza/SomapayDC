# Jus BR — análises e painel

Projeto **só de ciência de dados e futuro dashboard**. Lê a capa (`jusbr.processo`) em modo agregado, **trata no Python** e desenha com Plotly. Não é o Unificado, não é a Suite, não grava no banco.

Camadas:

```
SQL (COUNT / GROUP BY / LIMIT)
        ↓
  queries.py          ← poucas linhas
        ↓
  tratar.py           ← rótulos, classe, assunto, datas
        ↓
  viz/                ← Plotly (heatmap, mapa, barras)
        ↓
notebooks/  ou  app/dashboard.py
```

A capa tem centenas de milhares de linhas. **Não** carregue `SELECT *` no pandas. O dashboard vai reutilizar as mesmas funções do notebook.

## Desenvolvimento local (Ciclo 1.5)

`127.0.0.1:5432` nesta estação é o **túnel de produção**. Desenvolvimento usa só `127.0.0.1:55432` (`juris_intelligence_dev`).

```bash
podman start juris-intelligence-postgres-dev
source .venv/bin/activate
unset DATABASE_URL PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD
export APP_ENV=development
python app/dashboard.py
# http://127.0.0.1:8050 — Juris Intelligence, Visão geral
```

`APP_ENV` é obrigatório. A aplicação carrega `.env.development` e **não** carrega `.env`. Credenciais: usuário `juris_dev_reader`, somente leitura.

Guia completo: `docs/ciclo-1.5/operacao.md`.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[notebook,dash,dev]"
```

Notebook: `notebooks/01_capa.ipynb` (também exige `APP_ENV=development`).

## O que este repo não faz

- Não ingest (`POST` corrida/processos/detalhes).
- Não altera `jusbr.processo`.
- Não usa `jusbr.detalhe` / `jusbr.movimento` como base.
- Não mistura EPROC Enel.
- Não commita `.venv`, `.env` nem Excel.

## Dashboard (depois)

`app/dashboard.py` — Dash + Plotly, login próprio, path tipo `/painel` na VPS, JSON/SQL agregado. Não Streamlit Cloud no 5432. Não rotas no Unificado.
