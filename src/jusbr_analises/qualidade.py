"""Catálogo de regras de qualidade. Diagnóstico somente — não altera a capa."""

from __future__ import annotations

from dataclasses import dataclass

from jusbr_analises.catalogo import UFS_BR
from jusbr_analises.invariantes import erros_reconcilicao, ocorrencias_adicionais, proporcao

CNJ_DIG = "regexp_replace(p.numero_processo, '\\D', '', 'g')"
CNJ_FMT = r"p.numero_processo ~ '^[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}$'"
UFS_SQL = ", ".join(f"'{u}'" for u in UFS_BR)
DV_ESPERADO = f"(98 - ((substr({CNJ_DIG}, 1, 7) || substr({CNJ_DIG}, 10) || '00')::numeric % 97))"
DV_INFORMADO = f"substr({CNJ_DIG}, 8, 2)::int"
DV_OK = f"({CNJ_FMT} AND length({CNJ_DIG}) = 20 AND {DV_ESPERADO} = {DV_INFORMADO})"
DV_NOK = f"({CNJ_FMT} AND length({CNJ_DIG}) = 20 AND {DV_ESPERADO} <> {DV_INFORMADO})"

ASS_OK = "p.assunto IS NOT NULL AND BTRIM(p.assunto) <> ''"
CLS_OK = "p.classe IS NOT NULL AND BTRIM(p.classe) <> '' AND p.classe <> '-'"
TRIB_OK = "p.tribunal IS NOT NULL AND BTRIM(p.tribunal) <> ''"
ORG_OK = "p.orgao_julgador IS NOT NULL AND BTRIM(p.orgao_julgador) <> '' AND p.orgao_julgador <> '-'"
RAMO_OK = "p.ramo IS NOT NULL AND BTRIM(p.ramo) <> ''"
TPU_OK = r"p.assunto ~ '\([0-9\-]+\)'"
AJUIZ_OK = "p.data_ajuizamento_dt IS NOT NULL"
MOV_OK = "p.data_ultimo_movimento_dt IS NOT NULL"


@dataclass(frozen=True)
class Regra:
    id: str
    nome: str
    descricao: str
    dimensao: str
    campos: str
    granularidade: str
    aplicavel: str
    criterio: str
    classificacao: str
    sql: str
    denominador: str
    limitacoes: str
    investigavel: bool = True


