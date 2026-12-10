# Ciclo 4 — Inteligência bancária e geográfica

O Ciclo 5 **não** foi iniciado.

Ambiente: `APP_ENV=development`, `127.0.0.1:55432`, `juris_intelligence_dev`, `juris_dev_reader`.

## Correções do Ciclo 3

- Participação dos assuntos: denominador = total de assuntos do recorte (`SUM(COUNT(*)) OVER()`), não a soma das barras visíveis.
- Instituições: `com registros no recorte`, `fora do recorte` e `sem coleta conhecida` (Banrisul).
- Overlay global de “Atualizando…” removido; cada painel usa `dcc.Loading`.
- Overflow horizontal: `overflow-x: hidden` no main.
- Aviso do gráfico temporal com margem inferior maior.
- Textos metodológicos enxutos na área principal; detalhes nos `title`/contratos.
- Mapa com recorte geográfico mais apertado e altura maior.

## Funcionalidades

- Navegação: Visão geral, Instituições, Geografia. Demais itens continuam “em breve”.
- Filtros globais persistentes entre módulos.
- Consultas pesadas só na página visível (`store-pagina`).
- Instituições: panorama (tabela + CR3/CR5/HHI), perfil, comparador 2–4, IEP (heatmap, dispersão, tabela).
- Geografia: mapa com modos (volume, participação, consignado, proporção, QL), ranking, perfil de uma UF, comparação de UFs, heatmap instituição×UF (volume, % instituição, % UF, QL).

## Arquitetura

- SQL em `queries.py`; índices em `indices.py`; fachada `CapaAnalise`; layouts por módulo; `dcc.Store` de filtros e de página.
- Páginas montadas no DOM e ocultas; SQL com `PreventUpdate` fora da página ativa.

## Metodologia e universos

- **HHI:** soma dos quadrados das participações de **vínculos** × 10.000. Não é classificação de mercado.
- **IEP:** `(N_ba/N_b)/(N_a/N)`. Universo omite instituição, assunto e consignado; preserva ramo, período e UF. IEP=1 é proporcionalidade. Volumes < 30 sinalizados. Sem teste de significância.
- **QL:** `(N_bu/N_b_geo)/(N_u/N_geo)` só com UF válida. Universo omite instituição e UF; preserva assunto, ramo, período e consignado.
- Exclusivos/compartilhados: multiplicidade de instituição no recorte atual.
- Sem taxas por habitante, sem polo processual, sem risco jurídico.

## Arquivos

- Novos: `indices.py`, `layouts/instituicoes.py`, `layouts/geografia.py`, `components/tabela.py`, `docs/ciclo-4/`.
- Alterados: `queries.py`, `analises.py`, `metricas.py`, `concentracao.py`, `viz/figuras.py`, `viz/tema.py`, `overview.py`, `dashboard.py`, `app_shell.py`, `sidebar.py`, `ranking.py`, CSS.

## Limitações

- Comparador de assuntos usa o recorte conjunto, não um heatmap lado a lado de todos os pares.
- Escala log do mapa geográfico ainda não reprocessa o z (botões presentes; volume linear é o padrão).
- Sem previsões, anomalias ou motor de insights (Ciclo 5).
- Sem testes automatizados e sem Git neste ciclo.
