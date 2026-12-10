"""Rótulos da interface. Cálculos internos continuam em ocorrências / CNJ único."""

OCORRENCIAS = "Ocorrências"
OCORRENCIAS_PROC = "Ocorrências processuais"
VOLUME_PROC = "Volume processual"
PROCESSOS = "Processos"
PROCESSOS_UNICOS = "Processos únicos"
PROCESSOS_MULTI = "Processos em múltiplas instituições"
PROCESSOS_EXCL = "Processos exclusivos"
CONS_OCORR = "Ocorrências de crédito consignado"
CNJS = "Processos únicos"

DICA_OCORRENCIAS = (
    "Cada linha instituição + processo na capa. Em várias instituições, "
    "o mesmo CNJ pode gerar mais de uma ocorrência."
)
DICA_UNICOS = "Números CNJ distintos no recorte, independentemente de quantas instituições aparecem."
DICA_MULTI = "Processos cujo CNJ aparece em duas ou mais instituições no recorte atual."
DICA_EXCL = "Processos cujo CNJ aparece em exatamente uma instituição no recorte atual."
DICA_CONS = "Ocorrências cujo assunto contém 'consignad'. Não é valor financeiro."
DICA_PROC_INST = (
    "Nesta instituição, cada processo entra uma vez: a linha da capa já é única por CNJ."
)
DICA_HHI = (
    "HHI (Índice de Herfindahl-Hirschman): soma dos quadrados das participações "
    "das ocorrências processuais, escala 0–10.000. Perto de 0 = volume diluído; "
    "perto de 10.000 = uma instituição concentra quase tudo. Não é classificação "
    "de mercado bancário nem risco jurídico."
)
DICA_CR = (
    "CR (concentration ratio): soma das ocorrências das K instituições com maior "
    "volume, dividida pelo total do recorte. CR3 = três maiores; CR5 = cinco maiores. "
    "Não mede mercado nem risco jurídico."
)
DICA_GEO = (
    "UF = Unidade Federativa (estado). Só entram registros com UF estadual preenchida. "
    "Federal sem UF fica de fora."
)
DICA_TAXA_COMP = (
    "Processos compartilhados / processos únicos no universo declarado. "
    "Não é probabilidade de condenação nem relação comercial."
)
DICA_JACCARD = (
    "Interseção / união de CNJs distintos. Simétrico. "
    "Não mede polo, risco jurídico nem grupo econômico."
)
PROCESSOS_COMUM = "Processos em comum"