REGRAS: list[Regra] = [
    Regra(
        "Q-CNJ-FMT",
        "CNJ com formato estrutural inválido",
        "O número não segue NNNNNNN-DD.AAAA.J.TR.OOOO. Formato válido não prova existência no tribunal.",
        "validade",
        "numero_processo",
        "registro",
        "Todos os registros do recorte.",
        "Regex do formato CNJ.",
        "inconsistencia",
        f"NOT ({CNJ_FMT})",
        "ocorrencias",
        "Não avalia dígitos verificadores.",
    ),
    Regra(
        "Q-CNJ-DV",
        "Dígito verificador CNJ inválido",
        "Módulo 97 (Resolução CNJ) não confere. Só se aplica a números com formato estrutural válido.",
        "validade",
        "numero_processo",
        "registro",
        "Registros com formato CNJ válido.",
        "98 − ((corpo||00) mod 97) ≠ DV informado.",
        "inconsistencia",
        DV_NOK,
        "cnj_formato_ok",
        "Não prova que o processo existe. Calculado em SQL agregado, sem loop por linha na aplicação.",
    ),
    Regra(
        "Q-ASS-AUS",
        "Assunto ausente",
        "Campo assunto nulo ou só espaços.",
        "completude",
        "assunto",
        "registro",
        "Todos os registros.",
        "NULL ou BTRIM vazio.",
        "incompleta",
        f"NOT ({ASS_OK})",
        "ocorrencias",
        "Preenchido não implica conteúdo juridicamente correto.",
    ),
    Regra(
        "Q-TPU-AUS",
        "Código TPU não identificado no assunto",
        "A cadeia de assunto não contém um código entre parênteses.",
        "completude",
        "assunto",
        "registro",
        "Registros com assunto preenchido.",
        "Assunto preenchido sem padrão (código).",
        "incompleta",
        f"({ASS_OK}) AND NOT ({TPU_OK})",
        "com_assunto",
        "Depende do texto da capa, não de tabela TPU oficial.",
    ),
    Regra(
        "Q-CLS-AUS",
        "Classe ausente ou sentinela",
        "Classe nula, vazia ou igual a '-'.",
        "completude",
        "classe",
        "registro",
        "Todos os registros.",
        "NULL, vazio ou '-'.",
        "incompleta",
        f"NOT ({CLS_OK})",
        "ocorrencias",
        "Sentinela '-' tratada como ausência, não como classe jurídica.",
    ),
    Regra(
        "Q-TRIB-AUS",
        "Tribunal ausente",
        "Campo tribunal nulo ou vazio.",
        "completude",
        "tribunal",
        "registro",
        "Todos os registros.",
        "NULL ou BTRIM vazio.",
        "incompleta",
        f"NOT ({TRIB_OK})",
        "ocorrencias",
        "",
    ),
    Regra(
        "Q-ORG-AUS",
        "Órgão julgador ausente ou sentinela",
        "Órgão nulo, vazio ou '-'.",
        "completude",
        "orgao_julgador",
        "registro",
        "Todos os registros.",
        "NULL, vazio ou '-'.",
        "incompleta",
        f"NOT ({ORG_OK})",
        "ocorrencias",
        "Rótulos como 'INCONSISTENTE' permanecem preenchidos e não entram nesta regra.",
    ),
    Regra(
        "Q-RAMO-AUS",
        "Ramo da Justiça ausente",
        "Campo ramo nulo ou vazio.",
        "completude",
        "ramo",
        "registro",
        "Todos os registros.",
        "NULL ou BTRIM vazio.",
        "incompleta",
        f"NOT ({RAMO_OK})",
        "ocorrencias",
        "",
    ),
    Regra(
        "Q-UF-EST-AUS",
        "UF ausente na Justiça estadual",
        "Processo estadual sem UF. Ausência de informação aplicável.",
        "completude",
        "uf",
        "registro",
        "Registros com ramo = estadual.",
        "uf IS NULL AND ramo = 'estadual'.",
        "incompleta",
        "p.uf IS NULL AND p.ramo = 'estadual'",
        "estadual",
        "Não infere UF.",
    ),
    Regra(
        "Q-UF-FED-NA",
        "UF nula na Justiça federal",
        "UF não aplicável a processos federais neste recorte da capa.",
        "completude",
        "uf",
        "registro",
        "Registros com ramo = federal.",
        "uf IS NULL AND ramo = 'federal'.",
        "nao_aplicavel",
        "p.uf IS NULL AND p.ramo = 'federal'",
        "federal",
        "Não é erro de completude geográfica.",
    ),
    Regra(
        "Q-UF-OUTRO",
        "UF nula em outro ramo",
        "Ramo distinto de estadual/federal sem UF. Situação para investigação.",
        "completude",
        "uf",
        "registro",
        "Registros cujo ramo não é estadual nem federal.",
        "uf IS NULL e ramo fora {estadual, federal}.",
        "investigacao",
        "p.uf IS NULL AND COALESCE(p.ramo, '') NOT IN ('estadual', 'federal')",
        "outro_ramo",
        "Pode ser trabalhista/eleitoral sem mapa de UF na capa.",
    ),
    Regra(
        "Q-UF-INV",
        "UF preenchida fora da lista de UFs brasileiras",
        "Valor de UF não está entre as 27 unidades da federação.",
        "validade",
        "uf",
        "registro",
        "Registros com UF preenchida.",
        f"uf NOT IN ({UFS_SQL}).",
        "inconsistencia",
        f"p.uf IS NOT NULL AND BTRIM(p.uf) <> '' AND p.uf NOT IN ({UFS_SQL})",
        "com_uf",
        "Lista institucional de UFs; não infere estado.",
    ),
    Regra(
        "Q-AJUIZ-AUS",
        "Data de ajuizamento ausente",
        "data_ajuizamento_dt nula.",
        "completude",
        "data_ajuizamento_dt",
        "registro",
        "Todos os registros.",
        "IS NULL.",
        "incompleta",
        "p.data_ajuizamento_dt IS NULL",
        "ocorrencias",
        "",
    ),
    Regra(
        "Q-MOV-AUS",
        "Data do último movimento ausente",
        "Ausência de movimento registrado. Não prova encerramento, abandono ou paralisação.",
        "completude",
        "data_ultimo_movimento_dt",
        "registro",
        "Todos os registros.",
        "IS NULL.",
        "incompleta",
        "p.data_ultimo_movimento_dt IS NULL",
        "ocorrencias",
        "Não interpreta situação processual.",
    ),
    Regra(
        "Q-CAPA-INC",
        "Capa incompleta (mais trâmite)",
        "mais_tramitacoes verdadeiro: a Pesquisa sinalizou que há mais tramitações.",
        "completude",
        "mais_tramitacoes",
        "registro",
        "Todos os registros.",
        "mais_tramitacoes IS TRUE.",
        "incompleta",
        "p.mais_tramitacoes IS TRUE",
        "ocorrencias",
        "Não implica processo encerrado.",
    ),
    Regra(
        "Q-AJUIZ-FUT",
        "Ajuizamento posterior a hoje",
        "Data de ajuizamento depois de CURRENT_DATE. Inconsistência confirmada.",
        "consistencia",
        "data_ajuizamento_dt",
        "registro",
        "Registros com ajuizamento preenchido.",
        "data_ajuizamento_dt > CURRENT_DATE.",
        "inconsistencia",
        "p.data_ajuizamento_dt IS NOT NULL AND p.data_ajuizamento_dt > CURRENT_DATE",
        "com_ajuiz",
        "Referência = data do servidor local, alinhada à capa.",
    ),
    Regra(
        "Q-MOV-FUT",
        "Último movimento posterior a hoje",
        "Data de movimento depois de CURRENT_DATE.",
        "consistencia",
        "data_ultimo_movimento_dt",
        "registro",
        "Registros com movimento preenchido.",
        "data_ultimo_movimento_dt > CURRENT_DATE.",
        "inconsistencia",
        "p.data_ultimo_movimento_dt IS NOT NULL AND p.data_ultimo_movimento_dt > CURRENT_DATE",
        "com_mov",
        "",
    ),
    Regra(
        "Q-MOV-ANTES",
        "Último movimento anterior ao ajuizamento",
        "As duas datas existem e o movimento é anterior ao ajuizamento.",
        "consistencia",
        "data_ajuizamento_dt, data_ultimo_movimento_dt",
        "registro",
        "Registros com as duas datas preenchidas.",
        "movimento < ajuizamento.",
        "inconsistencia",
        "p.data_ajuizamento_dt IS NOT NULL AND p.data_ultimo_movimento_dt IS NOT NULL AND p.data_ultimo_movimento_dt < p.data_ajuizamento_dt",
        "com_ajuiz_e_mov",
        "",
    ),
    Regra(
        "Q-AJUIZ-1990",
        "Ajuizamento anterior a 1990",
        "Fora do intervalo analítico da capa. Registro para investigação, não erro automático.",
        "consistencia",
        "data_ajuizamento_dt",
        "registro",
        "Registros com ajuizamento preenchido.",
        "data_ajuizamento_dt < 1990-01-01.",
        "investigacao",
        "p.data_ajuizamento_dt IS NOT NULL AND p.data_ajuizamento_dt < DATE '1990-01-01'",
        "com_ajuiz",
        "Não é apagado; só sai de séries temporais.",
    ),
    Regra(
        "Q-COLETA-AUS",
        "Data de coleta ausente",
        "coletado_em nulo.",
        "atualidade",
        "coletado_em",
        "registro",
        "Todos os registros.",
        "IS NULL.",
        "incompleta",
        "p.coletado_em IS NULL",
        "ocorrencias",
        "Não confundir com data do último movimento.",
    ),
]

