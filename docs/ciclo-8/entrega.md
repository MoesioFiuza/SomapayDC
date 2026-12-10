# Ciclo 8 — Qualidade, integridade e confiabilidade dos dados

## 1. Resumo executivo

A página **Qualidade dos dados** está ativa na sidebar. Cinco abas diagnosticam a capa local: panorama, completude, consistência e integridade, cobertura e atualização, auditoria de registros. Não há nota global de confiabilidade jurídica. Os registros de origem não são alterados.

Ambiente: `APP_ENV=development`, host `127.0.0.1:55432`, banco `juris_intelligence_dev`, usuário `juris_dev_reader`. Transação somente leitura. Produção, VPS e túnel SSH não foram acessados. Nenhuma operação Git. Cruzamentos e motor de insights não foram iniciados.

Reconciliação no recorte vazio: **794.343** processos únicos e **816.574** ocorrências, iguais à Visão geral.

## 2. Funcionalidades implementadas

- Sidebar Qualidade habilitada; Cruzamentos permanece “em breve”.
- Filtros globais preservados; filtros locais (dimensão, classificação, regra, CNJ) com borda tracejada.
- Catálogo centralizado de regras em `qualidade.py` (identificador estável, dimensão, denominador, classificação).
- Panorama executivo sem índice composto.
- Completude por campo, heatmap instituição × campo, ranking absoluto vs percentual, dispersão volume × % de capa incompleta.
- Validação CNJ: formato no panorama; dígito verificador (módulo 97) em SQL agregado sob demanda.
- Consistência temporal, divergências entre instituições, unicidade (sem tratar CNJ compartilhado como duplicata).
- Cobertura geográfica (federal sem UF = não aplicável), cobertura institucional (Banrisul sem coleta conhecida), atualidade por `coletado_em`.
- Auditoria paginada no servidor, CSV limitado a 5.000, drawer comparador lado a lado.
- Navegação para Processos e Instituições com os filtros globais atuais.

## 3. Estrutura das abas

1. **Panorama de qualidade** — KPIs, dimensões, ranking de regras, catálogo filtrável, reconciliação, aviso monetário, botão DV.
2. **Completude** — barras, empilhado preenchido/ausente/não aplicável, heatmap, ranking, dispersão.
3. **Consistência e integridade** — inconsistências confirmadas, investigação, divergências, unicidade.
4. **Cobertura e atualização** — geo, coleta, idade de `coletado_em`, tabela por instituição.
5. **Auditoria de registros** — regra selecionada, paginação SQL, exportação, detalhe/comparador.

Abas inativas disparam `PreventUpdate` (não executam o SQL pesado da aba).

## 4. Arquivos criados e modificados

Criados:

- `src/jusbr_analises/qualidade.py`
- `src/jusbr_analises/viz/qualidade.py`
- `app/layouts/qualidade.py`
- `docs/ciclo-8/entrega.md` e `docs/ciclo-8/screenshots/`

Modificados:

- `src/jusbr_analises/queries.py`
- `src/jusbr_analises/analises.py`
- `app/dashboard.py`, `app/components/app_shell.py`, `app/components/sidebar.py`, `app/assets/layout.css`

## 5. Consultas adicionadas

- `qualidade_panorama` — agregados COUNT FILTER (sem DV numérico na passagem principal).
- `qualidade_cnj_dv` — módulo 97 agregado.
- `qualidade_por_instituicao` — LEFT JOIN em todas as instituições cadastradas.
- `qualidade_idade_coleta`
- `divergencias_cnj_recorte`
- `auditoria_contar` / `auditoria_pagina`
- `auditoria_div_contar` / `auditoria_div_pagina`

Reutilizadas: `qualidade_capa`, `cobertura_coleta`, `explorer_detalhe`, `referencia_temporal`, `cnj`/`invariantes` via regras.

## 6. Catálogo de regras de qualidade

| Id | Dimensão | Classificação | Denominador |
|---|---|---|---|
| Q-CNJ-FMT | validade | inconsistência confirmada | ocorrências |
| Q-CNJ-DV | validade | inconsistência confirmada | formato CNJ válido |
| Q-ASS-AUS | completude | incompleta | ocorrências |
| Q-TPU-AUS | completude | incompleta | com assunto |
| Q-CLS-AUS | completude | incompleta | ocorrências |
| Q-TRIB-AUS | completude | incompleta | ocorrências |
| Q-ORG-AUS | completude | incompleta | ocorrências |
| Q-RAMO-AUS | completude | incompleta | ocorrências |
| Q-UF-EST-AUS | completude | incompleta | ramo estadual |
| Q-UF-FED-NA | completude | não aplicável | ramo federal |
| Q-UF-OUTRO | completude | investigação | outro ramo |
| Q-UF-INV | validade | inconsistência | com UF |
| Q-AJUIZ-AUS | completude | incompleta | ocorrências |
| Q-MOV-AUS | completude | incompleta | ocorrências |
| Q-CAPA-INC | completude | incompleta | ocorrências |
| Q-AJUIZ-FUT | consistência | inconsistência | com ajuizamento |
| Q-MOV-FUT | consistência | inconsistência | com movimento |
| Q-MOV-ANTES | consistência | inconsistência | com as duas datas |
| Q-AJUIZ-1990 | consistência | investigação | com ajuizamento |
| Q-COLETA-AUS | atualidade | incompleta | ocorrências |
| Q-DIV-CNJ | consistência | investigação | CNJs compartilhados |

