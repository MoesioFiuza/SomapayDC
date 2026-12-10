"""Textos dos painéis de ajuda dos gráficos. Siglas sempre por extenso."""

from __future__ import annotations

CNJ = (
    "CNJ",
    "Conselho Nacional de Justiça. O número CNJ identifica o processo no padrão nacional. "
    "O mesmo número em duas instituições não prova polo nem litisconsórcio.",
)
UF = (
    "UF",
    "Unidade Federativa (estado: SP, RJ, MG…). Justiça federal muitas vezes não informa UF; isso não é erro e não é inferido.",
)
TPU = (
    "TPU",
    "Tabela Processual Unificada do CNJ: códigos oficiais de assunto e classe na capa.",
)
IEP = (
    "IEP",
    "Índice de especialização processual: (participação do assunto na instituição) / (participação do mesmo assunto no universo de referência). "
    "IEP = 1: proporcional ao universo. IEP > 1: o assunto pesa mais nesta instituição do que no universo. Não é risco jurídico nem especialização comercial.",
)
QL = (
    "QL",
    "Quociente locacional: compara a participação da UF na instituição com a participação da mesma UF no universo geográfico. "
    "QL = 1: proporcional. QL > 1: a UF pesa mais nesta instituição. Só linhas com UF estadual. Não é taxa por habitante.",
)
HHI = (
    "HHI",
    "Índice de Herfindahl-Hirschman: soma dos quadrados das participações (0–10.000). Perto de 0 = diluído; 10.000 = uma categoria concentra tudo. Não é mercado bancário.",
)
YTD = (
    "YTD",
    "Year to date (acumulado anual equivalente): soma do ano corrente até a data de referência da capa, comparada ao mesmo intervalo do ano anterior. Não é o ano civil completo se a capa ainda não chegou a dezembro.",
)
YOY = (
    "YoY",
    "Year over year (variação interanual): ((volume atual − volume do período equivalente do ano anterior) / volume anterior) × 100. Exige denominador > 0.",
)
MAD = (
    "MAD",
    "Median absolute deviation: desvio absoluto mediano, medida robusta de dispersão. Usada para marcar períodos atípicos sem depender da média, que outliers distorcem.",
)
JACCARD = (
    "Jaccard",
    "Interseção / união de conjuntos de CNJs. Simétrico, entre 0 e 1. Não mede polo nem grupo econômico.",
)
LIFT = (
    "Lift",
    "Frequência observada / frequência esperada se as categorias fossem independentes. Lift = 1: proporcional. > 1: combinação mais frequente que o esperado. Descritivo; não é causalidade nem risco.",
)


def _d(mostra: str, ler: str, porque: str, *siglas) -> dict:
    out = {"mostra": mostra, "ler": ler, "porque": porque}
    if siglas:
        out["siglas"] = list(siglas)
    return out


