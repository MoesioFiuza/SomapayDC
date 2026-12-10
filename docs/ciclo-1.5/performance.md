# Baseline local (Ciclo 1.5)

Medição: estação, PostgreSQL Podman `postgres:16.14-alpine`, bind `127.0.0.1:55432`, usuário `juris_dev_reader`. Sem índices novos e sem cache de aplicação.

Conexão (primeira): **0,052 s**. `db_config().port` = **55432**. `inet_server_port()` dentro do container continua **5432** (porta interna); isso não é o túnel do host.

Referência remota (Ciclo 1, túnel): soma sequencial do callback ≈ **31,2 s**.

## Callback da dashboard (3 execuções)

| Consulta | Primeira (s) | Mediana (s) | Mín (s) | Máx (s) |
|---|---:|---:|---:|---:|
| qualidade | 4,065 | 4,107 | 4,065 | 4,123 |
| assuntos (top 30) | 0,093 | 0,093 | 0,092 | 0,093 |
| bancos | 2,265 | 2,265 | 2,264 | 2,280 |
| mapa_uf | 0,135 | 0,135 | 0,132 | 0,135 |
| heatmap_banco_uf | 0,134 | 0,136 | 0,134 | 0,139 |
| ajuizamento | 0,129 | 0,129 | 0,128 | 0,129 |
| **Soma das medianas** | | **6,864** | | |

Não houve aquecimento relevante: primeira e mediana quase iguais.

## Demais consultas (2 execuções)

| Consulta | Mediana (s) |
|---|---:|
| qualidade (filtro consignado) | 1,428 |
| auditoria_consignado | 0,554 |
| qualidade_campos | 0,698 |
| divergencias_cnj | 1,423 |
| multiplicidade | 0,762 |
| cobertura_coleta | 0,270 |

Comparação com o túnel: o callback local ficou em ~**7 s** contra ~**31 s**. A diferença é de rede/túnel, não de índice novo.
