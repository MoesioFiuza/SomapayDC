# Ciclo 6 — Inteligência Processual

## 1. Resumo executivo

A página **Processos** está ativa na sidebar. Cinco abas investigam a capa local: panorama, assuntos (com IEP), classes (com cruzamento assunto × classe), tribunais/órgãos e explorador paginado. Cruzamentos de CNJs compartilhados **não** foram iniciados. Ticket médio **não** foi calculado: a dump local não tem coluna monetária.

Ambiente: `APP_ENV=development`, host `127.0.0.1:55432`, banco `juris_intelligence_dev`, usuário `juris_dev_reader`. Produção, VPS e túnel SSH não foram acessados. Nenhuma operação Git.

Reconciliação com a Visão geral (recorte vazio): **794.343** processos únicos e **816.574** ocorrências.

## 2. Funcionalidades implementadas

- Sidebar Processos habilitada; Cruzamentos e Qualidade continuam “em breve”.
- Filtros globais preservados; filtros locais (classe, tribunal, órgão, TPU, capa, recência, CNJ) visualmente separados.
- KPIs de panorama, rankings, perfil institucional empilhado 100%, qualidade de campos, concentração/diversidade, similaridade de cosseno.
- Assuntos: Top 5–20, % com denominador do recorte completo, UF/tribunal/instituição, série, IEP (heatmap, dispersão, tabela), sunburst só se a cadeia `|` existir.
- Classes: ranking, diversidade, cruzamento assunto × classe (volume, % no assunto, % na classe, % no recorte).
- Tribunais: rankings, drill tribunal/órgão para filtro local, coortes de ajuizamento com recência mediana.
- Explorador: paginação SQL, visão ocorrência vs CNJ distinto, divergências, drawer, CSV limitado a 5.000 com sanitização de fórmulas.
- Atalhos “Investigar processos” a partir de Visão geral, Instituições, Geografia e Temporal (mesmo `store-filtros`).

## 3. Estrutura das abas

1. **Panorama processual** — KPIs, rankings, composição institucional, qualidade, diversidade, similaridade, aviso de ticket médio.
2. **Assuntos processuais** — ranking, cruzamentos, série, hierarquia TPU opcional, IEP.
3. **Classes processuais** — ranking, cruzamentos, heatmap assunto × classe.
4. **Tribunais e órgãos** — distribuição judicial, drill-down, coortes.
5. **Explorador** — consulta individual, paginação, exportação, detalhes.

Abas inativas disparam `PreventUpdate` (não executam o SQL pesado da aba).

## 4. Arquivos criados e modificados

Criados:

- `src/jusbr_analises/processos.py`
- `src/jusbr_analises/viz/processos.py`
- `app/layouts/processos.py`
- `docs/ciclo-6/entrega.md` e `docs/ciclo-6/screenshots/`

Modificados:

- `src/jusbr_analises/queries.py` (filtros locais + consultas do módulo)
- `src/jusbr_analises/analises.py`
- `app/dashboard.py`, `app_shell.py`, `sidebar.py`, `assets/layout.css`
- Atalhos em `overview.py`, `instituicoes.py`, `geografia.py`, `temporal.py`

## 5. Consultas SQL adicionadas

- `panorama_processual`
- `ranking_dimensao` / `ranking_completo` (denominador `total_n` = ocorrências do recorte, não do Top N)
- `cruzamento_dims`, `inst_por_dimensao`, `shares_inst_categoria`
- `serie_dimensao`, `heatmap_assunto_classe`, `coorte_recencia`
- `dim_classes`, `dim_tribunais`
- `explorer_contar`, `explorer_pagina`, `explorer_detalhe`

Colunas consultadas em `jusbr.processo`: `numero_processo`, `instituicao_id`, `assunto`, `classe`, `tribunal`, `orgao_julgador`, `ramo`, `uf`, `cnj_justica`, `data_ajuizamento_dt`, `data_ultimo_movimento_dt`, `mais_tramitacoes`, `coletado_em`, `atualizado_em`. **Não** se lê `partes` no explorador.

## 6. Fórmulas e denominadores

- Processos únicos = `COUNT(DISTINCT numero_processo)`.
- Ocorrências = `COUNT(*)` de linhas instituição × CNJ.
- Participação de um assunto = `N(assunto) / N(recorte)`, mesmo se só o Top N estiver visível.
- IEP(i,a) = (N(i,a)/N(i)) / (N(a)/N(total)); universo omite instituição, assunto e consignado. IEP = 1 proporcional; >1 acima da referência. **Não é risco.** Volume pequeno: N < 30 na célula ou no assunto. Escala bruta (não log).
- Cobertura = média das taxas de preenchimento de classe, assunto, tribunal, órgão, ramo, ajuizamento e movimento.

## 7. Metodologia de concentração e diversidade

Sobre a **distribuição completa** de assuntos (ou classes) no recorte:

- Top 3 / Top 5 = soma das maiores participações.
- HHI = Σ p² × 10.000 (ocorrências, não mercado).
- Entropia de Shannon H = −Σ (p × ln(p)).
- Número efetivo de categorias = exp(H).

Não se usam limiares antitruste nem notas de risco.

## 8. Metodologia de similaridade

