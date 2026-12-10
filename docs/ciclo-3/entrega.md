# Ciclo 3 — Dashboard executiva interativa

Autorizado após o Ciclo 2.1. O Ciclo 4 **não** foi iniciado.

Ambiente: `APP_ENV=development`, PostgreSQL local `127.0.0.1:55432`, banco `juris_intelligence_dev`, usuário `juris_dev_reader`. Sem acesso a produção, VPS, Unificado, schema, índices, Redis ou Git.

## Funcionalidades

- Filtros globais centralizados (instituições, UF, assunto, consignado, ramo, ajuizamento), com busca, chips, remoção individual e limpar.
- Cross-filtering: ranking institucional, mapa/UF, assuntos e célula do heatmap atualizam o mesmo recorte.
- Mapa coroplético local (GeoJSON `app/assets/geo/brasil-uf.geojson`, origem/licença em `LICENCA.md`), alternância mapa/ranking, limpar UFs, hover com nome, vínculos e participação no recorte geográfico.
- Ranking executivo (posição, volume, participação no recorte, barra, cor estável, instituições sem registros). Alternância volume/% . Sem “participação de mercado”.
- CR3 e CR5 calculados em Python sobre o ranking do recorte (não hardcoded).
- Indicadores em dois grupos (panorama processual e crédito consignado, com barra de participação). Cobertura geográfica ao lado do mapa.
- Assunto: volume, % no ranking visível, clique, controle 8/12/20.
- Intervalo visual do gráfico temporal separado do filtro global de ajuizamento.
- Heatmap linear/log (só a cor), hover com contagem original, destaque da seleção.
- Carregamento paralelo por painel (`qualidade`, `por_banco`, `banco_uf`, assuntos, ajuizamento). `banco_uf` alimenta mapa, ranking de UF e heatmap.
- Tela cheia por gráfico, skeletons/`dcc.Loading` por componente, overlay “Atualizando o recorte…”.

## Arquitetura dos filtros

Fonte única: `dcc.Store(id="store-filtros")` por sessão/aba do navegador (`app.filtros.VAZIO` / `novo()`).

SQL: `queries.clausula_recorte` → `WHERE` compartilhado. Controles, chips e cliques nos gráficos escrevem no store; os painéis só leem.

Isolamento: o store é por sessão Dash (não é global no servidor).

## Cross-filtering

Cliques fazem toggle no recorte (instituição, UF, assunto, par instituição+UF no heatmap). Chips e “Limpar filtros” desfazem. Pacotes `{geracao, dados}` impedem que uma consulta atrasada substitua um recorte mais novo.

## Metodologia dos indicadores novos

- **CR3 / CR5**: soma dos `k` maiores volumes de vínculos institucionais / total de vínculos do recorte. Não é concentração de mercado nem risco jurídico. Denominador zero → percentual vazio + aviso. Menos de `k` instituições com volume → usa as disponíveis + aviso.
- **Participação do consignado**: `ocorrencias_consignado / ocorrencias` no recorte. Oculta quando o recorte já é o critério de consignado.
- **Instituições com registros (panorama)**: `inst_recorte` (distinct no recorte). **Exceção documentada na UI**: cadastro (8) e existência de coleta na base completa não seguem o recorte.
- **Cobertura geográfica**: vínculos com UF estadual preenchida; federal sem UF não é inferida.

## Melhorias visuais

Hierarquia tipográfica; inputs de ano no tema escuro; Daycoval `#EA580C` vs BMG `#1D4ED8`; labels da sidebar sem ellipsis; altura do gráfico de assuntos proporcional às barras; eixos/legendas em português (Vínculos, Ano, Instituição); `separators=",."`; tema claro padrão; animações do 2.1 preservadas; `prefers-reduced-motion`.

## Arquivos principais

- `app/layouts/overview.py`, `app/filtros.py`, `app/components/filter_bar.py`, `app/components/ranking.py`, `app/components/kpi_card.py`, `app/components/chart_card.py`, `app/components/app_shell.py`, `app/dashboard.py`
- `src/jusbr_analises/queries.py`, `analises.py`, `concentracao.py`, `viz/figuras.py`, `viz/tema.py`
- `app/assets/geo/brasil-uf.geojson`, `LICENCA.md`
- CSS: `components.css`, `layout.css`, `typography.css`; `app/assets/clientside.js`
- Screenshots: `docs/ciclo-3/tema-claro.png`, `docs/ciclo-3/tema-escuro.png`

## Limitações e pendências

- Clique no mapa depende do `clickData` do Plotly (estado via `location`/`customdata`).
- Legenda do mapa é a colorbar Plotly (título “Vínculos”), não um widget HTML próprio.
- Overlay global some quando o gráfico temporal redesenha, não quando todos os painéis terminam.
- GeoJSON ~3,3 MB carregado em memória no processo da app.
- Sem testes automatizados neste ciclo (restrição). Sem previsões, anomalias, Redis, índices ou Ciclo 4.