DICAS: dict[str, dict] = {
    "ranking-exec": _d(
        "Instituições da capa ordenadas por ocorrências processuais ou pela participação no recorte. Banrisul aparece com zero quando não há coleta conhecida.",
        "Quem concentra o volume monitorado neste recorte. Não é participação de mercado nem ranking de risco. A participação usa ocorrências da instituição / ocorrências do recorte. Clique filtra a instituição.",
        "Com poucas instituições, a lista ranqueada com barras relativas compara magnitudes sem distorcer fatias. Um gráfico de pizza falharia com instituição sem coleta e sugeriria um ‘todo’ de mercado que esta capa não representa.",
        CNJ,
    ),
    "graf-mapa": _d(
        "Ocorrências com UF estadual preenchida na capa. Justiça federal sem UF não entra e não é inferida.",
        "Onde os registros monitorados se concentram no território. Cor mais intensa é mais volume na capa, não taxa por habitante nem litigiosidade nacional. Clique aplica o filtro de UF. O modo Ranking mostra UFs de baixo volume que somem na escala de cor.",
        "O mapa coroplético preserva vizinhança e o recorte geográfico brasileiro. Barras horizontais no modo Ranking tornam estados pequenos comparáveis.",
        UF,
    ),
    "graf-assuntos": _d(
        "Os N assuntos com mais ocorrências no recorte. A participação percentual usa o total de assuntos do recorte, não a soma das barras visíveis.",
        "Quais temas predominam na capa. Clique filtra o assunto. Reduzir 20 → 8 corta só o que aparece; o denominador da % permanece o universo do recorte.",
        "Barras horizontais acomodam os nomes longos da TPU e comparam volumes. Um pizza sugeriria que o Top N soma o recorte inteiro, o que não é verdade.",
        TPU,
        ("Top N", "Só as N categorias com mais volume. A % continua usando o total do recorte, não a soma dessas N barras."),
    ),
    "graf-tempo": _d(
        "Quantidade de ajuizamentos por ano civil na capa. Os botões 3, 5 e 10 anos alteram só a janela deste gráfico. O filtro global de ajuizamento (barra superior) recorta toda a dashboard.",
        "O ritmo de entrada dos processos monitorados. Não é crescimento comprovado da litigiosidade nacional nem histórico de coletas. Data de ajuizamento ≠ data de coleta.",
        "Série anual é o formato natural para tendência e rupturas no tempo. Janelas curtas evitam comprimir décadas numa tela; o modo Histórico existe para quem precisa da série longa.",
        ("Ajuizamento", "Data em que o processo foi proposto na Justiça, na capa. Não é a data em que o registro foi coletado."),
    ),
    "graf-heatmap": _d(
        "Ocorrências processuais em cada combinação instituição × UF estadual. Linear e logarítmica mudam só a escala de cor; o número no hover é o mesmo.",
        "Onde cada instituição aparece com mais registros na capa. Clique filtra instituição e UF juntos. A escala log revela estados menores ofuscados por SP e similares. Sem UF federal inferida.",
        "O heatmap compacta duas dimensões categóricas numa grade. Barras agrupadas estouram com 8 instituições × dezenas de UFs.",
        UF,
        ("Heatmap", "Mapa de calor: cada célula é uma combinação; a cor indica o volume."),
    ),
    # Instituições
    "inst-perfil-uf": _d(
        "Ocorrências da instituição selecionada por UF estadual preenchida na capa.",
        "Onde esta instituição aparece na capa. Clique não filtra sozinho; use Geografia para o mapa. Federal sem UF fica de fora.",
        "Barras horizontais comparam estados com rótulos curtos. Um mapa nesta seção repetiria Geografia.",
        UF,
        CNJ,
    ),
    "inst-perfil-ass": _d(
        "Assuntos com mais ocorrências desta instituição no recorte.",
        "Quais temas predominam no perfil. A % usa o total de assuntos da instituição no recorte, não só as barras visíveis.",
        "Ranking em barras acomoda nomes longos da TPU. Pizza sugeriria que o Top N é 100% do perfil.",
        TPU,
        CNJ,
    ),
    "inst-perfil-cls": _d(
        "Classes processuais (TPU) com mais ocorrências desta instituição.",
        "Classe descreve o tipo do feito na capa (procedimento), não se o processo está ativo ou encerrado.",
        "Barras para comparar volumes com rótulos oficiais longos.",
        TPU,
    ),
    "inst-perfil-ramo": _d(
        "Distribuição das ocorrências da instituição por ramo da Justiça (estadual, federal, trabalhista etc.).",
        "Em qual ramo a capa desta instituição se concentra. Ramo ausente aparece separado, não é imputado.",
        "Poucas categorias: barras (ou pizza, se o gráfico empilhar) comparam ramos sem mapa.",
    ),
    "inst-perfil-tempo": _d(
        "Ajuizamentos por ano civil nas ocorrências desta instituição.",
        "Ritmo de entrada na capa, não crescimento da litigiosidade nacional. Data de ajuizamento ≠ data de coleta.",
        "Série anual é o formato natural para tendência. Zoom permite olhar janelas longas.",
        ("Ajuizamento", "Data em que o processo foi proposto, segundo a capa."),
    ),
    "inst-cmp-vol": _d(
        "Ocorrências e consignado lado a lado para 2 a 4 instituições escolhidas.",
        "Compare volumes absolutos, não shares de mercado. Consignado = assunto contendo 'consignad', não valor financeiro.",
        "Barras agrupadas deixam as instituições na mesma escala visual.",
        CNJ,
    ),
    "inst-cmp-tempo": _d(
        "Série de ajuizamentos das instituições comparadas, no mesmo recorte.",
        "Diferenças de cobertura histórica não são crescimento comprovado. Sem interpolar anos vazios.",
        "Linhas (ou barras agrupadas no tempo) mostram evolução conjunta.",
    ),
    "inst-cmp-ass": _d(
        "Principais assuntos das instituições selecionadas, no mesmo recorte.",
        "Perfis parecidos não significam os mesmos CNJs. Cada barra é ocorrência daquela instituição naquele assunto.",
        "Barras agrupadas ou empilhadas comparam misturas sem heatmap de IEP (isso fica na seção seguinte).",
        TPU,
        CNJ,
    ),
    "inst-iep-heat": _d(
        "IEP de cada par instituição × assunto no universo de referência (omite filtros de instituição, assunto e consignado; preserva ramo, período e UF).",
        "Célula quente = o assunto pesa mais na instituição do que no universo. IEP = 1 é proporcionalidade, não 'normalidade jurídica'. Volume pequeno (< 30) é instável.",
        "Heatmap divergente centrado em 1 compacta duas dimensões. Barras não mostram o desvio relativo ao universo.",
        IEP,
        TPU,
    ),
    "inst-iep-disp": _d(
        "Cada ponto é um par instituição × assunto: volume no eixo X, IEP no Y.",
        "Canto superior direito: assunto frequente e relativamente concentrado na instituição. Esquerda: amostra pequena — IEP extremo pode ser ruído.",
        "Dispersão revela o trade-off volume × especialização que o heatmap esconde.",
        IEP,
    ),
    # Geografia
    "geo4-mapa": _d(
        "Volume (ou o modo escolhido) por UF estadual. Modos: ocorrências, participação geográfica, consignado, proporção de consignado ou QL de uma instituição.",
        "Cor mais intensa = mais do indicador na capa, não litigiosidade por habitante. Clique filtra a UF. Federal sem UF não entra. QL exige escolher a instituição.",
        "Mapa coroplético preserva o território. O modo Ranking existe porque UFs pequenas somem na escala de cor.",
        UF,
        QL,
        CNJ,
    ),
    "geo4-inst": _d(
        "Instituições com ocorrências na UF do recorte (estado clicado ou filtro global).",
        "Quem concentra o volume neste estado na capa. Banrisul sem coleta não inventa barra.",
        "Barras comparam poucas instituições no recorte estadual.",
        UF,
        CNJ,
    ),
    "geo4-ass": _d(
        "Assuntos com mais ocorrências no estado do recorte.",
        "Temas da capa naquele território. % usa o total estadual do recorte, não só as barras.",
        "Barras horizontais para nomes TPU longos.",
        TPU,
        UF,
    ),
    "geo4-tempo": _d(
        "Ajuizamentos por ano nas ocorrências com a UF do recorte.",
        "Entrada na capa naquele estado. Não é série da Justiça estadual oficial.",
        "Série anual para tendência local.",
        UF,
    ),
    "geo4-cmp-vol": _d(
        "Ocorrências das 2 a 4 UFs selecionadas, no mesmo recorte de filtros globais.",
        "Compare estados escolhidos, não o Brasil inteiro. Sem taxa por habitante.",
        "Barras agrupadas alinham as UFs na mesma escala.",
        UF,
    ),
    "geo4-cmp-cons": _d(
        "Ocorrências de consignado (assunto com 'consignad') nas UFs comparadas.",
        "Não é saldo financiado nem ticket. Recorte já só consignado torna a comparação trivial.",
        "Barras para o mesmo conjunto de estados do volume.",
        UF,
    ),
    "geo4-heat": _d(
        "Grade instituição × UF. O modo escolhe o número na cor: volume, % na instituição, % na UF ou QL.",
        "Hover traz o absoluto e o índice. % na instituição não soma 100% no Brasil se houver UF vazia. QL omite filtros de instituição e UF no universo de referência.",
        "Heatmap é a única forma compacta de 8 instituições × dezenas de estados.",
        UF,
        QL,
        ("Heatmap", "Mapa de calor: cor = magnitude da métrica na célula."),
    ),
    # Temporal
    "tmp-serie": _d(
        "Ocorrências (instituição × CNJ) por período de ajuizamento na granularidade da página (ano/mês).",
        "Clique inspeciona o período só nesta página; não altera o filtro global. 3/5/10 anos de outros gráficos não valem aqui. Ajuizamento ≠ coleta.",
        "Série temporal é o formato para tendência e rupturas.",
        CNJ,
        ("Ocorrência", "Linha instituição + processo. O mesmo CNJ em dois bancos conta duas vezes."),
    ),
    "tmp-ytd": _d(
        "Acumulado do ano corrente até a data de referência da capa versus o mesmo intervalo do ano anterior, por instituição ou total.",
        "Se a capa vai até outubro, compara jan–out com jan–out do ano passado — não o ano civil fechado. Denominador zero = indisponível, não zero.",
        "Barras emparelhadas tornam o equivalente anual visível sem fingir dezembro.",
        YTD,
    ),
    "tmp-rank-cresc": _d(
        "Variação percentual interanual das instituições com volume anterior calculável.",
        "Crescimento alto em base pequena é frágil. Não é ranking de risco. Instituição sem o período anterior some da lista.",
        "Ranking ordena a métrica YoY; um mapa não se aplica a instituições.",
        YOY,
    ),
    "tmp-quad": _d(
        "Cada instituição: volume no período (X) versus crescimento YoY (Y). Tamanho do ponto = consignado no período. Limiar de volume = mediana das que têm variação.",
        "Quadrante alto-e-grande: volume relevante e variação alta. Pontos à esquerda do limiar são amostra pequena. Não é risco jurídico.",
        "Dispersão mostra o trade-off volume × variação que o ranking esconde.",
        YOY,
        CNJ,
    ),
    "tmp-saz-heat": _d(
        "Ocorrências por ano civil completo × mês do calendário.",
        "Anos incompletos não entram, para não enviesar dezembro. Célula quente = mês forte naquele ano na capa, não sazonalidade nacional comprovada.",
        "Heatmap ano×mês é o padrão para padrão intra-anual.",
        ("Sazonalidade", "Padrão que se repete em meses do calendário. Aqui é descritivo da capa, não modelo estatístico."),
    ),
    "tmp-saz-mes": _d(
        "Média de ocorrências de cada mês do calendário, só com anos civis completos.",
        "Janeiro alto aqui é média dos janeiros completos na capa. Não projeta o próximo ano.",
        "Barras de 12 meses resumem o heatmap numa leitura executiva.",
    ),
    "tmp-saz-serie": _d(
        "Série temporal com períodos marcados como atípicos pelo escore MAD (limiar 3,5).",
        "Atípico = longe da mediana robusta, não 'erro de dado' nem 'pico de litigiosidade'. Preferência: mesmo mês civil com ≥4 anos; senão demais meses completos.",
        "A série mostra o contexto; os pontos destacados são o alerta descritivo.",
        MAD,
    ),
    "tmp-ass-heat": _d(
        "Principais assuntos × períodos de ajuizamento. A % usa o total do recorte no período, não só os assuntos visíveis.",
        "Um assunto que 'cresce' pode ser só o recorte mudando. Top N não altera o denominador.",
        "Heatmap compacta assunto e tempo; linhas demais ficariam ilegíveis.",
        TPU,
    ),
    "tmp-uf-heat": _d(
        "UFs estaduais × períodos de ajuizamento.",
        "Estados sem UF na capa não entram. Intensidade = volume na capa, não população.",
        "Heatmap para duas dimensões categóricas no tempo.",
        UF,
    ),
    "tmp-uf-mapa": _d(
        "Variação percentual do volume por UF entre períodos comparáveis.",
        "UF sem denominador no período anterior fica indisponível. Não é mapa de crescimento econômico.",
        "Mapa comunica o território da variação; o heatmap ao lado guarda o absoluto.",
        UF,
        YOY,
    ),
    "tmp-mov-faixas": _d(
        "Processos em faixas de recência do último movimento (data de referência da capa − último movimento válido).",
        "Sem movimento recente ≠ processo encerrado. Ausência de movimento é outra categoria, não zero dias.",
        "Barras empilhadas ou agrupadas por faixa: poucas categorias ordinais.",
        ("Recência", "Há quanto tempo (em dias) o último movimento da capa está da data de referência da base."),
    ),
    "tmp-mov-inst": _d(
        "Mediana de dias entre ajuizamento e último movimento, por instituição, só com as duas datas válidas.",
        "Não é duração total do processo nem tempo até o trânsito em julgado. Mediana resiste a extremos.",
        "Barras comparam instituições na mesma métrica robusta.",
        ("Mediana", "Valor do meio quando se ordenam os casos. Metade está abaixo, metade acima."),
    ),
    # Processos
    "proc-p-ass": _d(
        "Assuntos com mais ocorrências no recorte. A participação usa todas as ocorrências com assunto, não só as barras.",
        "Clique filtra o assunto nos filtros da página. Reduzir Top N não muda o denominador da %.",
        "Barras horizontais para rótulos TPU longos. Pizza mentiria o 100%.",
        TPU,
        CNJ,
    ),
    "proc-p-cls": _d(
        "Classes processuais (código e nome TPU) com mais ocorrências.",
        "Classe ≠ situação (ativo/encerrado). Clique filtra a classe localmente quando o gráfico for clicável.",
        "Barras para comparação de volume.",
        TPU,
    ),
    "proc-p-ramo": _d(
        "Ocorrências por ramo da Justiça no recorte.",
        "Estadual, federal, trabalhista etc. segundo a capa. Ramo vazio não é imputado.",
        "Poucas fatias: barras (ou donut) sem mapa.",
        CNJ,
    ),
    "proc-p-trib": _d(
        "Tribunais com mais ocorrências no recorte.",
        "Tribunal da capa, não 'vara mais lenta'. Top N visível; o resto existe no recorte.",
        "Barras horizontais para siglas de tribunal.",
    ),
    "proc-p-inst": _d(
        "Composição de assuntos (ou categorias) dentro de cada instituição. Cada ocorrência tem um assunto; as barras da instituição somam 100% das ocorrências dela.",
        "Compare misturas, não os mesmos processos. Instituição sem coleta não entra.",
        "Barras 100% empilhadas tornam perfis comparáveis apesar de volumes diferentes.",
        TPU,
        CNJ,
    ),
    "proc-p-simfig": _d(
        "Similaridade de cosseno entre vetores de participação de assuntos das instituições.",
        "Cosseno alto = perfis parecidos. Não significa CNJs em comum (isso é Jaccard em Cruzamentos). Instituição sem perfil preenchido fica de fora; Banrisul não vira vetor de zeros.",
        "Heatmap 0–1 entre pares. Dendrograma viria no agrupamento de Cruzamentos.",
        ("Cosseno", "Produto escalar dos vetores de participação dividido pelo produto das normas. 1 = mesma direção; 0 = nada em comum nas categorias."),
        CNJ,
    ),
    "proc-a-rank": _d(
        "Ranking de assuntos do recorte. O % usa o total do recorte, não o Top N visível.",
        "Subir no ranking é mais ocorrências neste recorte, não 'assunto mais grave'.",
        "Barras + tabela ao lado: o gráfico ordena, a tabela detalha.",
        TPU,
    ),
    "proc-a-inst": _d(
        "Heatmap ou cruzamento assunto × instituição em ocorrências.",
        "O mesmo CNJ em duas instituições conta nas duas colunas. Não some CNJs distintos entre categorias sobrepostas como se fossem exclusivos.",
        "Heatmap compacta o cruzamento.",
        TPU,
        CNJ,
    ),
    "proc-a-uf": _d(
        "Assunto × UF estadual. Só registros com UF preenchida.",
        "Federal sem UF não entra. Clique na célula quando houver drill.",
        "Heatmap para duas dimensões.",
        TPU,
        UF,
    ),
    "proc-a-trib": _d(
        "Assunto × tribunal.",
        "Tribunal da capa. Órgão julgador é mais fino e aparece na aba Tribunais.",
        "Heatmap; Top N evita milhares de células.",
        TPU,
    ),
    "proc-a-serie": _d(
        "Evolução anual dos principais assuntos do recorte.",
        "Assunto que some da série pode ter caído do Top N, não ter zerado na base.",
        "Linhas no tempo para os N maiores; mais linhas ilegíveis.",
        TPU,
    ),
    "proc-a-sun": _d(
        "Hierarquia TPU (folha → ramos) quando a cadeia de códigos existe no texto do assunto.",
        "Se a capa não traz a cadeia, o gráfico fica vazio — não é erro de filtro. Não inventa níveis.",
        "Sunburst (anéis) é o formato para hierarquia; barras perdem o pai/filho.",
        TPU,
        ("Sunburst", "Gráfico em anéis concêntricos: o centro é a raiz da cadeia TPU, as bordas são as folhas."),
    ),
    "proc-a-iep": _d(
        "IEP instituição × assunto no universo de referência (omite instituição, assunto e consignado; preserva ramo, período e UF). Escala bruta, centrada em 1, sem log.",
        "IEP = 1 proporcional. Volume < 30 na célula ou no assunto: tratar como frágil. Não é risco.",
        "Heatmap divergente em 1. Log distorceria o significado de 1.",
        IEP,
        TPU,
    ),
    "proc-a-disp": _d(
        "Volume × IEP por par instituição–assunto.",
        "Alto IEP com pouco volume = especialização aparente em amostra pequena.",
        "Dispersão complementa o heatmap.",
        IEP,
    ),
    "proc-c-rank": _d(
        "Ranking das classes processuais (TPU) com mais ocorrências no recorte. A participação usa o total de classes do recorte, não só as barras visíveis.",
        "Classe descreve o tipo de procedimento na capa (ex.: procedimento comum), não se o processo está ativo, julgado ou encerrado. Subir no ranking é mais volume neste recorte.",
        "Barras horizontais ordenam volumes com rótulos oficiais longos. Pizza sugeriria que o Top N é 100% das classes.",
        TPU,
    ),
    "proc-c-inst": _d(
        "Cruzamento classe × instituição em ocorrências da capa.",
        "O mesmo CNJ em duas instituições conta nas duas colunas. Não some categorias sobrepostas como se fossem exclusivas.",
        "Heatmap compacta duas dimensões categóricas; barras agrupadas estouram com muitas classes e instituições.",
        TPU,
        CNJ,
    ),
    "proc-c-uf": _d(
        "Cruzamento classe × UF estadual. Só registros com UF preenchida na capa.",
        "Justiça federal sem UF não entra e não é inferida. Célula vazia = combinação ausente neste recorte, não 'zero jurídico nacional'.",
        "Heatmap para duas dimensões. Mapa só faria sentido na dimensão UF, perdendo a classe.",
        TPU,
        UF,
    ),
    "proc-c-trib": _d(
        "Cruzamento classe × tribunal da capa, limitado ao Top N de cada eixo.",
        "Tribunal ≠ órgão julgador (vara). O Top N corta o que aparece; o resto existe no recorte.",
        "Heatmap com limite de células. Sem Top N a grade fica ilegível.",
        TPU,
    ),
    "proc-c-serie": _d(
        "Ajuizamentos ao longo do tempo para as principais classes do recorte.",
        "Uma classe que some da série pode ter saído do Top N, não ter zerado na base. Data de ajuizamento ≠ data de coleta.",
        "Linhas no tempo mostram tendência conjunta. Mais de ~10 séries ficam ilegíveis.",
        TPU,
    ),
    "proc-c-heat": _d(
        "Assunto × classe. Modos: volume, % no assunto, % na classe, % no recorte. Denominador explícito no modo.",
        "% no assunto só soma 100% se cada ocorrência tiver uma classe. Não é módulo de processos compartilhados.",
        "Heatmap com modo selecionável. Venn não escala.",
        TPU,
    ),
    "proc-t-ramo": _d(
        "Ocorrências por ramo da Justiça (estadual, federal, trabalhista etc.) no recorte da aba.",
        "Clique filtra localmente o drill (tribunais e órgãos abaixo). Ramo vazio não é imputado. Não infere município nem UF federal.",
        "Poucas categorias: barras (ou donut) comparam ramos sem mapa.",
    ),
    "proc-t-trib": _d(
        "Tribunais com mais ocorrências no recorte atual da aba (já restrito ao ramo clicado, se houver).",
        "Clique aprofunda para órgãos julgadores. Não é ranking de produtividade, celeridade nem qualidade da prestação jurisdicional.",
        "Barras horizontais para siglas de tribunal.",
    ),
    "proc-t-org": _d(
        "Órgãos julgadores (varas, turmas etc.) no recorte. Cardinalidade alta: só o Top N cabe no gráfico.",
        "Nome do órgão como veio na capa — grafias distintas do mesmo juízo não são unificadas. Não infere comarca nem município federal.",
        "Barras com limite. Heatmap de milhares de órgãos seria ilegível.",
    ),
    "proc-t-inst": _d(
        "Cruzamento tribunal × instituição em ocorrências da capa.",
        "O mesmo CNJ em duas instituições conta nas duas colunas. Clique na célula quando a investigação estiver ligada.",
        "Heatmap compacta o cruzamento. Barras agrupadas não cabem com dezenas de tribunais.",
        CNJ,
    ),
    "proc-t-ass": _d(
        "Assuntos TPU que mais aparecem em cada tribunal visível (Top).",
        "Predominante neste recorte, não 'especialidade oficial' nem competência privativa do tribunal.",
        "Barras ou heatmap compacto para comparar misturas entre tribunais.",
        TPU,
    ),
    "proc-t-cls": _d(
        "Classes TPU predominantes por tribunal, no mesmo recorte da aba.",
        "Leitura equivalente ao gráfico de assuntos, na dimensão classe. Classe ≠ resultado do processo.",
        "Barras ou heatmap para comparar o tipo de feito por tribunal.",
        TPU,
    ),
    "proc-t-serie": _d(
        "Ajuizamentos ao longo do tempo para os principais tribunais do recorte.",
        "Cobertura histórica desigual (instituição que entrou tarde na coleta) não é crescimento do tribunal. Ajuizamento ≠ coleta.",
        "Série temporal com cor por tribunal. Zoom para janelas longas.",
    ),
    "inst-cr": _d(
        "CR3, CR5 e HHI das ocorrências processuais entre as instituições do recorte (tabela acima).",
        "CR alto = poucas instituições concentram o volume da capa. HHI perto de 10.000 = ainda mais concentrado; perto de 0 = diluído. Não é mercado bancário nem risco jurídico.",
        "Três números executivos resumem concentração sem repetir a tabela de ranking.",
        ("CR3", "Soma das ocorrências das 3 instituições com mais volume, dividida pelo total do recorte."),
        ("CR5", "O mesmo para as cinco instituições com mais volume."),
        HHI,
    ),
    # Cruzamentos
    "cruz-s-mult": _d(
        "Quantos processos únicos (CNJs) aparecem em 1, 2, 3… instituições neste universo. Categorias com zero não são inventadas.",
        "Clique na barra lista os CNJs. 1 = exclusivos neste universo; 2+ = compartilhados. Ocorrências adicionais ≠ quantidade de compartilhados.",
        "Barras da multiplicidade observada. Venn não escala além de 2–3 conjuntos.",
        CNJ,
        ("Universo", "Recorte atual (filtros, inclusive instituição) ou referência institucional (sem filtro de instituição). O modo está nos chips da página."),
    ),
    "cruz-s-heat": _d(
        "Matriz instituição × instituição: quantidade de CNJs em comum (ou Jaccard, sobreposição, A→B). Diagonal fora da escala de cor.",
        "Clique na célula abre os processos em comum. Jaccard e coeficiente de sobreposição são simétricos; A→B não é. Banrisul sem coleta não gera célula.",
        "Heatmap com diagonal omitida para a cor refletir interseções, não o volume total da instituição.",
        JACCARD,
        (
            "Sobreposição",
            "Coeficiente I / min(|A|,|B|): fração do conjunto menor que também está no outro.",
        ),
        CNJ,
    ),
    "cruz-s-recon": _d(
        "Conferência aritmética do universo: exclusivos + compartilhados = processos únicos. Também lembra que datas divergentes do mesmo CNJ não são fundidas.",
        "Se a soma não fecha, há erro de invariante (listado no texto). Ocorrências adicionais não entram nesta conta — únicos não se somam com linhas extras.",
        "Painel de auditoria ao lado do gráfico de multiplicidade, para não ler o histograma sem o denominador.",
        CNJ,
        ("Universo", "Recorte atual ou referência institucional, conforme o chip no topo da página."),
    ),
    "cruz-s-pares": _d(
        "Tabela de todos os pares com CNJs em comum: volumes de A e B, interseção, união, Jaccard, sobreposição e as duas direções A→B e B→A.",
        "Jaccard = interseção/união (simétrico). Sobreposição = interseção / menor conjunto (simétrico). A→B = interseção / |A| (não é simétrico). Clique nas colunas para ordenar. Banrisul sem coleta não gera par.",
        "A matriz de calor mostra a mesma métrica visualmente; a tabela entrega os números exatos e as quatro medidas lado a lado.",
        JACCARD,
        CNJ,
        ("A→B", "Fração dos processos de A que também estão em B. 0,04 em Daycoval→Safra não é o mesmo que Safra→Daycoval."),
        ("Sobreposição", "Interseção / min(|A|,|B|): quanto do conjunto menor está no outro."),
    ),
    "cruz-s-combo": _d(
        "Combinações exclusivas de 3 ou mais instituições: o CNJ aparece exatamente naquele conjunto, neste universo. Limite das combinações mais frequentes; o denominador do universo não muda.",
        "Clique investiga os processos. Isso não é interseção inclusiva (que ainda poderia estar em outras instituições).",
        "Barras (UpSet-like). Venn com muitas instituições é ilegível.",
        CNJ,
        ("Interseção exclusiva", "Presente exatamente nessas instituições, nenhuma a mais neste universo."),
    ),
    "cruz-r-painel": _d(
        "Detalhe da instituição clicada na rede: processos únicos e lista de vizinhos (em comum e Jaccard).",
        "Clique em um nó do grafo para preencher. Sem clique, o painel só instrui. Instituição sem coleta não aparece.",
        "O grafo mostra a forma; o painel lista as conexões com números.",
        JACCARD,
        CNJ,
    ),
    "cruz-r-grafo": _d(
        "Rede: nó = instituição (tamanho = processos únicos); linha = processos em comum (espessura = métrica escolhida: em comum, Jaccard ou sobreposição).",
        "Clique no nó destaca conexões. Sem aresta artificial. Banrisul sem coleta não entra. Zoom e pan não recalculam SQL.",
        "Grafo circular Plotly. Cytoscape/NetworkX não foram adicionados: a arquitetura já é Dash+Plotly.",
        JACCARD,
        CNJ,
    ),
    "cruz-m-met": _d(
        "Texto do cruzamento predefinido: universo, granularidade (ocorrências), Top N e a métrica do chip (n, % linha, % coluna, % total, lift ou resíduo).",
        "Top N corta o que aparece no heatmap; o denominador de % do total continua sendo o universo. Lift = IEP nesta tabela. N < 30 é frágil.",
        "Legenda obrigatória antes de ler as cores do heatmap.",
        LIFT,
        IEP,
    ),
    "cruz-m-heat": _d(
        "Cruzamento predefinido (ex.: instituição × assunto) em ocorrências, ou % / lift conforme o chip.",
        "Top N corta células visíveis; % do total usa o denominador do universo. Categorias não mutuamente exclusivas entre instituições.",
        "Heatmap é o formato padrão de contingência de duas dimensões.",
        TPU,
        UF,
        LIFT,
        IEP,
    ),
    "cruz-m-lift": _d(
        "Lift (IEP nesta tabela) ou resíduo de Pearson (O−E)/√E, descritivo.",
        "Observações não são independentes (CNJ compartilhado). Sem p-valor. Amostra < 30: frágil. Não é risco.",
        "Heatmap divergente em 1 (lift) ou em 0 (resíduo).",
        LIFT,
        IEP,
        ("Resíduo de Pearson", "(observado − esperado) / raiz(esperado). Sinal positivo = acima do esperado. Exploratório."),
    ),
    "cruz-m-sankey": _d(
        "Distribuição categórica das ocorrências Instituição → assunto (Top N) → UF (Top N).",
        "Não é fluxo financeiro, tramitação nem transferência de processos. Totais seguem ocorrências, não CNJs únicos (o mesmo processo pode ramificar se estiver em várias instituições).",
        "Sankey mostra caminhos categóricos; heatmap só faz dois eixos.",
        UF,
        TPU,
        ("Sankey", "Diagrama de fluxos entre categorias. A largura da faixa é o volume representado."),
    ),
    "cruz-si-div": _d(
        "HHI, entropia e N efetivo da distribuição de ocorrências da dimensão do perfil (assunto, classe, UF ou ano) no universo.",
        "Mede diversificação do universo, não de uma instituição isolada. Não é diversificação financeira nem de portfólio.",
        "Um número-resumo da dispersão categórica, complementar à matriz de cosseno.",
        HHI,
    ),
    "cruz-si-grp": _d(
        "Agrupamento exploratório: instituições cujo cosseno de perfil é ≥ 0,55 entram no mesmo grupo.",
        "Limiar fixo e descritivo. Grupo parecido ≠ os mesmos CNJs, ≠ grupo econômico, ≠ risco. Banrisul sem vetor não entra.",
        "A matriz mostra todos os pares; os grupos só destacam os mais parecidos.",
        ("Cosseno", "Similaridade de direção entre vetores de participação."),
    ),
    "cruz-si-tab": _d(
        "Tabela de pares: cosseno, distância de Jensen-Shannon (JS) e volumes de cada instituição no perfil.",
        "Cosseno alto e JS baixo = perfis parecidos. Distinto de Jaccard de CNJs (aba Sobreposição).",
        "Números exatos da matriz de similaridade.",
        ("JS", "Jensen-Shannon: distância entre duas distribuições. 0 = iguais; cresce quando divergem."),
        ("Cosseno", "Similaridade de direção dos vetores de participação."),
    ),
    "cruz-si-heat": _d(
        "Cosseno entre vetores de participação (assuntos, classes, UF ou ano, conforme o chip).",
        "Perfil parecido ≠ CNJs em comum. Vetor vazio (sem coleta) é indisponível, não zero.",
        "Matriz 0–1. Jensen-Shannon na tabela é complemento, não distância de CNJs.",
        ("Cosseno", "Similaridade de direção entre dois vetores de participação."),
        ("JS", "Distância de Jensen-Shannon: compara duas distribuições de probabilidade. Aqui é complementar ao cosseno."),
        CNJ,
    ),
    "cruz-e-met": _d(
        "Conferência do construtor: dimensões, métrica e Top N escolhidos na allowlist (sem SQL livre).",
        "Dimensões iguais não rodam. % usa o total do universo, não só as células visíveis.",
        "Deixa explícito o que o gráfico abaixo está calculando.",
    ),
    "cruz-e-tab": _d(
        "Tabela das células do construtor (as mesmas do gráfico, em números).",
        "Top N limita linhas visíveis. Exportar CSV usa estes agregados, não a capa linha a linha.",
        "Complemento tabular do heatmap/barras/treemap.",
        CNJ,
    ),
    "cruz-e-fig": _d(
        "Resultado do construtor: dimensões e métrica da allowlist (sem SQL livre). Top N limita células; o denominador de % é o total do universo.",
        "Combinação inválida (dimensões iguais) não roda. V de Cramér e p-valores não aparecem: independência falha com CNJs compartilhados.",
        "O tipo (heatmap, barras, treemap, tabela) segue a escolha do construtor.",
        LIFT,
        CNJ,
    ),
    # Qualidade
    "qual-p-regras": _d(
        "Ocorrências que disparam cada regra do catálogo de qualidade (não CNJs únicos). Um registro pode violar várias regras.",
        "Barra longa = mais linhas afetadas, não 'pior instituição'. Clique na auditoria para ver exemplos. Sem nota global de confiabilidade jurídica.",
        "Barras horizontais comparam regras heterogêneas; um único índice composto foi evitado de propósito.",
        CNJ,
        ("Regra", "Identificador estável (ex.: Q-CNJ-FMT) com dimensão, classificação e denominador documentados."),
    ),
    "qual-c-bar": _d(
        "Completude por campo: preenchidos aplicáveis / aplicáveis. Não aplicável (ex.: UF em ramo federal) fica fora do denominador.",
        "Campo preenchido ≠ campo válido. Valor da causa não existe nesta capa.",
        "Barras por campo; empilhado ao lado separa ausente vs não aplicável.",
        UF,
        TPU,
    ),
    "qual-c-stack": _d(
        "Cada campo: preenchido, ausente e não aplicável.",
        "Não aplicável não é falha de coleta. Somar ausente + N/A como 'problema' distorce.",
        "Barras empilhadas 100% mostram a composição do denominador.",
    ),
    "qual-c-heat": _d(
        "Instituição × campo: completude, ausentes ou inválidos, conforme o chip. Clique leva à auditoria.",
        "Verde = mais completo. Amarelo/laranja = mais ausência. Cinza = não aplicável ou sem coleta. Vermelho não marca ausência conhecida (evita 'alarme de risco').",
        "Heatmap para ver padrão institucional. Ranking ao lado detalha uma métrica.",
        CNJ,
    ),
    "qual-c-disp": _d(
        "Volume de ocorrências (eixo X em log) × % de capa incompleta.",
        "Canto superior direito: muita linha e muita ausência — prioridade de coleta, não de 'risco jurídico'. Banrisul sem coleta não vira 100% incompleto fictício.",
        "Dispersão log no X porque os volumes vão de zero a centenas de milhares.",
        ("Capa incompleta", "Indicador mais_tramitacoes verdadeiro na linha. Não soma as outras regras."),
    ),
    "qual-o-idade": _d(
        "Distribuição da idade de coletado_em (quando o registro entrou nesta capa), não do último movimento nem do ajuizamento.",
        "Coleta antiga ≠ processo parado. Periodicidade esperada da coleta não está nesta base; não afirmar atraso.",
        "Histograma ou barras por faixa de idade da coleta.",
        ("coletado_em", "Carimbo de quando a linha foi gravada na capa local."),
    ),
}


