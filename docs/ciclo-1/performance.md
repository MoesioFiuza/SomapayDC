# Baseline de performance (Ciclo 1)

Medição: **2026-12-10 00:07 UTC**, túnel `127.0.0.1:5432` → VPS. Ping 3,2 s (túnel).

Consulta `qualidade` (vários subselects) **14,6 s**; reescrita `tot`+`mult` com `COUNT(DISTINCT)` **18,8 s** (2026-12-10 00:10 UTC). Sem índice novo neste ciclo. Demais tempos do callback: medição 00:07 UTC.

| Consulta do callback | Tempo (s) | Linhas devolvidas |
|---|---|---|
| qualidade (totais) | 14,643 | 1 |
| assuntos (top 30) | 1,426 | 30 |
| bancos | 9,576 | 8 |
| mapa_uf | 1,786 | 27 |
| heatmap_banco_uf | 1,573 | 7×27 |
| ajuizamento | 2,157 | 206 |
| **Soma sequencial** | **~31,2** | — |

Investigações (não estão no callback): consignado 3,9 s; divergências 6,9 s; qualidade_campos 3,6 s; multiplicidade 3,2 s.

Gargalos: `qualidade` e `por_banco` (COUNT + DISTINCT). Sem `CREATE INDEX` neste ciclo.

Nenhum SELECT da capa inteira; maior payload do callback é a série anual (206 linhas).