REGRAS_POR_ID = {r.id: r for r in REGRAS}

DIMENSOES = {
    "completude": "Campos aplicáveis preenchidos. Ausência ≠ inválido ≠ não aplicável.",
    "validade": "Formato e domínio verificáveis. CNJ válido estruturalmente ≠ processo existente.",
    "consistencia": "Relações entre campos do mesmo registro (datas, ramo/UF).",
    "unicidade": "Granularidade instituição × CNJ. CNJ em várias instituições não é duplicata indevida.",
    "atualidade": "Datas de coleta/atualização da fotografia local, não do andamento judicial.",
    "cobertura": "Instituições cadastradas vs. com coleta conhecida vs. no recorte.",
}

CLASSIF = {
    "inconsistencia": "Inconsistência confirmada",
    "incompleta": "Informação incompleta",
    "investigacao": "Situação para investigação",
    "nao_aplicavel": "Informação não aplicável",
    "pendente": "Validação pendente",
}


def regra(ident: str) -> Regra | None:
    return REGRAS_POR_ID.get(ident)


def mensagem(ident: str, afetados: int, avaliados: int | None = None) -> str:
    r = regra(ident)
    if not r:
        return "Regra desconhecida."
    n = f"{afetados:,}".replace(",", ".")
    if ident == "Q-MOV-FUT":
        return f"{n} registros possuem data de último movimento posterior à data de referência da auditoria."
    if ident == "Q-AJUIZ-FUT":
        return f"{n} registros possuem data de ajuizamento posterior a hoje."
    if ident == "Q-UF-FED-NA":
        return f"{n} registros federais estão sem UF; a informação não é aplicável neste recorte."
    if ident == "Q-CAPA-INC":
        return f"{n} registros têm capa incompleta (mais trâmite sinalizado na Pesquisa)."
    if ident == "Q-CNJ-DV":
        return f"{n} registros com formato CNJ válido falharam no dígito verificador (módulo 97)."
    extra = f" em {avaliados:,} avaliados.".replace(",", ".") if avaliados else "."
    return f"{n} registros violam a regra «{r.nome}»{extra}"


