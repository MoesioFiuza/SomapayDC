# Ciclo 1.5 — plano (ainda sem dump)

Auditoria somente leitura na VPS: **2026-12-10**. Dump **não executado**.

Origem identificada: container `repo-db-1`, banco `scraper_unificado`, user `scraper`, PostgreSQL **16.14**.  
`127.0.0.1:5432` nesta máquina **é túnel para produção** (há encaminhamentos SSH ativos). Não é o Postgres local.
