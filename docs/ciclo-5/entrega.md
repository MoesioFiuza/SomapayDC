# Ciclo 5 — Inteligência Temporal

## 1. Resumo executivo

A página **Temporal** está ativa na sidebar. Cinco abas investigam ajuizamento e último movimento da capa local: panorama, crescimento, sazonalidade/anomalias, assunto/região e movimentação. Sem previsões, sem ticket médio e sem Ciclo 6.

Ambiente: `APP_ENV=development`, `127.0.0.1:55432`, banco `juris_intelligence_dev`, usuário `juris_dev_reader`. Data de referência da capa: **2026-12-08** (máximo de ajuizamento válido), não a data do computador isolada.

## 2. Arquitetura

Consultas agregadas em `queries.py` → regras em `temporal.py` → figuras em `viz/temporal.py` → layout/callbacks em `app/layouts/temporal.py`. Filtros globais permanecem na barra; a janela/granularidade/métrica são controles locais. Abas inativas não disparam as consultas pesadas (`PreventUpdate` se `store-pagina` ≠ temporal ou aba ≠ atual). Tema, zoom e média móvel usam a série já agregada.

## 3. Arquivos criados e modificados

Criados:

- `src/jusbr_analises/temporal.py`
- `src/jusbr_analises/viz/temporal.py`
- `app/layouts/temporal.py`
- `docs/ciclo-5/entrega.md` e screenshots

Modificados:

- `src/jusbr_analises/queries.py` (período local + séries temporais + recência)
- `src/jusbr_analises/analises.py`, `metricas.py`
- `app/dashboard.py`, `app_shell.py`, `sidebar.py`, `assets/layout.css`

## 4. Consultas adicionadas

- `referencia_temporal`
- `serie_temporal_total` / `_instituicao` / `_assunto` / `_uf` (mês, trimestre ou ano; `COUNT(*)` e `COUNT(DISTINCT numero_processo)`)
- `recencia_movimento` e `recencia_movimento_assunto` (percentis e faixas)

Ajuizamento válido: ≥ 1990-01-01 e ≤ `CURRENT_DATE`. Movimento futuro, anterior a 1990 ou anterior ao ajuizamento fica de fora das métricas de recência.

## 5. Fórmulas

- Variação % = (atual − anterior) / anterior × 100
- MoM / QoQ: período contra o imediatamente anterior
- YoY: defasagem 12 meses, 4 trimestres ou 1 ano
- YTD: soma de jan–data_ref do ano corrente vs o mesmo intervalo do ano anterior
- CAGR: (v_fim / v_ini)^(1/n) − 1 em anos civis completos com volume ≥ 30
- Média móvel k: média de k meses completos, `min_periods=k`, sem interpolar lacunas
- Anomalia: escore 0,6745 × (x − mediana) / MAD; limiar 3,5

## 6. Denominadores e universos

- **Ocorrências processuais**: linhas instituição+CNJ com ajuizamento válido na interseção filtros globais ∩ janela local
- **Processos únicos**: `COUNT DISTINCT` no mesmo universo; **não** é a soma de únicos por instituição nem por período
- Com uma instituição no filtro global, a UI usa “Processos” (unicidade por CNJ)
- Área empilhada só para ocorrências
- YTD ignora a janela local (usa recorte global) para não cortar o ano anterior
- Recência ignora a janela local de ajuizamento (estado atual dos processos do recorte global)
- Geografia: só UF estadual preenchida

## 7. Períodos incompletos

O mês/trimestre/ano da data de referência é marcado como parcial na série. MoM/YoY dos KPIs preferem o último período **completo**. Dezembro/2026 está em curso.

## 8. Crescimento

Ranking institucional usa YoY na granularidade selecionada. Denominador zero ou período anterior ausente → percentual vazio (`denominador_zero` / `sem_base`). Não há leitura de risco jurídico. Quadrantes: limiar de volume = mediana das instituições com variação calculável; eixo Y = 0%.

## 9. Sazonalidade

Heatmap ano × mês só com **anos civis completos** (< ano da data de referência). Mínimo de 3 anos; senão a UI informa insuficiência. 2026 não entra no padrão. Média por mês do calendário usa esses anos.

## 10. Anomalias

Janela: mesmo mês civil em outros anos se ≥ 4 observações; senão demais meses completos. Mínimo 12 meses completos. MAD = 0: atípico só se x ≠ mediana. Volume < 30 sinalizado. Significado: atípico na capa observada, não fraude.

## 11. Cobertura histórica

Volumes explodem em 2024–2026 (ex.: ~360 mil ajuizamentos em 2026 até 8/dez vs ~190 mil em 2025 até a mesma data). Anos antigos são esparsos; 67 ajuizamentos < 1990 e 51 movimentos futuros foram excluídos. Há viés de coleta — a série não é o estoque judicial brasileiro.

## 12. Viabilidade de previsões

Não implementado. ETS/SARIMA não são recomendados agora: quebra de nível recente, 2026 parcial, cobertura desigual por instituição (Banrisul sem coleta) e ausência de calendário de ingestão. Reavaliar após série estável de anos completos comparáveis.

## 13. Desempenho

Agregações no PostgreSQL. Smoke: série mensal 24 pontos (~5 s com assunto+UF+recência no pior caso da aba). Sem Redis e sem índices novos.

## 14. Validações manuais

- Sem filtros: panorama agregado, YTD 359.921 (2026 até 8/dez) alinhado à contagem anual da capa
- Abas panorama, crescimento, sazonalidade, assunto/região e movimentação inspecionadas no tema escuro
- Controles locais distintos da barra global
- Temporal na sidebar; Processos/Cruzamentos/Qualidade continuam “em breve”

Não foi reexecutada a bateria completa (uma instituição, consignado, UF, tema claro, 4K) após o último ajuste de layout da aba Movimentação — recarregar a página.

## 15. Screenshots

- `docs/ciclo-5/panorama.png`
- `docs/ciclo-5/crescimento.png`
- `docs/ciclo-5/sazonalidade.png`
- `docs/ciclo-5/assunto-regiao.png`
- `docs/ciclo-5/movimento.png`

## 16. Pendências

- Placeholder nativo `filter data...` da DataTable ainda em inglês até o observer JS substituir
- Barra Plotly (zoom) permanece em inglês sem locale Plotly carregado
- Labels longos no heatmap de assunto podem encostar na área da célula
- Chip “Comparar período anterior” adiciona série tracejada da janela equivalente (após recarregar)
- Sem sazonalidade por instituição na mesma aba (usa recorte global de instituição)
- Ticket médio: **não calculado** — a tabela `jusbr.processo` local não tem valor de causa/condenação
- MoM do panorama, antes do recarregar, podia usar dezembro/2026 parcial (−57%); o código passou a preferir o último mês completo

## 17. Banco local

Confirmado: `juris_intelligence_dev`, marcador `development`, host `127.0.0.1`, porta da aplicação `55432`, usuário `juris_dev_reader`.

## 18. Produção

Não houve acesso à VPS, túnel SSH nem porta 5432 do host.

## 19. Git

Nenhuma operação Git neste ciclo.