def reconciliar(totais: dict) -> list[str]:
    return erros_reconcilicao(
        ocorrencias=int(totais.get("ocorrencias") or 0),
        cnj_unicos=int(totais.get("cnj_unicos") or 0),
        compartilhados=int(totais.get("compartilhados") or 0),
        exclusivos=int(totais.get("exclusivos") or 0),
        soma_ocorrencias_por_instituicao=totais.get("soma_inst"),
        soma_unicos_por_instituicao=totais.get("soma_unicos_inst"),
    )


def part(n, d):
    return proporcao(int(n or 0), int(d or 0))


def adicionais(ocorr, unicos):
    return ocorrencias_adicionais(int(ocorr or 0), int(unicos or 0))


def _i(row, chave) -> int:
    return int(row.get(chave) or 0)


def tabela_campos(tot: dict) -> list[dict]:
    o = _i(tot, "ocorrencias")
    est = _i(tot, "estadual")
    fed = _i(tot, "federal")
    outro = _i(tot, "outro_ramo")
    linhas = [
        _campo("Número CNJ", o, o, 0, 0),
        _campo("Assunto", o, _i(tot, "com_assunto"), o - _i(tot, "com_assunto"), 0),
        _campo("Código TPU no assunto", _i(tot, "com_assunto"), _i(tot, "com_tpu"), _i(tot, "com_assunto") - _i(tot, "com_tpu"), 0),
        _campo("Classe processual", o, _i(tot, "com_classe"), o - _i(tot, "com_classe"), 0),
        _campo("Tribunal", o, _i(tot, "com_tribunal"), o - _i(tot, "com_tribunal"), 0),
        _campo("Órgão julgador", o, _i(tot, "com_orgao"), o - _i(tot, "com_orgao"), 0),
        _campo("Ramo da Justiça", o, _i(tot, "com_ramo"), o - _i(tot, "com_ramo"), 0),
        _campo("UF (estadual)", est, est - _i(tot, "uf_ausente_estadual"), _i(tot, "uf_ausente_estadual"), 0),
        _campo("UF (federal)", 0, 0, 0, fed),
        _campo("UF (outros ramos)", outro, outro - _i(tot, "uf_nula_outro"), _i(tot, "uf_nula_outro"), 0),
        _campo("Data de ajuizamento", o, _i(tot, "com_ajuiz"), _i(tot, "sem_ajuiz_dt"), 0),
        _campo("Último movimento", o, _i(tot, "com_mov"), _i(tot, "sem_mov_dt"), 0),
        _campo("Capa completa", o, _i(tot, "capa_completa"), _i(tot, "capa_incompleta"), 0),
        _campo("Data de coleta", o, _i(tot, "com_coleta"), _i(tot, "sem_coleta"), 0),
        _campo("Valor da causa", 0, 0, 0, o, indisponivel=True),
    ]
    return linhas