Prioridade operacional não é derivada da classificação. Não há rótulos de risco jurídico.

## 7. Fórmulas e denominadores

- Processos únicos = `COUNT(DISTINCT numero_processo)`.
- Ocorrências / registros avaliados = `COUNT(*)` instituição × CNJ.
- Completude = preenchidos aplicáveis / aplicáveis × 100. Não aplicável fora do denominador.
- Percentual da regra = afetados / avaliados daquela regra.
- Soma de violações ≠ registros únicos afetados. O KPI de inconsistência confirmada no panorama soma ocorrências das regras Q-AJUIZ-FUT, Q-MOV-FUT, Q-MOV-ANTES, Q-CNJ-FMT e Q-UF-INV (62 = 51 + 11 no recorte vazio).

## 8. Metodologia de completude

NULL, string vazia/`BTRIM` e sentinela `'-'` (classe e órgão) = ausência. Campo preenchido não é automaticamente válido. UF federal nula = não aplicável. Valor da causa = informação não coletada (coluna inexistente). Capa completa = `mais_tramitacoes IS NOT TRUE`.

## 9. Metodologia de validade

Formato CNJ = regex `NNNNNNN-DD.AAAA.J.TR.OOOO`. DV = módulo 97 da Resolução CNJ, só sobre formato válido, em um `SELECT` agregado (não há loop por processo). Formato ou DV válidos **não** provam existência no tribunal. UF inválida = valor preenchido fora das 27 UFs.

## 10. Metodologia de divergências

CNJs com `COUNT(DISTINCT instituicao_id) > 1`. Atributos comparados: assunto, classe, UF, tribunal, ramo, órgão, ajuizamento, último movimento, capa. Divergência confirmável **exclui** diferença só de último movimento (pode ser momento de coleta). Nenhuma versão é eleita correta. Normalização textual limitada a `COALESCE` vazio; diferenças de maiúsculas/acentos permanecem divergência.

## 11. Cobertura da validação CNJ

No recorte vazio, **816.574** números têm formato estrutural válido (0 inválidos). A validação de DV cobriu **100%** desses registros em SQL agregado: **816.570** conferem, **4** falham. Tempo observado ≈ 4,7 s. O panorama **não** inclui o DV automaticamente; o botão da aba executa a consulta pesada.

## 12. Metodologia de atualidade

Fontes: `coletado_em`, `atualizado_em`, data de referência da capa (`MAX` ajuizamento válido). Último movimento **não** é data de atualização da base. Faixas de idade usam `CURRENT_DATE - coletado_em`. Não se afirma atraso de coleta (periodicidade esperada desconhecida). Há uma fotografia: todos os 816.574 registros caem na faixa 0–7 dias nesta cópia (`coleta_max` 2026-12-08).

## 13. Situação dos dados monetários

Não há coluna de valor da causa, condenação, acordo ou pagamento. Ticket médio e auditoria monetária **indisponíveis**. Ausência não foi substituída por zero. Produção não foi consultada para complementar.

## 14. Resultados reais encontrados

Recorte vazio, PostgreSQL local:

| Indicador | Valor |
|---|---:|
| Ocorrências | 816.574 |
| Processos únicos | 794.343 |
| Capas incompletas | 220.784 (27,0%) |
| Capas completas | 595.790 (73,0%) |
| Campos obrigatórios (média de 7) | 99,7% |
| CNJ formato inválido | 0 |
| CNJ DV inválido | 4 |
| Assunto ausente | 0 |
| TPU ausente no assunto | 1.849 |
| Classe/órgão/ajuizamento ausentes | 119 |
| Tribunal/ramo ausentes | 251 |
| Último movimento ausente | 17.950 |
| UF estadual ausente | 0 |
| UF federal não aplicável | 17.879 |
| UF nula outro ramo | 251 |
| UF inválida | 0 |
| Ajuizamento futuro | 0 |
| Movimento futuro | 51 |
| Movimento antes do ajuizamento | 11 |
| Ajuizamento < 1990 | 67 |
| Sem coleta | 0 |
| Pares duplicados instituição × CNJ | 0 |
| CNJs compartilhados | 19.094 |
| CNJs exclusivos | 775.249 |
| Divergência confirmável (exceto só movimento) | 7 |
| Só último movimento diferente | 223 |
| Banrisul | 0 registros (sem coleta conhecida) |

