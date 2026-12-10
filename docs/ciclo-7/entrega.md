# Ciclo 7 — Cruzamentos e inteligência relacional

## 1. Resumo executivo

A página **Cruzamentos** está ativa na sidebar. Cinco abas permitem investigar sobreposição de CNJs, rede institucional, cruzamentos categóricos, similaridade de perfil e um construtor com allowlist. Não há motor de insights, ticket médio nem SQL livre.

Ambiente: `APP_ENV=development`, host `127.0.0.1:55432`, banco `juris_intelligence_dev`, usuário `juris_dev_reader`. Transação somente leitura. Produção, VPS e túnel SSH não foram acessados. Nenhuma operação Git. Nenhuma escrita no banco.

Reconciliação no recorte vazio: **794.343** processos únicos = **775.249** exclusivos + **19.094** compartilhados. **816.574** ocorrências. Banrisul permanece sem coleta conhecida.

## 2. Funcionalidades implementadas

- Sidebar Cruzamentos habilitada.
- Dois universos: recorte atual e referência institucional (remove só o filtro de instituição).
- Panorama, multiplicidade, matriz instituição × instituição, ranking de pares, combinações exclusivas (3+).
- Grafo Plotly (sem NetworkX nem Cytoscape).
- Cruzamentos predefinidos, lift/IEP, resíduos de Pearson descritivos, Sankey categórico.
- Similaridade de cosseno por perfil, Jensen-Shannon, HHI/entropia, agrupamento exploratório.
- Explorador com allowlist de dimensões, métricas e visualizações.
- Investigação paginada de pares e combinações; CSV de pares; atalho para Processos.
- Ticket médio **não** calculado: a capa local não tem colunas monetárias.

## 3. Estrutura das cinco abas

1. **Sobreposição processual** — KPIs, multiplicidade, matriz, ranking, combinações exclusivas.
2. **Rede de instituições** — grafo, painel do nó, filtros de mínimo em comum e similaridade.
3. **Cruzamentos multidimensionais** — presets, heatmap, lift/resíduo, Sankey, aviso monetário.
4. **Similaridade institucional** — matriz de cosseno, JS, diversificação, agrupamento.
5. **Explorador de cruzamentos** — construtor, tabela, investigação de CNJs.

Abas inativas disparam `PreventUpdate`.

## 4. Arquivos criados e modificados

Criados:

- `src/jusbr_analises/cruzamentos.py`
- `src/jusbr_analises/viz/cruzamentos.py`
- `app/layouts/cruzamentos.py`
- `docs/ciclo-7/entrega.md` e `docs/ciclo-7/screenshots/`

Modificados:

- `src/jusbr_analises/queries.py`
- `src/jusbr_analises/analises.py`
- `app/dashboard.py`, `app/components/app_shell.py`, `app/components/sidebar.py`
- `app/nomenclatura.py`
- `app/assets/components.css`, `app/assets/layout.css`

## 5. Consultas adicionadas

- `cruz_panorama` — únicos, exclusivos, compartilhados, máximo de instituições, instituições com registros.
- `cruz_multiplicidade` — histograma de `n_inst` por CNJ.
- `cruz_pares` — interseção de CNJs com `slug_a < slug_b` (sem duplicar B×A).
- `cruz_volumes` — LEFT JOIN em todas as instituições cadastradas.
- `cruz_combos` — `STRING_AGG` da combinação exclusiva, `n_inst ≥ 3`, limite 24.
- `cruz_par_contar` / `cruz_par_pagina` — `INTERSECT` de CNJs.
- `cruz_combo_contar` / `cruz_combo_pagina` — combinação exclusiva.
- `cruz_sankey` — Top N assunto e UF, ocorrências instituição × assunto × UF.
- `cruz_par_serie` — CNJs em comum por ano de ajuizamento (disponível; UI temporal completa fica para o refinamento).

Reutilizadas: `cruzamento_dims` (`DIM_SQL`), `shares_inst_categoria`, `iep_tabela`, `similaridade_cosseno`, `diversidade`, `explorer_*`.

## 6. Métricas estatísticas implementadas