def _campo(nome, aplicavel, preenchido, ausente, nao_aplicavel, invalido=0, indisponivel=False):
    apl = int(aplicavel or 0)
    pre = int(preenchido or 0)
    return {
        "campo": nome,
        "aplicavel": apl,
        "preenchido": pre,
        "ausente": int(ausente or 0),
        "invalido": int(invalido or 0),
        "nao_aplicavel": int(nao_aplicavel or 0),
        "completude": None if indisponivel or apl <= 0 else pre / apl,
        "status": "indisponivel" if indisponivel else ("nao_aplicavel" if apl <= 0 else "avaliado"),
    }


def afetados_regra(regra_id: str, tot: dict, dv: dict | None = None, div: dict | None = None) -> tuple[int, int]:
    """(afetados, avaliados)."""
    o = _i(tot, "ocorrencias")
    mapa = {
        "Q-CNJ-FMT": (_i(tot, "cnj_formato_invalido"), o),
        "Q-CNJ-DV": (_i(dv or {}, "dv_invalido"), _i(dv or {}, "avaliados")),
        "Q-ASS-AUS": (o - _i(tot, "com_assunto"), o),
        "Q-TPU-AUS": (_i(tot, "com_assunto") - _i(tot, "com_tpu"), _i(tot, "com_assunto")),
        "Q-CLS-AUS": (o - _i(tot, "com_classe"), o),
        "Q-TRIB-AUS": (o - _i(tot, "com_tribunal"), o),
        "Q-ORG-AUS": (o - _i(tot, "com_orgao"), o),
        "Q-RAMO-AUS": (o - _i(tot, "com_ramo"), o),
        "Q-UF-EST-AUS": (_i(tot, "uf_ausente_estadual"), _i(tot, "estadual")),
        "Q-UF-FED-NA": (_i(tot, "uf_nao_aplicavel_federal"), _i(tot, "federal")),
        "Q-UF-OUTRO": (_i(tot, "uf_nula_outro"), _i(tot, "outro_ramo")),
        "Q-UF-INV": (_i(tot, "uf_invalida"), _i(tot, "com_uf")),
        "Q-AJUIZ-AUS": (_i(tot, "sem_ajuiz_dt"), o),
        "Q-MOV-AUS": (_i(tot, "sem_mov_dt"), o),
        "Q-CAPA-INC": (_i(tot, "capa_incompleta"), o),
        "Q-AJUIZ-FUT": (_i(tot, "ajuiz_futuro"), _i(tot, "com_ajuiz")),
        "Q-MOV-FUT": (_i(tot, "mov_futuro"), _i(tot, "com_mov")),
        "Q-MOV-ANTES": (_i(tot, "mov_antes_ajuiz"), _i(tot, "com_ajuiz_e_mov")),
        "Q-AJUIZ-1990": (_i(tot, "ajuiz_antes_1990"), _i(tot, "com_ajuiz")),
        "Q-COLETA-AUS": (_i(tot, "sem_coleta"), o),
    }
    return mapa.get(regra_id, (0, o))


def tabela_regras(tot: dict, dv: dict | None = None, div: dict | None = None) -> list[dict]:
    linhas = []
    for r in REGRAS:
        af, av = afetados_regra(r.id, tot, dv, div)
        pendente = r.id == "Q-CNJ-DV" and not dv
        linhas.append(
            {
                "id": r.id,
                "nome": r.nome,
                "dimensao": r.dimensao,
                "classificacao": "pendente" if pendente else r.classificacao,
                "avaliados": av,
                "afetados": None if pendente else af,
                "percentual": None if pendente or av <= 0 else af / av,
                "mensagem": "Validação de dígito verificador ainda não executada nesta sessão." if pendente else mensagem(r.id, af, av),
                "investigavel": r.investigavel,
            }
        )
    if div:
        linhas.append(
            {
                "id": "Q-DIV-CNJ",
                "nome": "CNJ compartilhado com atributos divergentes (exceto último movimento)",
                "dimensao": "consistencia",
                "classificacao": "investigacao",
                "avaliados": _i(div, "cnj_compartilhados"),
                "afetados": _i(div, "cnj_div_confirmavel"),
                "percentual": part(_i(div, "cnj_div_confirmavel"), _i(div, "cnj_compartilhados")),
                "mensagem": (
                    f"{_i(div, 'cnj_div_confirmavel')} CNJs em mais de uma instituição divergem em assunto, classe, "
                    f"tribunal, órgão, ramo, UF, ajuizamento ou capa. Divergência só de último movimento "
                    f"({_i(div, 'dif_movimento')}) pode ser diferença de momento de coleta."
                ),
                "investigavel": True,
            }
        )
    return linhas