Vetores de participação relativa de assuntos por instituição no recorte. Similaridade de cosseno. Vetores vazios excluídos. Ausência de Banrisul na matriz de pares com volume zero. **Não** é Jaccard de CNJs nem rede de processos compartilhados.

## 9. Arquitetura do Explorador

SQL parametrizado com `LIMIT`/`OFFSET`. Duas granularidades: ocorrência (instituição × CNJ) e CNJ distinto (agrega instituições, marca divergência de atributos). Detalhe abre todas as versões do CNJ; nenhuma é eleita como verdade única. Sem `dcc.Store` da base completa.

## 10. Paginação e exportação

Páginas de 25/50/100 (máx. 100). Exportação CSV até 5.000 linhas, cabeçalho com recorte, data de referência, granularidade e limite. Campos que começam com `= + - @` recebem prefixo `'`. Sem partes, sem credenciais. Produção exigirá autenticação, autorização e auditoria.

## 11. Situação do ticket médio

`information_schema` da dump local **não** contém `valor`, `causa`, condenação, acordo nem pagamento. A métrica permanece indisponível. Não se substitui ausência por zero nem se estima a partir da quantidade de processos. Dependência de enriquecimento futuro.

## 12. Limitações dos dados disponíveis

- Assunto/classe são texto TPU (`(código) nome | cadeia`). Hierarquia só a partir dessa cadeia; não foi inventada.
- `mais_tramitacoes` = capa incompleta, não “processo ativo”.
- UF federal não é inferida. Órgão “TJSP - INCONSISTENTE” é rótulo da capa.
- `partes` não é polo processual.
- Associação institucional vem da pesquisa de CNPJ, não de autoria/ré comprovada.
- Coortes de recência não são sobrevivência nem encerramento.
- Um CNJ em várias instituições gera várias ocorrências; valores monetários (se existissem) exigiriam regra anti-duplicação.

## 13. Desempenho observado

Medido no Postgres local, recorte vazio:

| Consulta | Tempo aproximado |
| --- | --- |
| `panorama_processual` | ~5,5 s |
| ranking assunto Top 10 | ~1,1 s |
| ranking completo (1.062 assuntos) | ~0,2 s |
| heatmap assunto × classe | ~1,7 s |
| explorer count | ~0,04 s |
| explorer página 5 linhas | ~0,15 s |
| shares + cosseno | ~0,2 s |

Gargalo: `COUNT(DISTINCT …)` no panorama sem índice novo (proibido neste ciclo). A aba panorama dispara várias agregações em sequência no worker Flask único.

## 14. Validações manuais

- Recorte vazio: únicos 794.343 / ocorrências 816.574 alinhados à Visão geral.
- Sidebar Processos ativa; Cruzamentos desabilitado.
- Filtros locais distintos dos globais.
- Ticket médio exibido como indisponível.
- Explorador: SQL paginado (não carrega 816 mil linhas no browser).
- CNJ com máscara/dígitos suportado na cláusula.
- Tema claro inspecionado. Alternância de tema reutiliza `store-tema`.
- Não validado neste passo: exportação CSV ponta a ponta no browser, drawer em todo CNJ divergente, Full HD/QHD/4K sistemático (pendente da rodada visual).

## 15. Screenshots das cinco abas

- `docs/ciclo-6/screenshots/01-panorama.png`
- `docs/ciclo-6/screenshots/02-assuntos.png`
- `docs/ciclo-6/screenshots/03-classes.png`
- `docs/ciclo-6/screenshots/04-tribunais.png`
- `docs/ciclo-6/screenshots/05-explorador.png`

## 16. Bugs encontrados

- KPIs do panorama truncam rótulos em cards estreitos (já ocorria em outras páginas).
- Ranking de assuntos/classes (span 7) sobrepõe a tabela ao lado (span 5) em viewport ~1280px.
- Callback de abas falhou na primeira tentativa (`AttributeDict` como chave); corrigido.
- Token Plotly `primary` inexistente; barras usam `#2563EB`.
- Similaridade: `if pares or DataFrame` ambíguo no pandas; corrigido.
- Sunburst TPU é experimental quando a cadeia tem `|`.
- Drill de ramo não altera o filtro global de ramo (só tribunal/órgão locais).

## 17. Pendências para a rodada geral de correções

- Densidade dos KPIs e overflow de rótulos.
- Tempo do panorama (paralelizar ou simplificar `COUNT DISTINCT` sem índice).
- Highlight visual da aba ativa.
- Drawer: botão Fechar sempre no layout para evitar ID ausente.
- Exportação XLSX se a infraestrutura permitir.
- Testar QHD/4K, tema escuro nos dropdowns locais, paginação/ordenação do explorador ponta a ponta.
- Coortes mês/trimestre na UI (SQL já aceita granularidade).

## 18. Confirmação de uso exclusivo do PostgreSQL local

Consultas executadas apenas em `juris_intelligence_dev` via `127.0.0.1:55432` (`APP_ENV=development`). Porta interna do container = 5432; bind do host = 55432.

## 19. Confirmação de que produção não foi acessada

Não houve SSH, túnel, `DATABASE_URL` de produção nem conexão em `127.0.0.1:5432`. Schema, índices e coleta não foram alterados.

## 20. Confirmação de que nenhuma operação Git foi realizada

Nenhum `git add`, `commit`, `push` ou alteração de config.