def dica(graph_id: str) -> dict | None:
    return DICAS.get(graph_id)


KPI: dict[str, dict] = {
    "kpi-proc": _d(
        "Quantos números CNJ distintos existem no recorte, independentemente de quantas instituições aparecem no mesmo processo.",
        "É o tamanho do conjunto de processos, não o de linhas da capa. Um CNJ em três instituições conta 1 aqui e 3 em ocorrências.",
        "Indicador de cobertura processual do recorte.",
        CNJ,
    ),
    "kpi-vinc": _d(
        "Linhas instituição + processo na capa no recorte.",
        "Se o mesmo CNJ está em duas instituições, há duas ocorrências. Não some com processos únicos.",
        "Denominador natural da maior parte dos gráficos de volume.",
        CNJ,
    ),
    "kpi-mult": _d(
        "CNJs que aparecem em duas ou mais instituições neste recorte.",
        "Associação via pesquisa de CNPJ na capa, não prova polo, litisconsórcio nem grupo econômico.",
        "Resume a sobreposição institucional antes de Cruzamentos.",
        CNJ,
    ),
    "kpi-inst": _d(
        "Quantas das instituições monitoradas têm pelo menos uma ocorrência no recorte.",
        "O cadastro (8) e a existência de coleta na base completa não mudam com filtros. Banrisul sem coleta permanece 0.",
        "Mostra quem de fato entra nos gráficos deste recorte.",
    ),
    "kpi-cons-p": _d(
        "CNJs distintos cujo assunto contém 'consignad' no recorte.",
        "Não é valor da causa nem saldo. Filtro textual do assunto da capa.",
        "Lê o recorte de crédito consignado em processos, não em ocorrências.",
        CNJ,
    ),
    "kpi-cons-v": _d(
        "Ocorrências cujo assunto contém 'consignad'.",
        "O mesmo processo em duas instituições pode contar duas vezes. Não é montante financeiro.",
        "Volume de consignado na unidade das demais barras (ocorrências).",
        CNJ,
    ),
    "kpi-part": _d(
        "Ocorrências de consignado / ocorrências do recorte.",
        "Oculta quando o recorte já é o próprio critério de consignado (evita 100% tautológico).",
        "Participação relativa, não ticket médio (valor da causa não existe nesta capa).",
    ),
    "pk1": _d(
        "CNJs distintos no recorte da página Processos (filtros globais + locais).",
        "Independe de quantas instituições o mesmo número cruza.",
        "Tamanho processual do recorte investigado.",
        CNJ,
    ),
    "pk2": _d(
        "Linhas instituição × CNJ no recorte de Processos.",
        "Compartilhamento institucional infla ocorrências em relação aos únicos.",
        "Denominador dos rankings de assunto, classe e tribunal.",
        CNJ,
    ),
    "pk3": _d(
        "CNJs distintos com assunto contendo 'consignad'.",
        "Não é valor financeiro nem contrato bancário comprovado.",
        "Lê consignado em processos únicos nesta página.",
        CNJ,
    ),
    "pk4": _d(
        "Ocorrências de consignado / ocorrências do recorte de Processos.",
        "Percentual sobre linhas da capa, não sobre CNJs únicos.",
        "Participação relativa do tema consignado.",
    ),
    "pk5": _d(
        "Quantos códigos/nomes de assunto TPU distintos aparecem no recorte.",
        "Cardinalidade, não volume. Um assunto raro conta igual a um massivo.",
        "Diversidade temática da capa, sem índice composto.",
        TPU,
    ),
    "pk6": _d(
        "Quantas classes processuais TPU distintas aparecem no recorte.",
        "Classe ≠ situação do processo. Cardinalidade, não ranking.",
        "Diversidade de tipos de feito.",
        TPU,
    ),
    "pk7": _d(
        "Quantos tribunais distintos constam na capa no recorte.",
        "Tribunal da capa, não 'justiças distintas' nem órgãos (varas).",
        "Abrangência de foros no recorte.",
    ),
    "pk8": _d(
        "Quantos órgãos julgadores distintos (varas, turmas…) constam na capa.",
        "Grafias diferentes do mesmo juízo não são unificadas.",
        "Granularidade abaixo do tribunal.",
    ),
    "pk9": _d(
        "Média das taxas de preenchimento de classe, assunto, tribunal, órgão, ramo, ajuizamento e movimento, entre os registros aplicáveis.",
        "Não é nota de qualidade jurídica nem índice único. Campo preenchido ≠ campo válido.",
        "Sinaliza cobertura dos campos usados nos gráficos desta página.",
    ),
    "ck1": _d(
        "CNJs distintos no universo declarado (recorte atual ou referência institucional).",
        "Universo muda nos chips da página; não mistura os dois modos.",
        "Base dos conjuntos de sobreposição.",
        CNJ,
    ),
    "ck2": _d(
        "CNJs que aparecem em exatamente uma instituição neste universo.",
        "Exclusivo neste universo, não 'processo de uma ponta só' na vida real.",
        "Complemento dos compartilhados.",
        CNJ,
    ),
    "ck3": _d(
        "CNJs em duas ou mais instituições neste universo.",
        "Não prova polo nem relação comercial. Banrisul sem coleta não gera compartilhamento fictício.",
        "Numerador da taxa de compartilhamento.",
        CNJ,
    ),
    "ck4": _d(
        "Compartilhados / processos únicos no universo declarado.",
        "Não é probabilidade de condenação, risco nem sinergia de grupo econômico.",
        "Resume a sobreposição num único percentual.",
        CNJ,
    ),
    "ck5": _d(
        "Linhas instituição × CNJ no universo.",
        "Ocorrências ≥ únicos. A diferença são as 'ocorrências adicionais', não o número de compartilhados.",
        "Volume da capa no mesmo universo da matriz.",
        CNJ,
    ),
    "ck6": _d(
        "Média de instituições distintas por CNJ neste universo.",
        "1,000 = todos exclusivos. Acima de 1 indica compartilhamento médio. Não é 'bancos por cliente'.",
        "Resume a multiplicidade numa média.",
        CNJ,
    ),
    "ck7": _d(
        "Maior número de instituições distintas observadas no mesmo CNJ.",
        "É o máximo da distribuição de multiplicidade, não um alvo nem um erro.",
        "Mostra o extremo da sobreposição.",
        CNJ,
    ),
    "ck8": _d(
        "Instituições com pelo menos um processo no universo.",
        "Sem coleta (n=0) não entra. O cadastro de 8 nomes não muda.",
        "Tamanho do conjunto usado na matriz e no grafo.",
    ),
    "ck9": _d(
        "Ocorrências − processos únicos.",
        "Não é a quantidade de processos compartilhados (use o KPI de compartilhados). É o excesso de linhas gerado por CNJs em mais de uma instituição.",
        "Fecha a conta únicos + adicionais = ocorrências.",
        CNJ,
    ),
    "qk1": _d(
        "Linhas instituição × CNJ avaliadas pelas regras de qualidade neste recorte.",
        "É o denominador das taxas desta página, não CNJs únicos.",
        "Define o universo da auditoria.",
        CNJ,
    ),
    "qk2": _d(
        "CNJs distintos entre os registros avaliados.",
        "Um CNJ compartilhado pode ter qualidade diferente por instituição.",
        "Lê a auditoria em processos, não só em linhas.",
        CNJ,
    ),
    "qk3": _d(
        "Percentual de registros em que mais_tramitacoes não é verdadeiro (capa tratada como completa neste campo).",
        "Completa neste indicador ≠ válida em todas as outras regras.",
        "Complemento das capas incompletas.",
    ),
    "qk4": _d(
        "Registros com mais_tramitacoes verdadeiro.",
        "Não soma as demais regras (CNJ inválido, datas futuras etc.).",
        "Prioridade de coleta de capa, não de 'risco jurídico'.",
    ),
    "qk5": _d(
        "Média da completude dos campos obrigatórios da capa (assunto, classe, tribunal, órgão, ramo, ajuizamento, movimento) nos aplicáveis.",
        "Não é índice composto de qualidade jurídica. Não aplicável (ex.: UF federal) fica fora do denominador.",
        "Resume preenchimento sem misturar regras temporais.",
        TPU,
    ),
    "qk6": _d(
        "Soma das violações confirmadas: datas futuras, movimento antes do ajuizamento, CNJ com formato inválido e UF inválida.",
        "Um registro pode contar mais de uma vez se violar várias regras. Não avalia dígito verificador do CNJ até o botão específico.",
        "Volume de inconsistências objetivas, separado das situações só para investigação.",
        CNJ,
        UF,
    ),
    "qk7": _d(
        "Ajuizamentos anteriores a 1990.",
        "Investigação, não erro automático: pode ser legado, digitação ou processo antigo real.",
        "Separa o que exige olhar humano do que já é inconsistência confirmada.",
    ),
    "qk8": _d(
        "Mesmo denominador de registros avaliados, em ocorrências.",
        "Repete o volume da capa para confrontar com as contagens de regras.",
        "Âncora de escala.",
        CNJ,
    ),
    "qk9": _d(
        "Máximo ajuizamento válido observado na capa deste recorte.",
        "Não é data de coleta (coletado_em) nem último movimento. Recência de movimento é outra aba (Temporal).",
        "Data de referência usada em recência e em regras de 'futuro'.",
    ),
    "qs1": _d(
        "Registros cujo número CNJ falha a máscara/formato esperado.",
        "Não avalia dígito verificador (módulo 97) — isso é o botão à parte no panorama.",
        "Inconsistência confirmada de identificador.",
        CNJ,
    ),
    "qs2": _d(
        "Ajuizamento com data posterior à data de referência da capa.",
        "Pode ser relógio, fuso ou erro de digitação. Tratado como inconsistência temporal confirmada.",
        "Regra Q de ajuizamento futuro.",
    ),
    "qs3": _d(
        "Último movimento com data posterior à data de referência da capa.",
        "Não significa que o processo 'ainda tramita'. É só a data do campo versus a referência.",
        "Regra Q de movimento futuro.",
    ),
    "qs4": _d(
        "Último movimento anterior à data de ajuizamento, ambos preenchidos.",
        "Impossível na linha do tempo processual; inconsistência confirmada. Não infere qual dos dois campos está errado.",
        "Regra Q de ordem temporal.",
    ),
    "qs5": _d(
        "Ajuizamento anterior a 1990.",
        "Investigação, não erro automático.",
        "Fila de conferência, não alarme vermelho automático.",
    ),
    "qs6": _d(
        "UF preenchida que não é código estadual válido.",
        "Federal sem UF não entra aqui (é não aplicável). Nulo em outro ramo é outra conta.",
        "Inconsistência geográfica confirmada.",
        UF,
    ),
    "qs7": _d(
        "CNJs associados a mais de uma instituição — associação legítima da pesquisa por CNPJ.",
        "Não é duplicata de coleta por si só. Duplicata de par instituição×CNJ é o KPI ao lado.",
        "Contexto para divergências entre versões da capa.",
        CNJ,
    ),
    "qs8": _d(
        "CNJs compartilhados em que campos da capa divergem entre instituições, excluindo divergência só de último movimento.",
        "Nenhuma versão é marcada como correta. Clique na auditoria compara lado a lado.",
        "Prioridade de conferência humana.",
        CNJ,
    ),
    "qs9": _d(
        "Pares instituição × CNJ repetidos na carga.",
        "Isso sim é duplicata de linha, distinto de processo compartilhado entre instituições.",
        "Integridade da chave da capa.",
        CNJ,
    ),
    "qo1": _d(
        "Registros com ramo estadual e UF válida / registros com ramo estadual.",
        "Federal sem UF não é erro e não entra no denominador.",
        "Cobertura geográfica só onde a UF é aplicável.",
        UF,
    ),
    "qo2": _d(
        "Registros de ramo federal sem UF — esperado, não aplicável.",
        "Não some com 'UF nula em outro ramo' nem com UF inválida.",
        "Mostra o volume corretamente excluído das taxas estaduais.",
        UF,
    ),
    "qo3": _d(
        "UF nula em ramo que deveria informar estado (não federal).",
        "Ausência, não valor inválido. Investigação de coleta.",
        "Buraco de geografia estadual.",
        UF,
    ),
    "qo4": _d(
        "Registros com coletado_em preenchido / registros avaliados.",
        "Ter data de coleta não afirma que a coleta está 'em dia': a periodicidade esperada não está nesta capa.",
        "Cobertura do carimbo de ingestão.",
    ),
    "qo5": _d(
        "Registros sem coletado_em.",
        "Sem carimbo não se calcula idade da coleta. Não é atraso comprovado.",
        "Complemento da cobertura de coleta.",
    ),
    "qo6": _d(
        "Máximo coletado_em no recorte (quando o registro entrou nesta capa).",
        "Não é último movimento nem ajuizamento. Não afirma atraso operacional.",
        "Âncora temporal da ingestão.",
    ),
    "tmp-vol": _d(
        "Soma da métrica escolhida (ocorrências ou processos únicos) nos períodos visíveis da série.",
        "A granularidade (mês/trimestre/ano) muda o que cada ponto representa, não o recorte global da dashboard.",
        "Volume da janela temporal desta página.",
        CNJ,
    ),
    "tmp-yoy": _d(
        "Variação versus o período equivalente do ano anterior, só com denominador > 0.",
        "Sem base comparável o cartão fica em traço. Não é tendência de litigiosidade nacional.",
        "Crescimento interanual na métrica e granularidade atuais.",
        YOY,
    ),
    "tmp-mom": _d(
        "Variação versus o período imediatamente anterior (MoM), mais média e mediana dos pontos mensais quando a granularidade permite.",
        "Média é puxada por picos; mediana resiste. Lacunas não são interpoladas.",
        "Ritmo de curto prazo, distinto do YoY.",
        ("MoM", "Month over month: variação em relação ao período anterior da mesma série."),
    ),
    "tmp-pico": _d(
        "Período (rótulo da série) com maior volume na janela.",
        "Pico de coleta/ajuizamento na capa, não 'mês mais litigioso do Brasil'.",
        "Localiza o extremo da série.",
    ),
    "tmp-acc": _d(
        "Soma do ano corrente até a data de referência da capa (YTD), com variação versus o mesmo intervalo do ano anterior quando existe base.",
        "Não é o ano civil completo se a capa ainda não chegou a dezembro.",
        "Acumulado anual equivalente.",
        YTD,
    ),
    "tmp-nper": _d(
        "Quantos pontos a série tem na janela (meses, trimestres ou anos, conforme o chip).",
        "Poucos períodos deixam YoY/CAGR frágeis. A data de referência da capa é a âncora, não hoje.",
        "Tamanho amostral temporal.",
    ),
    "tmp-ytd-a": _d(
        "Acumulado da métrica no ano corrente até o corte equivalente à data de referência da capa.",
        "Compare com o cartão do ano anterior só se o corte for o mesmo dia/mês.",
        "Perna atual do YTD.",
        YTD,
    ),
    "tmp-ytd-b": _d(
        "Acumulado do ano anterior no mesmo intervalo de calendário (corte equivalente).",
        "Sem esse espelhamento o YTD mente. Se o status não for ok, a base falta.",
        "Perna de comparação do YTD.",
        YTD,
    ),
    "tmp-ytd-d": _d(
        "Diferença absoluta (e percentual no complemento) entre os acumulados YTD atual e anterior.",
        "Traço quando não há base comparável. Não é CAGR.",
        "Fecha a conta dos dois acumulados.",
        YTD,
    ),
    "tmp-cagr": _d(
        "Taxa composta anual só com anos civis completos e volumes positivos.",
        "Anos parciais, zeros e lacunas impedem o cálculo (status no complemento). Não é projeção.",
        "Crescimento de longo prazo sem misturar YTD incompleto.",
        ("CAGR", "Compound annual growth rate: ((valor final / valor inicial) ^ (1 / anos)) − 1, só em anos civis completos."),
    ),
    "tmp-mov-p50": _d(
        "Mediana, entre as instituições, dos dias entre a data de referência da capa e o último movimento válido.",
        "Exclui datas futuras, anteriores a 1990 e movimento antes do ajuizamento. Recência alta ≠ processo encerrado.",
        "Resumo robusto da recência do movimento.",
        ("Mediana", "Valor do meio na ordenação. Metade dos casos está abaixo, metade acima."),
    ),
    "tmp-mov-p25": _d(
        "Medianas institucionais dos percentis 25, 75 e 90 da recência do último movimento.",
        "Mostra espalhamento: P90 alto com P50 baixo = cauda longa de processos 'parados' na capa, não sentença de mérito.",
        "Três números de dispersão sem histograma.",
        ("P25 / P75 / P90", "Percentis: 25%, 75% e 90% das observações estão abaixo daquele número de dias."),
    ),
    "tmp-mov-int": _d(
        "Mediana institucional dos dias entre ajuizamento e último movimento (ambos válidos).",
        "Não é duração total do processo nem tempo até o trânsito em julgado.",
        "Intervalo interno da capa, distinto da recência até a data de referência.",
    ),
    "tmp-mov-sem": _d(
        "Soma de registros sem movimento e com movimento futuro, no recorte da aba.",
        "Futuro é inconsistência temporal; sem movimento é ausência do campo. Nenhum dos dois prova encerramento.",
        "Dois buracos da série de movimento.",
    ),
    "inst-k-nome": _d(
        "Instituição escolhida no perfil, com o nome curto da capa.",
        "A associação é a pesquisa por CNPJ, não o polo processual comprovado.",
        "Identifica de quem são os gráficos desta seção.",
    ),
    "inst-k-pos": _d(
        "Posição no ranking de ocorrências do recorte e o volume desta instituição.",
        "Participação = ocorrências da instituição / ocorrências do recorte. Não é share de mercado.",
        "Situa o perfil no panorama da tabela acima.",
        CNJ,
    ),
    "inst-k-cnj": _d(
        "Processos únicos desta instituição no recorte, com exclusivos (só ela) e compartilhados (também em outras).",
        "Exclusivo neste recorte, não na vida real. Compartilhado não prova litisconsórcio.",
        "Lê o perfil em CNJs, não só em ocorrências.",
        CNJ,
    ),
    "geo4-perfil": _d(
        "Resumo do recorte geográfico atual: volume com UF estadual, processos únicos, instituições e UFs. Com uma UF clicada, vira o perfil daquele estado (inclui CR3 local).",
        "Só entra o que tem UF estadual na capa. Federal sem UF fica de fora e não é inferido. Não é litigiosidade por habitante. CR3 no estado usa as instituições daquele estado no recorte.",
        "Painel ao lado do mapa para ler o recorte sem voltar à Visão geral.",
        UF,
        CNJ,
        ("CR3", "Soma das ocorrências das 3 instituições com mais volume no estado, dividida pelo total estadual do recorte."),
    ),
    "inst-k-cons": _d(
        "Ocorrências de consignado nesta instituição e a participação delas no volume da instituição.",
        "Assunto contendo 'consignad', não valor financeiro.",
        "Peso do tema consignado no perfil.",
    ),
}


def kpi(kpi_id: str) -> dict | None:
    return KPI.get(kpi_id)