CAMPOS_HEAT = (
    ("Assunto", "com_assunto", "n", "Q-ASS-AUS"),
    ("TPU", "com_tpu", "com_assunto", "Q-TPU-AUS"),
    ("Classe", "com_classe", "n", "Q-CLS-AUS"),
    ("Tribunal", "com_tribunal", "n", "Q-TRIB-AUS"),
    ("Órgão", "com_orgao", "n", "Q-ORG-AUS"),
    ("Ramo", "com_ramo", "n", "Q-RAMO-AUS"),
    ("UF estadual", None, "estadual", "Q-UF-EST-AUS"),
    ("Ajuizamento", "com_ajuiz", "n", "Q-AJUIZ-AUS"),
    ("Último movimento", "com_mov", "n", "Q-MOV-AUS"),
    ("Capa completa", "capa_completa", "n", "Q-CAPA-INC"),
    ("Coleta", "com_coleta", "n", "Q-COLETA-AUS"),
    ("CNJ formato", None, "n", "Q-CNJ-FMT"),
)


def heatmap_linhas(df) -> list[dict]:
    from jusbr_analises.catalogo import CURTO_POR_SLUG

    linhas = []
    if df is None or getattr(df, "empty", True):
        return linhas
    for row in df.to_dict("records"):
        slug = row.get("slug")
        curto = CURTO_POR_SLUG.get(slug, slug)
        n = _i(row, "n")
        for campo, col_pre, col_apl, regra_id in CAMPOS_HEAT:
            if campo == "UF estadual":
                apl = _i(row, "estadual")
                aus = _i(row, "uf_ausente_estadual")
                pre = apl - aus
                na = max(n - apl, 0)
                inv = 0
            elif campo == "CNJ formato":
                apl = n
                inv = _i(row, "cnj_formato_invalido")
                pre = n - inv
                aus = 0
                na = 0
            else:
                apl = n if col_apl == "n" else _i(row, col_apl)
                pre = _i(row, col_pre) if col_pre else 0
                aus = max(apl - pre, 0)
                na = 0
                inv = 0
            linhas.append(
                {
                    "slug": slug,
                    "banco_curto": curto,
                    "campo": campo,
                    "regra_id": regra_id,
                    "n": n,
                    "aplicavel": apl,
                    "preenchido": pre,
                    "ausente": aus,
                    "invalido": inv,
                    "nao_aplicavel": na,
                    "completude": None if n <= 0 or apl <= 0 else pre / apl,
                    "status": "sem_coleta" if n <= 0 else ("nao_aplicavel" if apl <= 0 else "avaliado"),
                }
            )
    return linhas


def ranking_ausencias(linhas: list[dict]) -> list[dict]:
    out = []
    for row in linhas:
        if row.get("status") != "avaliado":
            continue
        apl = int(row.get("aplicavel") or 0)
        aus = int(row.get("ausente") or 0)
        out.append({**row, "pct_ausencia": aus / apl if apl else 0})
    return out


def ranking_divergencias(div: dict) -> list[dict]:
    pares = [
        ("Assunto", "dif_assunto"),
        ("Classe", "dif_classe"),
        ("Tribunal", "dif_tribunal"),
        ("Órgão julgador", "dif_orgao"),
        ("Ramo", "dif_ramo"),
        ("UF", "dif_uf"),
        ("Ajuizamento", "dif_ajuizamento"),
        ("Último movimento", "dif_movimento"),
        ("Capa", "dif_capa_incompleta"),
    ]
    tot = _i(div, "cnj_compartilhados")
    return [
        {
            "campo": nome,
            "cnj_divergentes": _i(div, col),
            "cnj_compartilhados": tot,
            "percentual": part(_i(div, col), tot),
            "nota": "Pode ser momento distinto de coleta." if col == "dif_movimento" else "",
        }
        for nome, col in pares
    ]