| Métrica | Fórmula | Observação |
|---|---|---|
| Interseção I | CNJs em A e B | Conjuntos distintos |
| União U | \|A\| + \|B\| − I | |
| Jaccard | I / U | Simétrico; indisponível se U=0 |
| Coeficiente de sobreposição | I / min(\|A\|,\|B\|) | Simétrico |
| Direcional A→B | I / \|A\| | Assimétrico |
| Taxa de compartilhamento | compartilhados / únicos | Universo declarado |
| Média de instituições | ocorrências / únicos | |
| Lift / IEP | O / E, E = linha × coluna / total | Descritivo |
| Resíduo de Pearson | (O − E) / √E | Sem p-valor |
| Cosseno | ⟨A,B⟩ / (‖A‖‖B‖) | Vetores de participação |
| Jensen-Shannon | √(½ KL(p‖m)+½ KL(q‖m)) | Complemento, não distância de CNJs |
| HHI / Shannon | sobre distribuição de categorias | Universo da dimensão |

V de Cramér e p-valores **não** foram implementados: CNJs compartilhados violam independência das observações.

## 7. Fórmulas e denominadores

- Taxa de compartilhamento e média de instituições usam o mesmo universo dos numeradores.
- % do total no explorador usa `total_n` do recorte, não a soma do Top N.
- % linha / % coluna nas células visíveis **não** são apresentadas como distribuição de 100% do universo: categorias não são mutuamente exclusivas entre instituições.
- Denominador zero → `None` (indisponível), nunca zero forçado.

## 8. Universo de referência

- **Recorte atual:** instituições e demais filtros globais.
- **Referência institucional:** `recorte_referencia(..., sem=("instituicoes",))`. UF, assunto, ramo, período e consignado permanecem.

Um CNJ exclusivo no recorte BMG pode ser compartilhado na referência. Os indicadores da aba anunciam o modo.

## 9. Metodologia de sobreposição

Associação = pesquisa institucional por CNPJ na capa. Não comprova polo, condenação, relação comercial nem risco jurídico.

Atributos divergentes do mesmo CNJ (assunto, classe, órgão, ajuizamento) **não** são consolidados: cada ocorrência permanece na instituição de origem.

Combinações 3+ são **interseção exclusiva** (exatamente aquele conjunto). Interseção inclusiva não é um segundo SQL; o clique no par usa `INTERSECT` (inclusiva entre duas instituições).

## 10. Metodologia de similaridade

Sobreposição de CNJs (Jaccard) ≠ similaridade de perfil (cosseno das participações). Banrisul sem coleta não vira vetor de zeros.

Agrupamento: união de pares com cosseno ≥ 0,55. No recorte vazio o limiar conecta as sete instituições com coleta (transitividade). Sem nomes de grupo econômico.

## 11. Metodologia dos cruzamentos multidimensionais

Granularidade padrão: **ocorrências** (instituição × CNJ). O mesmo CNJ pode contar em várias instituições.

Sankey: distribuição categórica das ocorrências no Top N; não é fluxo financeiro nem transferência de processo.

## 12. Resultados reais encontrados

Recorte vazio, PostgreSQL local:

| Indicador | Valor |
|---|---|
| Processos únicos | 794.343 |
| Exclusivos | 775.249 |
| Compartilhados | 19.094 |
| Taxa | 2,4% |
| Ocorrências | 816.574 |
| Média de instituições | 1,028 |
| Máximo no mesmo CNJ | 6 |
| Instituições com registros | 7 |
| Ocorrências adicionais | 22.231 |

Multiplicidade: 1→775.249; 2→16.472; 3→2.188; 4→357; 5→73; 6→4.

Maior interseção absoluta: Daycoval × Safra, **6.583** CNJs (Jaccard ≈ 0,015). Jaccard máximo observado ≈ 0,015; sobreposição máxima ≈ 0,046.

BMG ∩ C6 Consignado: **548** CNJs (consulta `INTERSECT` independente).

Combinação exclusiva mais frequente: C6 ∩ Daycoval ∩ Safra, **299** processos.

Cosseno de perfil (assuntos): BMG × Facta ≈ 0,954; Daycoval × PAN ≈ 0,950 — perfil parecido com Jaccard baixo.

HHI de assuntos no universo: ≈ 638; entropia ≈ 3,57 nats; N efetivo ≈ 35,4.

## 13. Limitações estatísticas

