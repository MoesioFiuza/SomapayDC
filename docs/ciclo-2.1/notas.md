# Ciclo 2.1 — notas

## Causa do gráfico geográfico

A escala de cor começava na mesma cor do fundo (`#0B111B`). Barras de UFs com volume menor ficavam invisíveis. O eixo Y não fixava `tickmode`/`categoryarray`, então o rótulo da maior barra (SP) podia desaparecer. A correção usa paleta sequencial com contraste, ticks explícitos, `cliponaxis=False` e rótulos numéricos; as contagens não foram alteradas.

Tema, intervalo temporal e escala do heatmap usam dados já carregados — sem SQL extra.
