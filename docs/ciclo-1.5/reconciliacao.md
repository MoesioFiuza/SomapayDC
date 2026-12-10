# Reconciliação no PostgreSQL local

Snapshot: dump `jusbr_instituicao_processo_20261210T0019Z.dump`. Sem acesso a produção nesta conferência.

| Métrica | Referência Ciclo 1 | Local |
|---|---:|---:|
| Ocorrências | 816.574 | 816.574 |
| CNJs únicos | 794.343 | 794.343 |
| Compartilhados | 19.094 | 19.094 |
| Exclusivos | 775.249 | 775.249 |
| Ocorrências adicionais | 22.231 | 22.231 |
| Consignado por ocorrência | 148.833 | 148.833 |
| Consignado por CNJ | 144.368 | 144.368 |
| Instituições cadastradas | 8 | 8 |
| Instituições com dados | 7 | 7 |

Invariantes: `erros_totais() == []`. Auditoria ILIKE/TPU: 148.833 = 148.833, diferenças 0.

Multiplicidade de instituições por CNJ: 1→775.249; 2→16.472; 3→2.188; 4→357; 5→73; 6→4.

Divergências em CNJs compartilhados (totais, sem listar números): assunto 4, classe 2, órgão 2, ajuizamento 1, último movimento 223.
