"""Contratos das métricas do Ciclo 1. Estrutura simples, sem framework."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Contrato:
    id: str
    nome_tecnico: str
    nome_ui: str
    descricao: str
    unidade: str
    numerador: str
    denominador: str
    granularidade: str
    filtros: str
    universo: str
    nulos: str
    divisao_zero: str
    deduplicacao: str
    limitacoes: str


CONTRATOS: dict[str, Contrato] = {}


def _c(**kwargs) -> Contrato:
    item = Contrato(**kwargs)
    CONTRATOS[item.id] = item
    return item


OCORRENCIAS = _c(
    id="ocorrencias",
    nome_tecnico="ocorrencias_institucionais",
    nome_ui="Ocorrências institucionais",
    descricao=(
        "Quantidade de pares instituição + processo (CNJ) no universo. "
        "CNJ = número do processo no padrão do Conselho Nacional de Justiça. "
        "O mesmo CNJ em duas instituições gera duas ocorrências."
    ),
    unidade="par instituição/CNJ",
    numerador="COUNT(*) em jusbr.processo após filtros de recorte",
    denominador="não se aplica",
    granularidade="linha da capa",
    filtros="assunto (ILIKE na cadeia); outros filtros ainda não aplicados",
    universo="recorte atual",
    nulos="linha sem CNJ não entra na ingestão",
    divisao_zero="não se aplica",
    deduplicacao="única por (instituicao_id, numero_processo) no banco",
    limitacoes="não é processo único; pesquisa por CNPJ, não polo comprovado",
)

CNJ_UNICOS = _c(
    id="cnj_unicos",
    nome_tecnico="processos_unicos",
    nome_ui="Processos únicos",
    descricao=(
        "Quantidade de números CNJ distintos no universo. "
        "CNJ = Conselho Nacional de Justiça: o número identifica o processo no padrão nacional. "
        "O mesmo processo em várias instituições conta uma vez."
    ),
    unidade="CNJ",
    numerador="COUNT(DISTINCT numero_processo)",
    denominador="não se aplica",
    granularidade="número CNJ",
    filtros="mesmo recorte das ocorrências",
    universo="recorte atual",
    nulos="CNJ é obrigatório",
    divisao_zero="não se aplica",
    deduplicacao="um CNJ conta uma vez mesmo em vários bancos",
    limitacoes="formato válido ≠ DV válido ≠ processo existente no tribunal",
)

COMPARTILHADOS = _c(
    id="compartilhados",
    nome_tecnico="processos_compartilhados",
    nome_ui="Processos em múltiplas instituições",
    descricao=(
        "Processos (números CNJ) encontrados na pesquisa de duas ou mais instituições no recorte atual. "
        "CNJ = identificador do processo no padrão do Conselho Nacional de Justiça. "
        "Não prova que os bancos são réus no mesmo processo."
    ),
    unidade="CNJ",
    numerador="COUNT de CNJ com COUNT(DISTINCT instituicao_id) > 1",
    denominador="não se aplica (contagem); proporção usa cnj_unicos",
    granularidade="número CNJ",
    filtros="instituições e assuntos do recorte; um CNJ só é compartilhado se ≥2 instituições restarem no recorte",
    universo="recorte atual, salvo documentação em contrário",
    nulos="não se aplica",
    divisao_zero="proporção: None se cnj_unicos = 0",
    deduplicacao="um CNJ compartilhado conta 1, independentemente de 2 ou 3 bancos",
    limitacoes="não prova litisconsórcio; associação via pesquisa CNPJ",
)

EXCLUSIVOS = _c(
    id="exclusivos",
    nome_tecnico="processos_exclusivos",
    nome_ui="Processos exclusivos",
    descricao="CNJs com exatamente uma instituição no universo.",
    unidade="CNJ",
    numerador="COUNT de CNJ com COUNT(DISTINCT instituicao_id) = 1",
    denominador="não se aplica",
    granularidade="número CNJ",
    filtros="recorte atual",
    universo="recorte atual",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="um CNJ",
    limitacoes="exclusivo no recorte, não no cadastro completo, se houver filtro de instituição no futuro",
)

OCORRENCIAS_ADICIONAIS = _c(
    id="ocorrencias_adicionais",
    nome_tecnico="ocorrencias_adicionais",
    nome_ui="Ocorrências adicionais",
    descricao="ocorrencias − cnj_unicos. Extra de linhas além do primeiro banco de cada CNJ.",
    unidade="par instituição/CNJ",
    numerador="ocorrencias − cnj_unicos",
    denominador="não se aplica",
    granularidade="derivada",
    filtros="os mesmos das parcelas",
    universo="recorte atual",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="não se aplica",
    limitacoes="não é igual a processos compartilhados (um CNJ em 3 bancos gera 2 adicionais e 1 compartilhado)",
)

CONSIGNADO_OCORRENCIAS = _c(
    id="consignado_ocorrencias",
    nome_tecnico="ocorrencias_consignado",
    nome_ui="Ocorrências de crédito consignado",
    descricao="Ocorrências cuja cadeia de assunto contém 'consignad' (ILIKE). Não é valor financeiro.",
    unidade="par instituição/CNJ",
    numerador="COUNT(*) FILTER assunto ILIKE %consignad%",
    denominador="não se aplica",
    granularidade="linha",
    filtros="recorte; a regra de classificação é independente do filtro de assunto",
    universo="recorte atual",
    nulos="assunto vazio não classifica",
    divisao_zero="não se aplica",
    deduplicacao="por linha",
    limitacoes="regra textual; ver auditoria de códigos TPU. Não alterada neste ciclo.",
)

CONSIGNADO_UNICOS = _c(
    id="consignado_unicos",
    nome_tecnico="cnj_unicos_consignado",
    nome_ui="Processos únicos consignado",
    descricao="CNJs distintos com pelo menos uma ocorrência classificada como consignado no universo.",
    unidade="CNJ",
    numerador="COUNT DISTINCT numero_processo WHERE assunto ILIKE %consignad%",
    denominador="não se aplica",
    granularidade="CNJ",
    filtros="recorte",
    universo="recorte atual",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="um CNJ",
    limitacoes="se o mesmo CNJ tiver assunto divergente entre bancos, conta se alguma ocorrência casar",
)

CONSIGNADO_PART_OCORRENCIAS = _c(
    id="consignado_part_ocorrencias",
    nome_tecnico="participacao_consignado_ocorrencias",
    nome_ui="Participação consignado (ocorrências)",
    descricao="ocorrencias_consignado / ocorrencias no mesmo universo.",
    unidade="proporção 0–1",
    numerador="ocorrencias_consignado",
    denominador="ocorrencias",
    granularidade="derivada",
    filtros="mesmo universo do denominador",
    universo="recorte atual, salvo quando a UI oculta o indicador por trivialidade",
    nulos="não se aplica",
    divisao_zero="None se ocorrencias = 0",
    deduplicacao="herda das parcelas",
    limitacoes="com filtro igual à classificação, tende a 100% e não deve ser exibido",
)

INST_CADASTRADAS = _c(
    id="inst_cadastradas",
    nome_tecnico="instituicoes_cadastradas",
    nome_ui="Instituições cadastradas",
    descricao="Linhas em jusbr.instituicao.",
    unidade="instituição",
    numerador="COUNT(*) cadastro",
    denominador="não se aplica",
    granularidade="cadastro",
    filtros="não aplica recorte de assunto",
    universo="cadastro completo",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="slug/cnpj únicos",
    limitacoes="cadastro ≠ ter ocorrências (ex.: instituição sem coleta)",
)

INST_COM_DADOS = _c(
    id="inst_com_dados",
    nome_tecnico="instituicoes_com_dados",
    nome_ui="Instituições com dados",
    descricao="Cadastro com pelo menos uma ocorrência na capa sem recorte de assunto.",
    unidade="instituição",
    numerador="COUNT instituições com EXISTS em processo",
    denominador="não se aplica",
    granularidade="instituição",
    filtros="não usa recorte de assunto (referência da base)",
    universo="capa completa",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="id",
    limitacoes="não muda ao filtrar assunto",
)

HHI = _c(
    id="hhi",
    nome_tecnico="hhi_vinculos",
    nome_ui="HHI de ocorrências processuais",
    descricao=(
        "HHI (Índice de Herfindahl-Hirschman): soma dos quadrados das participações "
        "das ocorrências processuais no recorte (escala 0–10.000). Não é índice de mercado."
    ),
    unidade="índice 0–10000",
    numerador="soma((n_i / N)^2) * 10000",
    denominador="N = total de ocorrências processuais do recorte",
    granularidade="instituição",
    filtros="recorte analítico",
    universo="ocorrências processuais do recorte; não usa CNJ único como categoria aditiva",
    nulos="instituição sem volume não entra na soma dos quadrados",
    divisao_zero="None se N = 0",
    deduplicacao="uma linha por instituição",
    limitacoes="não é classificação regulatória de mercado nem risco jurídico",
)

IEP = _c(
    id="iep",
    nome_tecnico="indice_especializacao_processual",
    nome_ui="Índice de especialização processual",
    descricao="(N_ba / N_b) / (N_a / N). Compara a mistura de assuntos da instituição à mistura do universo de referência.",
    unidade="quociente",
    numerador="participação do assunto na instituição",
    denominador="participação do assunto no universo de referência",
    granularidade="instituição × assunto",
    filtros="universo de referência omite filtros de instituição, assunto e consignado para não trivializar o índice; preserva ramo, período e UF",
    universo="ocorrências do universo de referência documentado na UI",
    nulos="assunto vazio não entra",
    divisao_zero="None se N_b, N_a ou N = 0",
    deduplicacao="agregado",
    limitacoes="não é especialização comercial; volumes pequenos são sinalizados, sem teste de significância",
)

QL = _c(
    id="ql",
    nome_tecnico="quociente_locacional",
    nome_ui="Quociente locacional",
    descricao="(N_bu / N_b_geo) / (N_u / N_geo). Concentração geográfica relativa da instituição na UF.",
    unidade="quociente",
    numerador="participação da UF nas ocorrências geográficas da instituição",
    denominador="participação da UF nas ocorrências geográficas do universo",
    granularidade="instituição × UF",
    filtros="universo omite filtros de instituição e UF; só linhas com UF válida; preserva assunto, ramo, período e consignado",
    universo="ocorrências com UF estadual preenchida",
    nulos="federal sem UF fora do denominador geográfico",
    divisao_zero="None se algum denominador = 0",
    deduplicacao="agregado",
    limitacoes="não é litigiosidade por habitante nem risco jurídico",
)

YTD = _c(
    id="ytd",
    nome_tecnico="acumulado_anual_equivalente",
    nome_ui="Acumulado no ano (YTD)",
    descricao="Soma do ano corrente até a data de referência da capa, comparada ao mesmo intervalo do ano anterior.",
    unidade="ocorrências ou processos únicos, conforme métrica",
    numerador="soma no intervalo Jan–data_ref do ano corrente",
    denominador="soma no intervalo equivalente do ano anterior",
    granularidade="período até a data de referência",
    filtros="recorte analítico; janela local da página Temporal",
    universo="capa local com ajuizamento válido (≥1990 e ≤ data de referência)",
    nulos="sem ajuizamento válido fora da série",
    divisao_zero="None se o acumulado anterior for 0",
    deduplicacao="conforme métrica (ocorrências vs CNJ distinto)",
    limitacoes="não compara ano parcial com ano cheio; não é risco jurídico",
)

YOY = _c(
    id="yoy",
    nome_tecnico="variacao_interanual",
    nome_ui="Variação interanual",
    descricao="((volume atual − volume do período equivalente do ano anterior) / volume anterior) × 100.",
    unidade="proporção",
    numerador="diferença absoluta",
    denominador="volume do período equivalente anterior",
    granularidade="mês, trimestre ou ano",
    filtros="recorte + janela local",
    universo="períodos com ajuizamento válido",
    nulos="período anterior inexistente → sem percentual",
    divisao_zero="None",
    deduplicacao="conforme métrica",
    limitacoes="período incompleto e baixo volume são sinalizados; não é risco jurídico",
)

ANOMALIA_MAD = _c(
    id="anomalia_mad",
    nome_tecnico="anomalia_mediana_mad",
    nome_ui="Período atípico (MAD)",
    descricao="Escore robusto 0,6745 × (x − mediana) / MAD, limiar 3,5. Mesmo mês civil quando houver ≥4 anos; senão demais meses completos.",
    unidade="escore",
    numerador="desvio em relação à mediana de referência",
    denominador="MAD da janela",
    granularidade="mês completo",
    filtros="recorte + janela; exclui período parcial",
    universo="mínimo de 12 meses completos",
    nulos="MAD=0: atípico só se x ≠ mediana",
    divisao_zero="MAD=0 tratado à parte",
    deduplicacao="agregado",
    limitacoes="atípico na base observada, não fraude, irregularidade ou risco jurídico; volumes <30 sinalizados",
)

INST_RECORTE = _c(
    id="inst_recorte",
    nome_tecnico="instituicoes_com_dados_recorte",
    nome_ui="Instituições no recorte",
    descricao="Instituições com ocorrência após o filtro de assunto.",
    unidade="instituição",
    numerador="COUNT DISTINCT instituicao_id no recorte",
    denominador="não se aplica",
    granularidade="instituição",
    filtros="assunto",
    universo="recorte atual",
    nulos="não se aplica",
    divisao_zero="não se aplica",
    deduplicacao="id",
    limitacoes="zero se o recorte esvaziar a instituição",
)