Volumes por instituição no recorte: Daycoval 277.936; C6 190.889; Safra 167.249; PAN 68.100; Facta 45.200; BMG 38.700; BRB 28.500; Banrisul 0.

## 15. Limitações dos dados

- Dump de capa, sem partes, sentenças, polo, timeline nem valores.
- Associação institucional pela pesquisa de CNPJ, não polo comprovado.
- Uma fotografia local; não há histórico de coletas.
- 251 registros com ramo/tribunal ausentes entram em “outro ramo” para UF.
- Heatmap de regras instituição × regra não foi materializado à parte (as contagens por instituição de datas/capa/formato estão na tabela de cobertura).
- Mapa choropleth de completude por UF omitido: completude estadual observada = 100%; registros sem UF não são atribuídos a estados.

## 16. Desempenho observado

Medição na estação, Podman Postgres 16, bind `127.0.0.1:55432`, usuário `juris_dev_reader`. Sem índices novos, Redis ou cache.

`inet_server_port()` no container = 5432 (porta interna). Host da aplicação = 55432.

| Consulta | Tempo (s) |
|---|---:|
| qualidade_panorama | 6,14 |
| qualidade_por_instituicao | 4,06 |
| qualidade_cnj_dv | 4,66 |
| divergencias_cnj_recorte | 1,42 |
| auditoria_contar Q-AJUIZ-1990 | 0,00 |
| qualidade_idade_coleta | 0,11 |

Gargalo: a aba Completude dispara panorama + por instituição (~10 s). DV isolado no botão. Auditoria de Q-CAPA-INC (220.784 linhas) pagina 25 registros; o COUNT total é aceitável.

## 17. Validações manuais

Executadas na UI local (`http://127.0.0.1:8050/`):

- Recorte vazio: KPIs 816.574 / 794.343 / 220.784 / 73,0% / 62 / 67 / 2026-12-08.
- Cinco abas abertas; SQL de aba inativa não reexecuta (PreventUpdate).
- Mensagem determinística: “51 registros possuem data de último movimento posterior à data de referência da auditoria.”
- Auditoria Q-CAPA-INC: 220.784 afetados, página 1/8832, 25 linhas, sem edição.
- Banrisul: 0 no LEFT JOIN; status sem coleta conhecida.
- Tema claro/escuro alternado (contraste dos KPIs preservado; gráficos Plotly seguem `store-tema`).
- Full HD inspecionado no viewport do navegador embutido. QHD/4K não medidos nesta máquina.

Filtros globais (uma instituição, UF, consignado, assunto, período) usam `clausula_recorte` já validada nos ciclos 4–6; denominador zero coberto por `proporcao`/`part`.

## 18. Screenshots das cinco abas

- `docs/ciclo-8/screenshots/01-panorama.png`
- `docs/ciclo-8/screenshots/02-completude.png`
- `docs/ciclo-8/screenshots/03-consistencia.png`
- `docs/ciclo-8/screenshots/04-cobertura.png`
- `docs/ciclo-8/screenshots/05-auditoria.png`

## 19. Bugs e pendências

- Texto da auditoria mistura total afetado com “nesta página 1/N” (o COUNT é do recorte, a tabela é a página).
- Gráficos de abas que nascem em `display:none` podem renderizar vazios até o primeiro relayout (Completude exigiu espera/scroll).
- Clique no heatmap para abrir a regra ainda depende do `clickData` Plotly (eixo X = nome do campo).
- Comparador lado a lado não foi capturado em screenshot nesta inspeção.
- Distribuição de ausências por UF/assunto/classe não ganhou gráficos próprios (o recorte e o Explorador cobrem o drill).
- Pareto de regras não plotado; o ranking horizontal já ordena por quantidade de violações.

## 20. Recomendações para a rodada geral de correções

- Relayout Plotly ao ativar a aba; skeletons até o callback.
- Corrigir o rótulo de paginação da auditoria.
- Unificar panorama + instituição em uma passagem SQL se a Completude continuar ~10 s.
- Persistência opcional do resultado DV na sessão (sem Redis).
- Heatmap instituição × regra e Pareto com denominador explícito de violações vs registros.
- Verificar QHD/4K e tema claro com os mesmos recortes de filtro da especificação.

## 21. Confirmação de uso exclusivo do PostgreSQL local

Sim. `db_config()`: host `127.0.0.1`, porta **55432**, banco `juris_intelligence_dev`. Identidade conferida: `current_database() = juris_intelligence_dev`, marcador de desenvolvimento, `current_user = juris_dev_reader`.

## 22. Confirmação de que produção não foi acessada

Sim. Sem túnel SSH, sem VPS, sem `DATABASE_URL` de produção.

## 23. Confirmação de que nenhuma operação de escrita foi executada no banco

Sim. `SET default_transaction_read_only = on`. Sem UPDATE, DELETE, TRUNCATE, DROP, correção automática de registros, índices ou materialized views.

## 24. Confirmação de que nenhuma operação Git foi realizada

Sim. Este ciclo não executou git status, add, commit nem push.
