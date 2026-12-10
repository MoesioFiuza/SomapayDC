# Qualidade, consignado, cobertura, partes (Ciclo 1)

## Associação por instituição

A ingestão grava a capa de cada CNPJ pesquisado (`partes` vem como texto único da Pesquisa). Não há parser de polo. Dois bancos no mesmo CNJ **não** significam litisconsórcio comprovado.

## CNJ

- Formato `NNNNNNN-DD.AAAA.J.TR.OOOO`: validado na ingestão; métrica `cnj_formato_invalido`.
- Dígitos verificadores (módulo 97): `jusbr_analises.cnj.dv_valido`. Formato válido ≠ DV válido ≠ processo existente no tribunal.

## UF

- Ausente na **estadual**: qualidade (`uf_ausente_estadual`).
- Nula na **federal**: não aplicável (`uf_nao_aplicavel_federal`).
- Outros ramos sem mapa: `uf_nula_outro`.

## Capa incompleta

`mais_tramitacoes = true` na Pesquisa (“há mais tramitações”). Ciência só na primeira raspagem; não implica processo encerrado nem detalhe coletado.

## Datas

Limite analítico de ajuizamento: `DATA_MIN` (1990-01-01) até hoje. Fora da faixa: excluído de **séries**, **não** apagado no banco.

Ajuizamento ≠ data de coleta (`coletado_em` / `atualizado_em`). Crescimento de ajuizamentos no gráfico **não** é, sozinho, crescimento do contencioso: pode ser viés de quando a pesquisa rodou. Sazonalidade e anomalias ficam para o Ciclo 5.

## Consignado

Regra **em vigor** (não alterada): `assunto ILIKE '%consignad%'`.

Comparar com TPU `(11806)` via `CapaAnalise.auditoria_consignado()`. Qualquer mudança de regra exige comparação lado a lado e aprovação.

Participação percentual no recorte é **ocultada** na UI se o filtro já for só consignado (indicador trivial = 100%).

## Divergências no mesmo CNJ

Medição 2026-12-10 (19.094 CNJs compartilhados): divergência de assunto 4; classe 2; UF 0; tribunal 0; ramo 0; órgão 2; ajuizamento 1; último movimento 223; capa incompleta 0.

Não consolidamos no banco nem escolhemos registro canônico. Totais de CNJ único ignoram igualdade de atributos. Assunto/UF/classe nas agregações são da **ocorrência**. Não usar o primeiro/último registro silenciosamente.

## `partes`

Campo de texto da capa. Não classificar polo neste ciclo. Só contagens estruturais (`estrutura_partes`), sem gravar conteúdo em log ou fixture.

## Fora de escopo

`jusbr.detalhe` e `jusbr.movimento` não entram na análise.