- Observações não independentes.
- Lift e resíduos são descritivos.
- Top N não altera o denominador de % do total, mas a matriz visível é incompleta.
- Agrupamento hierárquico é exploratório e sensível ao limiar.
- Datas divergentes do mesmo CNJ não geram data canônica.
- Evolução temporal de pares está na consulta `cruz_par_serie`; a série na interface do explorador fica para o refinamento.

## 14. Situação dos dados monetários

Não há `valor_causa`, condenação, acordo nem pagamento na capa local. Ticket médio **não** foi inventado. A aba multidimensional informa a dependência de coleta adicional.

## 15. Dependências adicionadas e justificativas

Nenhuma biblioteca nova. Grafo em Plotly (`Scatter` circular), alinhado à arquitetura Dash existente.

## 16. Desempenho observado

Tempos locais (`juris_dev_reader`):

| Operação | s |
|---|---|
| `cruz_panorama` | ~1,3 |
| `cruz_multiplicidade` | ~0,8 |
| `cruz_pares` | ~3,2 |
| `cruz_combos` | ~0,9 |
| `cruz_par_contar` BMG×C6 | ~0,3 |
| `cruzamento_dims` | ~0,2 |
| `shares_inst` assunto | ~0,2 |
| `cruz_sankey` | ~1,1 |

A aba Sobreposição dispara panorama + multiplicidade + pares + volumes + combos (~6–8 s). Sem Redis nem índices novos.

## 17. Validações manuais

- Identidade: `juris_intelligence_dev` / `juris_dev_reader` / `default_transaction_read_only = on`.
- Exclusivos + compartilhados = únicos.
- Multiplicidade soma 794.343.
- 21 pares; nenhum Banrisul; nenhum A×B duplicado como B×A.
- Jaccard e overlap em (0, 1]; simétricos no enriquecimento.
- Interseção BMG×C6 = 548.
- Interface: cinco abas, filtros globais, temas (chip ativo visível), nomenclatura sem “vínculos”.
- Sem HTTP 500 nas trocas de aba.

## 18. Screenshots das cinco abas

- `docs/ciclo-7/screenshots/ciclo7-01-sobreposicao.png`
- `docs/ciclo-7/screenshots/ciclo7-02-rede.png`
- `docs/ciclo-7/screenshots/ciclo7-03-multi.png`
- `docs/ciclo-7/screenshots/ciclo7-04-similaridade.png`
- `docs/ciclo-7/screenshots/ciclo7-05-explorador.png`

## 19. Bugs e pendências

- Inputs numéricos da rede ocupavam a linha inteira; CSS `.ji-chip-row .ji-input` compacta (recarregar assets).
- Heatmap instituição × assunto no Top 12 mostra poucas linhas (células mais volumosas, não matriz completa).
- Títulos longos de assunto cortam no eixo X.
- Agrupamento no limiar 0,55 une as sete instituições com coleta.
- Clique na conexão do grafo depende do `customdata` do traço Plotly (hover completo; seleção de aresta pode ser irregular).
- Série temporal de pares e Sankey com facetamento extra não estão no explorador.
- QHD/4K e tema escuro desta página não foram varridos pixel a pixel nesta rodada.

## 20. Recomendações para a rodada geral de correções

- Compartilhar um único payload de pares entre sobreposição e rede.
- Truncar/folhear assuntos no heatmap; mapear sempre slug → nome curto.
- Limiar de agrupamento configurável ou dendrograma.
- Painel de aresta com ação “investigar processos em comum”.
- Série `cruz_par_serie` no explorador.
- Revisar Full HD / QHD / 4K e tema escuro dos dropdowns.

## 21. Confirmação de uso exclusivo do PostgreSQL local

Consultas apenas em `127.0.0.1:55432` / `juris_intelligence_dev`.

## 22. Confirmação de que produção não foi acessada

Produção, VPS e túnel SSH não foram usados.

## 23. Confirmação de que nenhuma operação de escrita foi executada no banco

Usuário `juris_dev_reader`, transação `read_only`. Sem INSERT, UPDATE, DELETE, TRUNCATE, DROP, índices ou materialized views.

## 24. Confirmação de que nenhuma operação Git foi realizada

Nenhum `git add`, `commit`, `push` ou alteração de config.
