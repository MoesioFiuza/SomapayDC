"""SQL só agrega. Tratamento visual fica em tratar.py."""

from __future__ import annotations

from jusbr_analises.config import TABELA_INSTITUICAO as I
from jusbr_analises.config import TABELA_PROCESSO as P
from jusbr_analises.db import ler_sql

_JOIN = f"{P} p JOIN {I} i ON i.id = p.instituicao_id"
PADRAO_CONSIGNADO = "%consignad%"
CODIGO_TPU_CONSIGNADO = "11806"
_FAIXAS_RECENCIA = {
    "0_30": (0, 30),
    "31_90": (31, 90),
    "91_180": (91, 180),
    "181_365": (181, 365),
    "365mais": (366, None),
}
_EXPLORER_ORDEM = {
    "cnj": "numero_processo",
    "ajuiz": "data_ajuizamento_dt",
    "mov": "data_ultimo_movimento_dt",
    "tribunal": "tribunal",
    "classe": "classe",
    "n": "n_inst",
}
EXPORT_LIMITE = 5000
PAGINA_MAX = 100
DIM_SQL = {
    "assunto": "p.assunto",
    "classe": "p.classe",
    "tribunal": "p.tribunal",
    "orgao": "p.orgao_julgador",
    "ramo": "p.ramo",
    "uf": "p.uf",
    "slug": "i.slug",
    "ano": "EXTRACT(YEAR FROM p.data_ajuizamento_dt)::int",
    "mes": "TO_CHAR(DATE_TRUNC('month', p.data_ajuizamento_dt), 'YYYY-MM')",
}


def _filtro_assunto(assuntos: list[str] | None) -> tuple[str, dict]:
    nomes = [a.strip() for a in (assuntos or []) if a and str(a).strip()]
    if not nomes:
        return "", {}
    partes = []
    params: dict = {}
    for i, nome in enumerate(nomes):
        chave = f"ass{i}"
        partes.append(f"p.assunto ILIKE :{chave}")
        params[chave] = f"%{nome}%"
    return "(" + " OR ".join(partes) + ")", params


def _lista_in(coluna: str, valores: list, prefixo: str) -> tuple[str, dict]:
    itens = [v for v in valores if v]
    if not itens:
        return "", {}
    params = {}
    chaves = []
    for i, valor in enumerate(itens):
        chave = f"{prefixo}{i}"
        chaves.append(f":{chave}")
        params[chave] = valor
    return f"{coluna} IN ({', '.join(chaves)})", params


def clausula_recorte(recorte: dict | None) -> tuple[str, dict]:
    """Filtros do recorte analítico. Vazio = universo completo da capa."""
    recorte = recorte or {}
    partes: list[str] = []
    params: dict = {}
    inst, p = _lista_in("i.slug", recorte.get("instituicoes") or [], "islug")
    if inst:
        partes.append(inst)
        params.update(p)
    uf, p = _lista_in("p.uf", recorte.get("ufs") or [], "uf")
    if uf:
        partes.append(uf)
        params.update(p)
    ramo, p = _lista_in("p.ramo", recorte.get("ramos") or [], "ramo")
    if ramo:
        partes.append(ramo)
        params.update(p)
    ass, p = _filtro_assunto(recorte.get("assuntos"))
    if ass:
        partes.append(ass)
        params.update(p)
    if recorte.get("consignado"):
        partes.append("p.assunto ILIKE :cons_filtro")
        params["cons_filtro"] = PADRAO_CONSIGNADO
    if recorte.get("ajuiz_ini"):
        partes.append("p.data_ajuizamento_dt >= :ajuiz_ini")
        params["ajuiz_ini"] = f"{int(recorte['ajuiz_ini'])}-01-01"
    if recorte.get("ajuiz_fim"):
        partes.append("p.data_ajuizamento_dt < :ajuiz_fim")
        params["ajuiz_fim"] = f"{int(recorte['ajuiz_fim']) + 1}-01-01"
    if recorte.get("periodo_ini"):
        partes.append("p.data_ajuizamento_dt >= CAST(:periodo_ini AS date)")
        params["periodo_ini"] = str(recorte["periodo_ini"])
    if recorte.get("periodo_fim"):
        partes.append("p.data_ajuizamento_dt < CAST(:periodo_fim AS date) + INTERVAL '1 day'")
        params["periodo_fim"] = str(recorte["periodo_fim"])
    cls, p = _lista_in("p.classe", recorte.get("classes") or [], "cls")
    if cls:
        partes.append(cls)
        params.update(p)
    trib, p = _lista_in("p.tribunal", recorte.get("tribunais") or [], "trib")
    if trib:
        partes.append(trib)
        params.update(p)
    orgao = (recorte.get("orgao") or "").strip()
    if orgao:
        partes.append("p.orgao_julgador ILIKE :orgao_f")
        params["orgao_f"] = f"%{orgao}%"
    tpu = "".join(c for c in str(recorte.get("tpu") or "") if c.isdigit())
    if tpu:
        partes.append("p.assunto ILIKE :tpu_f")
        params["tpu_f"] = f"%({tpu})%"
    capa = recorte.get("capa")
    if capa == "completa":
        partes.append("(p.mais_tramitacoes IS NOT TRUE)")
    elif capa == "incompleta":
        partes.append("p.mais_tramitacoes IS TRUE")
    recencia = recorte.get("recencia")
    if recencia == "sem_mov":
        partes.append("p.data_ultimo_movimento_dt IS NULL")
    elif recencia in _FAIXAS_RECENCIA:
        lo, hi = _FAIXAS_RECENCIA[recencia]
        partes.append("p.data_ultimo_movimento_dt IS NOT NULL")
        partes.append("p.data_ultimo_movimento_dt >= DATE '1990-01-01'")
        partes.append("p.data_ultimo_movimento_dt <= CURRENT_DATE")
        if lo is not None:
            partes.append("(CURRENT_DATE - p.data_ultimo_movimento_dt) >= :rec_lo")
            params["rec_lo"] = lo
        if hi is not None:
            partes.append("(CURRENT_DATE - p.data_ultimo_movimento_dt) <= :rec_hi")
            params["rec_hi"] = hi
    cnj = recorte.get("cnj")
    if cnj:
        digits = "".join(c for c in str(cnj) if c.isdigit())
        if digits:
            if len(digits) >= 20:
                partes.append("regexp_replace(p.numero_processo, '\\D', '', 'g') = :cnj_d")
                params["cnj_d"] = digits[:20]
            else:
                partes.append("regexp_replace(p.numero_processo, '\\D', '', 'g') LIKE :cnj_d")
                params["cnj_d"] = f"%{digits}%"
    if not partes:
        return "", params
    return " AND ".join(partes), params


def recorte_referencia(recorte: dict | None, sem: tuple[str, ...] = ()) -> dict:
    """Cópia do recorte sem chaves que trivializariam IEP/QL."""
    base = dict(recorte or {})
    for chave in sem:
        if chave in {"instituicoes", "ufs", "assuntos", "ramos"}:
            base[chave] = []
        elif chave == "consignado":
            base["consignado"] = False
        elif chave in {"ajuiz_ini", "ajuiz_fim", "periodo_ini", "periodo_fim"}:
            base[chave] = None
    return base


def _where(assuntos: list[str] | None = None, recorte: dict | None = None) -> tuple[str, dict]:
    if recorte:
        return clausula_recorte(recorte)
    return _filtro_assunto(assuntos)


def qualidade_capa(assuntos: list[str] | None = None, recorte: dict | None = None):
    """Totais do recorte. `linhas` permanece como alias de ocorrências (notebook)."""
    clause, params = _where(assuntos, recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        WITH base AS (
          SELECT p.instituicao_id, p.numero_processo, p.assunto, p.uf, p.mais_tramitacoes
          FROM {P} p
          JOIN {I} i ON i.id = p.instituicao_id
          {where}
        ),
        tot AS (
          SELECT
            COUNT(*) AS ocorrencias,
            COUNT(DISTINCT numero_processo) AS cnj_unicos,
            COUNT(DISTINCT instituicao_id) AS inst_recorte,
            COUNT(uf) AS com_uf,
            COUNT(*) FILTER (WHERE assunto ILIKE :cons) AS ocorrencias_consignado,
            COUNT(DISTINCT numero_processo) FILTER (WHERE assunto ILIKE :cons) AS cnj_consignado,
            COUNT(*) FILTER (WHERE mais_tramitacoes) AS capa_incompleta
          FROM base
        ),
        mult AS (
          SELECT
            COUNT(*) FILTER (WHERE n_inst > 1) AS compartilhados,
            COUNT(*) FILTER (WHERE n_inst = 1) AS exclusivos
          FROM (
            SELECT COUNT(DISTINCT instituicao_id) AS n_inst
            FROM base
            GROUP BY numero_processo
          ) s
        ),
        cad AS (
          SELECT
            (SELECT COUNT(*) FROM {I}) AS inst_cadastradas,
            (SELECT COUNT(*) FROM {I} i
              WHERE EXISTS (SELECT 1 FROM {P} p2 WHERE p2.instituicao_id = i.id)
            ) AS inst_com_dados
        )
        SELECT
          tot.ocorrencias AS linhas,
          tot.ocorrencias,
          tot.cnj_unicos,
          mult.compartilhados,
          mult.exclusivos,
          cad.inst_cadastradas,
          cad.inst_com_dados,
          tot.inst_recorte,
          tot.com_uf,
          tot.ocorrencias_consignado AS consignado,
          tot.ocorrencias_consignado,
          tot.cnj_consignado,
          tot.capa_incompleta
        FROM tot, mult, cad
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def por_banco(assuntos: list[str] | None = None, recorte: dict | None = None):
    clause, params = _where(assuntos, recorte)
    on_extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          i.nome,
          COUNT(p.id) AS n,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(p.uf) AS com_uf,
          COUNT(DISTINCT p.uf) FILTER (WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '') AS n_ufs,
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS n_cons,
          COUNT(p.data_ajuizamento_dt) AS com_ajuiz,
          COUNT(p.data_ultimo_movimento_dt) AS com_mov,
          COUNT(*) FILTER (WHERE p.mais_tramitacoes) AS capa_incompleta,
          COALESCE((SELECT COUNT(*) FROM {P} p0 WHERE p0.instituicao_id = i.id), 0) AS n_coleta
        FROM {I} i
        LEFT JOIN {P} p ON p.instituicao_id = i.id{on_extra}
        GROUP BY i.id, i.slug, i.nome
        ORDER BY n DESC
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def banco_ramo(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.ramo, p.cnj_justica, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.ramo, p.cnj_justica
        ORDER BY i.slug, n DESC
        """,
        params,
    )


def banco_uf(assuntos: list[str] | None = None, recorte: dict | None = None):
    """Estadual com UF. Federal e sem mapa entram com uf nula — o Python rotula."""
    clause, params = _where(assuntos, recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.uf, p.ramo, p.cnj_justica, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.uf, p.ramo, p.cnj_justica
        """,
        params,
    )


def banco_tribunal(limite: int = 40, assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.tribunal, p.ramo, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.tribunal, p.ramo
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def sem_uf(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          COALESCE(p.ramo, '') AS ramo,
          COALESCE(p.tribunal, '') AS tribunal,
          COALESCE(p.cnj_justica, '') AS cnj_justica,
          COUNT(*) AS n
        FROM {P} p
        WHERE p.uf IS NULL{extra}
        GROUP BY 1, 2, 3
        ORDER BY n DESC
        """,
        params,
    )


def ajuizamento_ano(assuntos: list[str] | None = None, recorte: dict | None = None):
    clause, params = _where(assuntos, recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          EXTRACT(YEAR FROM p.data_ajuizamento_dt)::int AS ano,
          COUNT(*) AS n
        FROM {_JOIN}
        WHERE p.data_ajuizamento_dt IS NOT NULL{extra}
        GROUP BY i.slug, ano
        ORDER BY ano, i.slug
        """,
        params,
    )


def movimento_ano(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          EXTRACT(YEAR FROM p.data_ultimo_movimento_dt)::int AS ano,
          COUNT(*) AS n
        FROM {_JOIN}
        WHERE p.data_ultimo_movimento_dt IS NOT NULL{extra}
        GROUP BY i.slug, ano
        ORDER BY ano, i.slug
        """,
        params,
    )


def datas_extremas():
    return ler_sql(
        f"""
        SELECT
          MIN(data_ajuizamento_dt) AS min_ajuiz,
          MAX(data_ajuizamento_dt) AS max_ajuiz,
          MIN(data_ultimo_movimento_dt) AS min_mov,
          MAX(data_ultimo_movimento_dt) AS max_mov,
          COUNT(*) FILTER (
            WHERE data_ajuizamento_dt < DATE '1990-01-01'
          ) AS ajuiz_antes_1990,
          COUNT(*) FILTER (
            WHERE data_ultimo_movimento_dt > CURRENT_DATE + 1
          ) AS mov_futuro,
          COUNT(*) FILTER (
            WHERE data_ultimo_movimento_dt IS NOT NULL
              AND data_ajuizamento_dt IS NOT NULL
              AND data_ultimo_movimento_dt < data_ajuizamento_dt
          ) AS mov_antes_ajuiz
        FROM {P}
        """
    )


def top_classe(limite: int = 30, assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.classe, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.classe
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def top_assunto(limite: int = 30, assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.assunto, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.assunto
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def top_assunto_geral(limite: int = 25, assuntos: list[str] | None = None, recorte: dict | None = None):
    clause, params = _where(assuntos, recorte)
    where = f"WHERE {clause}" if clause else ""
    join_i = f" JOIN {I} i ON i.id = p.instituicao_id" if recorte else ""
    return ler_sql(
        f"""
        SELECT p.assunto, COUNT(*) AS n, SUM(COUNT(*)) OVER() AS total_n
        FROM {P} p{join_i}
        {where}
        GROUP BY p.assunto
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def consignado_por_banco(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, COUNT(*) AS n
        FROM {_JOIN}
        WHERE p.assunto ILIKE :padrao{extra}
        GROUP BY i.slug
        ORDER BY n DESC
        """,
        {**params, "padrao": PADRAO_CONSIGNADO},
    )


def cnj_cruzado(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          COUNT(*) AS cnj_distintos,
          COUNT(*) FILTER (WHERE n_bancos > 1) AS em_mais_de_um_banco,
          COUNT(*) FILTER (WHERE n_bancos = 1) AS exclusivos
        FROM (
          SELECT numero_processo, COUNT(DISTINCT instituicao_id) AS n_bancos
          FROM {P} p
          {where}
          GROUP BY numero_processo
        ) s
        """,
        params,
    )


def cruzado_pares(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where_a = f" AND {clause.replace('p.', 'pa.')}" if clause else ""
    where_b = f" AND {clause.replace('p.', 'pb.')}" if clause else ""
    return ler_sql(
        f"""
        SELECT a.slug AS banco_a, b.slug AS banco_b, COUNT(*) AS n
        FROM {P} pa
        JOIN {P} pb
          ON pa.numero_processo = pb.numero_processo
         AND pa.instituicao_id < pb.instituicao_id
        JOIN {I} a ON a.id = pa.instituicao_id
        JOIN {I} b ON b.id = pb.instituicao_id
        WHERE TRUE{where_a}{where_b}
        GROUP BY a.slug, b.slug
        ORDER BY n DESC
        """,
        params,
    )


def top_orgao(limite: int = 25, assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.orgao_julgador, COUNT(*) AS n
        FROM {_JOIN}
        WHERE p.orgao_julgador IS NOT NULL
          AND btrim(p.orgao_julgador) <> ''
          AND p.orgao_julgador <> '-'
          {extra}
        GROUP BY i.slug, p.orgao_julgador
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def multiplicidade_cnj(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT n_inst, COUNT(*) AS cnjs
        FROM (
          SELECT numero_processo, COUNT(DISTINCT instituicao_id) AS n_inst
          FROM {P} p
          {where}
          GROUP BY numero_processo
        ) s
        GROUP BY n_inst
        ORDER BY n_inst
        """,
        params,
    )


def auditoria_consignado(assuntos: list[str] | None = None):
    """Compara regra textual atual com presença do código TPU 11806. Não altera a regra."""
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS ilike_consignad,
          COUNT(*) FILTER (WHERE p.assunto LIKE :tpu) AS contem_tpu_11806,
          COUNT(*) FILTER (
            WHERE p.assunto ILIKE :cons AND p.assunto NOT LIKE :tpu
          ) AS ilike_sem_tpu,
          COUNT(*) FILTER (
            WHERE p.assunto LIKE :tpu AND p.assunto NOT ILIKE :cons
          ) AS tpu_sem_ilike
        FROM {P} p
        {where}
        """,
        {**params, "cons": PADRAO_CONSIGNADO, "tpu": f"%({CODIGO_TPU_CONSIGNADO})%"},
    )


def divergencias_cnj_compartilhado(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        WITH mult AS (
          SELECT numero_processo
          FROM {P} p
          {where}
          GROUP BY numero_processo
          HAVING COUNT(DISTINCT instituicao_id) > 1
        ),
        attrs AS (
          SELECT
            m.numero_processo,
            COUNT(DISTINCT COALESCE(p.assunto, '')) AS n_assunto,
            COUNT(DISTINCT COALESCE(p.classe, '')) AS n_classe,
            COUNT(DISTINCT COALESCE(p.uf, '')) AS n_uf,
            COUNT(DISTINCT COALESCE(p.tribunal, '')) AS n_tribunal,
            COUNT(DISTINCT COALESCE(p.ramo, '')) AS n_ramo,
            COUNT(DISTINCT COALESCE(p.orgao_julgador, '')) AS n_orgao,
            COUNT(DISTINCT COALESCE(p.data_ajuizamento_dt::text, '')) AS n_ajuiz,
            COUNT(DISTINCT COALESCE(p.data_ultimo_movimento_dt::text, '')) AS n_mov,
            COUNT(DISTINCT p.mais_tramitacoes::int) AS n_capa
          FROM mult m
          JOIN {P} p ON p.numero_processo = m.numero_processo
          GROUP BY m.numero_processo
        )
        SELECT
          COUNT(*) AS cnj_compartilhados,
          COUNT(*) FILTER (WHERE n_assunto > 1) AS dif_assunto,
          COUNT(*) FILTER (WHERE n_classe > 1) AS dif_classe,
          COUNT(*) FILTER (WHERE n_uf > 1) AS dif_uf,
          COUNT(*) FILTER (WHERE n_tribunal > 1) AS dif_tribunal,
          COUNT(*) FILTER (WHERE n_ramo > 1) AS dif_ramo,
          COUNT(*) FILTER (WHERE n_orgao > 1) AS dif_orgao,
          COUNT(*) FILTER (WHERE n_ajuiz > 1) AS dif_ajuizamento,
          COUNT(*) FILTER (WHERE n_mov > 1) AS dif_movimento,
          COUNT(*) FILTER (WHERE n_capa > 1) AS dif_capa_incompleta
        FROM attrs
        """,
        params,
    )


def qualidade_campos(assuntos: list[str] | None = None):
    clause, params = _filtro_assunto(assuntos)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          COUNT(*) AS ocorrencias,
          COUNT(*) FILTER (
            WHERE numero_processo !~ '^[0-9]{{7}}-[0-9]{{2}}\\.[0-9]{{4}}\\.[0-9]\\.[0-9]{{2}}\\.[0-9]{{4}}$'
          ) AS cnj_formato_invalido,
          COUNT(*) FILTER (
            WHERE classe IS NULL OR btrim(classe) = '' OR classe = '-'
          ) AS sem_classe,
          COUNT(*) FILTER (
            WHERE assunto IS NULL OR btrim(assunto) = ''
          ) AS sem_assunto,
          COUNT(*) FILTER (
            WHERE tribunal IS NULL OR btrim(tribunal) = ''
          ) AS sem_tribunal,
          COUNT(*) FILTER (
            WHERE orgao_julgador IS NULL OR btrim(orgao_julgador) = ''
              OR orgao_julgador = '-'
          ) AS sem_orgao,
          COUNT(*) FILTER (WHERE uf IS NULL AND ramo = 'estadual') AS uf_ausente_estadual,
          COUNT(*) FILTER (WHERE uf IS NULL AND ramo = 'federal') AS uf_nao_aplicavel_federal,
          COUNT(*) FILTER (WHERE uf IS NULL AND COALESCE(ramo, '') NOT IN ('estadual', 'federal'))
            AS uf_nula_outro,
          COUNT(*) FILTER (WHERE data_ajuizamento_dt IS NULL) AS sem_ajuiz_dt,
          COUNT(*) FILTER (WHERE data_ultimo_movimento_dt IS NULL) AS sem_mov_dt,
          COUNT(*) FILTER (WHERE data_ajuizamento_dt < DATE '1990-01-01') AS ajuiz_antes_1990,
          COUNT(*) FILTER (WHERE data_ajuizamento_dt > CURRENT_DATE) AS ajuiz_futuro,
          COUNT(*) FILTER (WHERE data_ultimo_movimento_dt > CURRENT_DATE) AS mov_futuro,
          COUNT(*) FILTER (
            WHERE data_ultimo_movimento_dt IS NOT NULL
              AND data_ajuizamento_dt IS NOT NULL
              AND data_ultimo_movimento_dt < data_ajuizamento_dt
          ) AS mov_antes_ajuiz,
          COUNT(*) FILTER (WHERE mais_tramitacoes) AS capa_incompleta
        FROM {P} p
        {where}
        """,
        params,
    )


def cobertura_coleta():
    """Data de coleta/atualização vs ajuizamento, por instituição. Sem recorte."""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          COUNT(p.id) AS ocorrencias,
          MIN(p.coletado_em) AS coletado_min,
          MAX(p.coletado_em) AS coletado_max,
          MIN(p.atualizado_em) AS atualizado_min,
          MAX(p.atualizado_em) AS atualizado_max,
          MIN(p.data_ajuizamento_dt) AS ajuiz_min,
          MAX(p.data_ajuizamento_dt) AS ajuiz_max
        FROM {I} i
        LEFT JOIN {P} p ON p.instituicao_id = i.id
        GROUP BY i.slug
        ORDER BY i.slug
        """
    )


def panorama_institucional(recorte: dict | None = None):
    """Uma linha por instituição cadastrada, com exclusivos/compartilhados no recorte."""
    clause, params = clausula_recorte(recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        WITH recorte AS (
          SELECT p.instituicao_id, p.numero_processo, p.assunto, p.uf
          FROM {P} p
          JOIN {I} i ON i.id = p.instituicao_id
          {where}
        ),
        mult AS (
          SELECT numero_processo, COUNT(DISTINCT instituicao_id) AS n_inst
          FROM recorte
          GROUP BY numero_processo
        ),
        coleta AS (
          SELECT instituicao_id, COUNT(*) AS n_coleta
          FROM {P}
          GROUP BY instituicao_id
        )
        SELECT
          i.slug,
          i.nome,
          COUNT(r.numero_processo) AS n,
          COUNT(DISTINCT r.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE r.assunto ILIKE :cons) AS n_cons,
          COUNT(DISTINCT r.uf) FILTER (WHERE r.uf IS NOT NULL AND BTRIM(r.uf) <> '') AS n_ufs,
          COUNT(DISTINCT r.numero_processo) FILTER (WHERE m.n_inst = 1) AS exclusivos,
          COUNT(DISTINCT r.numero_processo) FILTER (WHERE m.n_inst > 1) AS compartilhados,
          COALESCE(MAX(c.n_coleta), 0) AS n_coleta
        FROM {I} i
        LEFT JOIN recorte r ON r.instituicao_id = i.id
        LEFT JOIN mult m ON m.numero_processo = r.numero_processo
        LEFT JOIN coleta c ON c.instituicao_id = i.id
        GROUP BY i.slug, i.nome
        ORDER BY n DESC
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def assunto_por_banco(recorte: dict | None = None, limite_assunto: int = 40):
    clause, params = clausula_recorte(recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.assunto, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.assunto
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": int(limite_assunto) * 12},
    )


def classe_por_banco(recorte: dict | None = None, limite: int = 80):
    clause, params = clausula_recorte(recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.classe, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.classe
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def top_classe_geral(limite: int = 25, assuntos: list[str] | None = None, recorte: dict | None = None):
    clause, params = _where(assuntos, recorte)
    where = f"WHERE {clause}" if clause else ""
    join_i = f" JOIN {I} i ON i.id = p.instituicao_id" if recorte else ""
    return ler_sql(
        f"""
        SELECT p.classe, COUNT(*) AS n
        FROM {P} p{join_i}
        {where}
        GROUP BY p.classe
        ORDER BY n DESC
        LIMIT :limite
        """,
        {**params, "limite": limite},
    )


def ramo_por_banco(recorte: dict | None = None):
    clause, params = clausula_recorte(recorte)
    where = f"WHERE {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, p.ramo, p.cnj_justica, COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY i.slug, p.ramo, p.cnj_justica
        """,
        params,
    )


_TRUNC = {"mes": "month", "trimestre": "quarter", "ano": "year"}
_AJUIZ_OK = """
p.data_ajuizamento_dt IS NOT NULL
AND p.data_ajuizamento_dt >= DATE '1990-01-01'
AND p.data_ajuizamento_dt <= CURRENT_DATE
"""
_MOV_OK = """
p.data_ultimo_movimento_dt IS NOT NULL
AND p.data_ultimo_movimento_dt >= DATE '1990-01-01'
AND p.data_ultimo_movimento_dt <= CURRENT_DATE
AND (p.data_ajuizamento_dt IS NULL OR p.data_ultimo_movimento_dt >= p.data_ajuizamento_dt)
"""


def referencia_temporal():
    """Data de referência efetiva da capa local, sem sentinelas nem datas futuras."""
    return ler_sql(
        f"""
        SELECT
          MAX(data_ajuizamento_dt) FILTER (
            WHERE data_ajuizamento_dt >= DATE '1990-01-01'
              AND data_ajuizamento_dt <= CURRENT_DATE
          ) AS data_ref_ajuiz,
          MAX(data_ultimo_movimento_dt) FILTER (
            WHERE data_ultimo_movimento_dt >= DATE '1990-01-01'
              AND data_ultimo_movimento_dt <= CURRENT_DATE
          ) AS data_ref_mov,
          COUNT(*) FILTER (WHERE data_ajuizamento_dt < DATE '1990-01-01') AS ajuiz_antes_1990,
          COUNT(*) FILTER (WHERE data_ultimo_movimento_dt > CURRENT_DATE) AS mov_futuro
        FROM {P}
        """
    )


def serie_temporal_total(recorte: dict | None = None, granularidade: str = "mes"):
    trunc = _TRUNC.get(granularidade, "month")
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          COUNT(*) AS ocorrencias,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS cons_ocorrencias,
          COUNT(DISTINCT p.numero_processo) FILTER (WHERE p.assunto ILIKE :cons) AS cons_cnj
        FROM {_JOIN}
        WHERE {_AJUIZ_OK}{extra}
        GROUP BY 1
        ORDER BY 1
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def serie_temporal_instituicao(recorte: dict | None = None, granularidade: str = "mes"):
    trunc = _TRUNC.get(granularidade, "month")
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          COUNT(*) AS ocorrencias,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS cons_ocorrencias
        FROM {_JOIN}
        WHERE {_AJUIZ_OK}{extra}
        GROUP BY i.slug, 2
        ORDER BY 2, i.slug
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def serie_temporal_assunto(recorte: dict | None = None, granularidade: str = "mes", limite: int = 16):
    trunc = _TRUNC.get(granularidade, "month")
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        WITH top AS (
          SELECT p.assunto
          FROM {_JOIN}
          WHERE {_AJUIZ_OK}{extra}
            AND p.assunto IS NOT NULL AND BTRIM(p.assunto) <> ''
          GROUP BY p.assunto
          ORDER BY COUNT(*) DESC
          LIMIT :limite
        )
        SELECT
          p.assunto,
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          COUNT(*) AS ocorrencias,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos
        FROM {_JOIN}
        JOIN top t ON t.assunto = p.assunto
        WHERE {_AJUIZ_OK}{extra}
        GROUP BY p.assunto, 2
        ORDER BY 2
        """,
        {**params, "limite": limite},
    )


def serie_temporal_uf(recorte: dict | None = None, granularidade: str = "mes"):
    trunc = _TRUNC.get(granularidade, "month")
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          p.uf,
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          COUNT(*) AS ocorrencias,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS cons_ocorrencias
        FROM {_JOIN}
        WHERE {_AJUIZ_OK}{extra}
          AND p.uf IS NOT NULL AND BTRIM(p.uf) <> ''
        GROUP BY p.uf, 2
        ORDER BY 2, p.uf
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def recencia_movimento(recorte: dict | None = None, data_ref: str | None = None):
    recorte = recorte_referencia(recorte, sem=("periodo_ini", "periodo_fim"))
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    params["data_ref"] = data_ref
    return ler_sql(
        f"""
        SELECT
          i.slug,
          COUNT(*) FILTER (WHERE {_MOV_OK}) AS com_mov_valido,
          COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt IS NULL) AS sem_mov,
          COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt > CURRENT_DATE) AS mov_futuro,
          percentile_cont(0.25) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) FILTER (WHERE {_MOV_OK}) AS p25,
          percentile_cont(0.50) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) FILTER (WHERE {_MOV_OK}) AS p50,
          percentile_cont(0.75) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) FILTER (WHERE {_MOV_OK}) AS p75,
          percentile_cont(0.90) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) FILTER (WHERE {_MOV_OK}) AS p90,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) <= 30) AS f_30,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) BETWEEN 31 AND 90) AS f_90,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) BETWEEN 91 AND 180) AS f_180,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) BETWEEN 181 AND 365) AS f_365,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) BETWEEN 366 AND 730) AS f_730,
          COUNT(*) FILTER (WHERE {_MOV_OK} AND (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt) > 730) AS f_730m,
          percentile_cont(0.50) WITHIN GROUP (
            ORDER BY (p.data_ultimo_movimento_dt - p.data_ajuizamento_dt)
          ) FILTER (
            WHERE {_MOV_OK} AND p.data_ajuizamento_dt >= DATE '1990-01-01'
          ) AS med_intervalo_dias
        FROM {_JOIN}
        WHERE TRUE{extra}
        GROUP BY i.slug
        """,
        params,
    )


def recencia_movimento_assunto(recorte: dict | None = None, data_ref: str | None = None, limite: int = 12):
    recorte = recorte_referencia(recorte, sem=("periodo_ini", "periodo_fim"))
    clause, params = clausula_recorte(recorte)
    extra = f" AND {clause}" if clause else ""
    params["data_ref"] = data_ref
    params["limite"] = limite
    return ler_sql(
        f"""
        WITH top AS (
          SELECT p.assunto
          FROM {_JOIN}
          WHERE {_MOV_OK}{extra}
            AND p.assunto IS NOT NULL AND BTRIM(p.assunto) <> ''
          GROUP BY p.assunto
          ORDER BY COUNT(*) DESC
          LIMIT :limite
        )
        SELECT
          p.assunto,
          COUNT(*) AS n,
          percentile_cont(0.50) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) AS p50
        FROM {_JOIN}
        JOIN top t ON t.assunto = p.assunto
        WHERE {_MOV_OK}{extra}
        GROUP BY p.assunto
        ORDER BY n DESC
        """,
        params,
    )


def amostra_estrutura_partes():
    """Só contagens e tamanhos. Não devolve texto de partes."""
    return ler_sql(
        f"""
        SELECT
          COUNT(*) AS ocorrencias,
          COUNT(p.partes) AS com_partes,
          ROUND(AVG(CHAR_LENGTH(p.partes)) FILTER (WHERE p.partes IS NOT NULL)) AS tam_medio,
          COUNT(*) FILTER (WHERE p.partes ILIKE '%polo%') AS menciona_polo,
          COUNT(*) FILTER (WHERE p.partes ~ '[0-9]{{14}}') AS menciona_14_digitos
        FROM {P} p
        """
    )


def _sql_where(recorte: dict | None) -> tuple[str, dict]:
    clause, params = clausula_recorte(recorte)
    return (f"WHERE {clause}" if clause else ""), params


def panorama_processual(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT
          COUNT(*) AS ocorrencias,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE p.assunto ILIKE :cons) AS ocorrencias_consignado,
          COUNT(DISTINCT p.numero_processo) FILTER (WHERE p.assunto ILIKE :cons) AS cnj_consignado,
          COUNT(DISTINCT p.assunto) FILTER (WHERE p.assunto IS NOT NULL AND BTRIM(p.assunto) <> '') AS n_assuntos,
          COUNT(DISTINCT p.classe) FILTER (WHERE p.classe IS NOT NULL AND BTRIM(p.classe) <> '' AND p.classe <> '-') AS n_classes,
          COUNT(DISTINCT p.tribunal) FILTER (WHERE p.tribunal IS NOT NULL AND BTRIM(p.tribunal) <> '') AS n_tribunais,
          COUNT(DISTINCT p.orgao_julgador) FILTER (
            WHERE p.orgao_julgador IS NOT NULL AND BTRIM(p.orgao_julgador) <> '' AND p.orgao_julgador <> '-'
          ) AS n_orgaos,
          COUNT(*) FILTER (WHERE p.mais_tramitacoes) AS capa_incompleta,
          COUNT(*) FILTER (WHERE p.classe IS NOT NULL AND BTRIM(p.classe) <> '' AND p.classe <> '-') AS com_classe,
          COUNT(*) FILTER (WHERE p.assunto IS NOT NULL AND BTRIM(p.assunto) <> '') AS com_assunto,
          COUNT(*) FILTER (WHERE p.tribunal IS NOT NULL AND BTRIM(p.tribunal) <> '') AS com_tribunal,
          COUNT(*) FILTER (
            WHERE p.orgao_julgador IS NOT NULL AND BTRIM(p.orgao_julgador) <> '' AND p.orgao_julgador <> '-'
          ) AS com_orgao,
          COUNT(*) FILTER (WHERE p.ramo IS NOT NULL AND BTRIM(p.ramo) <> '') AS com_ramo,
          COUNT(*) FILTER (WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '') AS com_uf,
          COUNT(*) FILTER (WHERE p.data_ajuizamento_dt IS NOT NULL) AS com_ajuiz,
          COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt IS NOT NULL) AS com_mov
        FROM {_JOIN}
        {where}
        """,
        {**params, "cons": PADRAO_CONSIGNADO},
    )


def ranking_dimensao(coluna: str, recorte: dict | None = None, limite: int = 25):
    mapa = {
        "assunto": "p.assunto",
        "classe": "p.classe",
        "tribunal": "p.tribunal",
        "orgao": "p.orgao_julgador",
        "ramo": "p.ramo",
        "uf": "p.uf",
    }
    campo = mapa.get(coluna)
    if not campo:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    extra = f" AND {campo} IS NOT NULL AND BTRIM({campo}::text) <> ''"
    if coluna in {"classe", "orgao"}:
        extra += f" AND {campo} <> '-'"
    base = where if where else "WHERE TRUE"
    return ler_sql(
        f"""
        WITH tot AS (
          SELECT COUNT(*) AS total_n FROM {_JOIN} {where}
        ),
        rank AS (
          SELECT {campo} AS rotulo, COUNT(*) AS n, COUNT(DISTINCT p.numero_processo) AS cnj
          FROM {_JOIN}
          {base}{extra}
          GROUP BY 1
          ORDER BY n DESC
          LIMIT :limite
        )
        SELECT rank.rotulo, rank.n, rank.cnj, tot.total_n
        FROM rank CROSS JOIN tot
        ORDER BY rank.n DESC
        """,
        {**params, "limite": int(limite)},
    )


def ranking_completo(coluna: str, recorte: dict | None = None):
    mapa = {
        "assunto": "p.assunto",
        "classe": "p.classe",
        "tribunal": "p.tribunal",
        "ramo": "p.ramo",
        "uf": "p.uf",
    }
    campo = mapa.get(coluna)
    if not campo:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    extra = f"{' AND' if where else 'WHERE'} {campo} IS NOT NULL AND BTRIM({campo}::text) <> ''"
    return ler_sql(
        f"""
        SELECT {campo} AS rotulo, COUNT(*) AS n
        FROM {_JOIN}
        {where}{extra}
        GROUP BY 1
        """,
        params,
    )


def cruzamento_dims(col_a: str, col_b: str, recorte: dict | None = None, limite: int = 40):
    a, b = DIM_SQL.get(col_a), DIM_SQL.get(col_b)
    if not a or not b:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH tot AS (SELECT COUNT(*) AS total_n FROM {_JOIN} {where}),
        rank AS (
          SELECT {a} AS dim_a, {b} AS dim_b, COUNT(*) AS n
          FROM {_JOIN}
          {where}
          GROUP BY 1, 2
          ORDER BY n DESC
          LIMIT :limite
        )
        SELECT rank.dim_a, rank.dim_b, rank.n, tot.total_n
        FROM rank CROSS JOIN tot
        ORDER BY rank.n DESC
        """,
        {**params, "limite": int(limite)},
    )


def inst_por_dimensao(coluna: str, recorte: dict | None = None, limite_cat: int = 20):
    mapa = {
        "assunto": "p.assunto",
        "classe": "p.classe",
        "tribunal": "p.tribunal",
        "ramo": "p.ramo",
        "uf": "p.uf",
    }
    campo = mapa.get(coluna)
    if not campo:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    extra = f"{' AND' if where else 'WHERE'} {campo} IS NOT NULL AND BTRIM({campo}::text) <> ''"
    return ler_sql(
        f"""
        WITH top AS (
          SELECT {campo} AS rotulo
          FROM {_JOIN}
          {where}{extra}
          GROUP BY 1
          ORDER BY COUNT(*) DESC
          LIMIT :limite
        )
        SELECT i.slug, {campo} AS rotulo, COUNT(*) AS n
        FROM {_JOIN}
        JOIN top t ON t.rotulo = {campo}
        {where}
        GROUP BY i.slug, {campo}
        """,
        {**params, "limite": int(limite_cat)},
    )


def shares_inst_categoria(coluna: str, recorte: dict | None = None):
    """Todas as categorias do recorte — para similaridade. Sem LIMIT."""
    campo = DIM_SQL.get(coluna) if coluna != "slug" else None
    if coluna == "slug" or not campo:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    extra = f"{' AND' if where else 'WHERE'} {campo} IS NOT NULL AND BTRIM({campo}::text) <> ''"
    return ler_sql(
        f"""
        SELECT i.slug, {campo} AS rotulo, COUNT(*) AS n
        FROM {_JOIN}
        {where}{extra}
        GROUP BY i.slug, {campo}
        """,
        params,
    )


def serie_dimensao(coluna: str, recorte: dict | None = None, granularidade: str = "ano", limite: int = 8):
    trunc = {"mes": "month", "trimestre": "quarter", "ano": "year"}.get(granularidade, "year")
    mapa = {"assunto": "p.assunto", "classe": "p.classe", "tribunal": "p.tribunal"}
    campo = mapa.get(coluna)
    if not campo:
        raise ValueError("dimensão inválida")
    where, params = _sql_where(recorte)
    extra = f" AND {clause}" if (clause := clausula_recorte(recorte)[0]) else ""
    return ler_sql(
        f"""
        WITH top AS (
          SELECT {campo} AS rotulo
          FROM {_JOIN}
          WHERE p.data_ajuizamento_dt >= DATE '1990-01-01'
            AND p.data_ajuizamento_dt <= CURRENT_DATE
            {extra}
            AND {campo} IS NOT NULL AND BTRIM({campo}::text) <> ''
          GROUP BY 1
          ORDER BY COUNT(*) DESC
          LIMIT :limite
        )
        SELECT
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          {campo} AS rotulo,
          COUNT(*) AS n
        FROM {_JOIN}
        JOIN top t ON t.rotulo = {campo}
        WHERE p.data_ajuizamento_dt >= DATE '1990-01-01'
          AND p.data_ajuizamento_dt <= CURRENT_DATE
          {extra}
        GROUP BY 1, {campo}
        ORDER BY 1
        """,
        {**params, "limite": int(limite)},
    )


def heatmap_assunto_classe(recorte: dict | None = None, n_assunto: int = 12, n_classe: int = 10):
    where, params = _sql_where(recorte)
    extra_a = f"{' AND' if where else 'WHERE'} p.assunto IS NOT NULL AND BTRIM(p.assunto) <> ''"
    extra_c = f"{' AND' if where else 'WHERE'} p.classe IS NOT NULL AND BTRIM(p.classe) <> '' AND p.classe <> '-'"
    return ler_sql(
        f"""
        WITH tot AS (SELECT COUNT(*) AS total_n FROM {_JOIN} {where}),
        ta AS (
          SELECT p.assunto FROM {_JOIN} {where}{extra_a}
          GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT :na
        ),
        tc AS (
          SELECT p.classe FROM {_JOIN} {where}{extra_c}
          GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT :nc
        ),
        ta_n AS (SELECT p.assunto, COUNT(*) n_assunto FROM {_JOIN} {where} GROUP BY 1),
        tc_n AS (SELECT p.classe, COUNT(*) n_classe FROM {_JOIN} {where} GROUP BY 1)
        SELECT
          p.assunto AS dim_a,
          p.classe AS dim_b,
          COUNT(*) AS n,
          tot.total_n,
          ta_n.n_assunto,
          tc_n.n_classe
        FROM {_JOIN}
        JOIN ta ON ta.assunto = p.assunto
        JOIN tc ON tc.classe = p.classe
        JOIN ta_n ON ta_n.assunto = p.assunto
        JOIN tc_n ON tc_n.classe = p.classe
        CROSS JOIN tot
        {where}
        GROUP BY p.assunto, p.classe, tot.total_n, ta_n.n_assunto, tc_n.n_classe
        """,
        {**params, "na": int(n_assunto), "nc": int(n_classe)},
    )


def dim_classes(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    extra = "p.classe IS NOT NULL AND BTRIM(p.classe) <> '' AND p.classe <> '-'"
    cond = f"{where} AND {extra}" if where else f"WHERE {extra}"
    return ler_sql(
        f"""
        SELECT p.classe AS valor, COUNT(*) AS n
        FROM {_JOIN}
        {cond}
        GROUP BY 1
        ORDER BY n DESC
        LIMIT 80
        """,
        params,
    )


def dim_tribunais(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    extra = "p.tribunal IS NOT NULL AND BTRIM(p.tribunal) <> ''"
    cond = f"{where} AND {extra}" if where else f"WHERE {extra}"
    return ler_sql(
        f"""
        SELECT p.tribunal AS valor, COUNT(*) AS n
        FROM {_JOIN}
        {cond}
        GROUP BY 1
        ORDER BY n DESC
        """,
        params,
    )


def explorer_contar(recorte: dict | None = None, modo: str = "ocorrencia"):
    where, params = _sql_where(recorte)
    if modo == "cnj":
        sql = f"""
        SELECT COUNT(*) AS n FROM (
          SELECT p.numero_processo FROM {_JOIN} {where} GROUP BY p.numero_processo
        ) s
        """
    else:
        sql = f"SELECT COUNT(*) AS n FROM {_JOIN} {where}"
    return ler_sql(sql, params)


def explorer_pagina(
    recorte: dict | None = None,
    modo: str = "ocorrencia",
    ordem: str = "ajuiz",
    desc: bool = True,
    pagina: int = 1,
    tamanho: int = 25,
):
    where, params = _sql_where(recorte)
    tamanho = max(1, min(int(tamanho), PAGINA_MAX))
    pagina = max(1, int(pagina))
    offset = (pagina - 1) * tamanho
    direcao = "DESC" if desc else "ASC"
    if modo == "cnj":
        col = _EXPLORER_ORDEM.get(ordem, "data_ajuizamento_dt")
        if col == "numero_processo":
            order = f"g.numero_processo {direcao}"
        elif col == "n_inst":
            order = f"g.n_inst {direcao} NULLS LAST, g.numero_processo"
        elif col in {"data_ajuizamento_dt", "data_ultimo_movimento_dt", "tribunal", "classe"}:
            order = f"g.{col} {direcao} NULLS LAST, g.numero_processo"
        else:
            order = f"g.data_ajuizamento_dt {direcao} NULLS LAST"
        sql = f"""
        SELECT
          g.numero_processo,
          g.n_inst,
          g.instituicoes,
          g.assunto,
          g.classe,
          g.tribunal,
          g.orgao_julgador,
          g.uf,
          g.ramo,
          g.data_ajuizamento_dt,
          g.data_ultimo_movimento_dt,
          g.mais_tramitacoes,
          g.n_ass, g.n_cls, g.n_trib, g.n_org, g.n_uf, g.n_ramo
        FROM (
          SELECT
            p.numero_processo,
            COUNT(DISTINCT i.slug) AS n_inst,
            STRING_AGG(DISTINCT i.slug, ', ' ORDER BY i.slug) AS instituicoes,
            MIN(p.assunto) AS assunto,
            MIN(p.classe) AS classe,
            MIN(p.tribunal) AS tribunal,
            MIN(p.orgao_julgador) AS orgao_julgador,
            MIN(p.uf) AS uf,
            MIN(p.ramo) AS ramo,
            MIN(p.data_ajuizamento_dt) AS data_ajuizamento_dt,
            MAX(p.data_ultimo_movimento_dt) AS data_ultimo_movimento_dt,
            BOOL_OR(p.mais_tramitacoes) AS mais_tramitacoes,
            COUNT(DISTINCT p.assunto) AS n_ass,
            COUNT(DISTINCT p.classe) AS n_cls,
            COUNT(DISTINCT p.tribunal) AS n_trib,
            COUNT(DISTINCT p.orgao_julgador) AS n_org,
            COUNT(DISTINCT p.uf) AS n_uf,
            COUNT(DISTINCT p.ramo) AS n_ramo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
        ) g
        ORDER BY {order}
        LIMIT :lim OFFSET :off
        """
    else:
        col = {
            "cnj": "p.numero_processo",
            "ajuiz": "p.data_ajuizamento_dt",
            "mov": "p.data_ultimo_movimento_dt",
            "tribunal": "p.tribunal",
            "classe": "p.classe",
        }.get(ordem, "p.data_ajuizamento_dt")
        sql = f"""
        SELECT
          i.slug,
          i.nome,
          p.numero_processo,
          p.assunto,
          p.classe,
          p.tribunal,
          p.orgao_julgador,
          p.uf,
          p.ramo,
          p.cnj_justica,
          p.data_ajuizamento_dt,
          p.data_ultimo_movimento_dt,
          p.mais_tramitacoes,
          p.coletado_em,
          p.atualizado_em
        FROM {_JOIN}
        {where}
        ORDER BY {col} {direcao} NULLS LAST, p.numero_processo
        LIMIT :lim OFFSET :off
        """
    return ler_sql(sql, {**params, "lim": tamanho, "off": offset})


def explorer_exportar(recorte: dict | None = None, modo: str = "ocorrencia", limite: int = EXPORT_LIMITE):
    return explorer_pagina(recorte=recorte, modo=modo, ordem="ajuiz", desc=True, pagina=1, tamanho=min(int(limite), EXPORT_LIMITE))


def explorer_detalhe(numero: str):
    digits = "".join(c for c in str(numero or "") if c.isdigit())
    if not digits:
        return ler_sql("SELECT 1 WHERE FALSE")
    return ler_sql(
        f"""
        SELECT
          i.slug,
          i.nome,
          p.numero_processo,
          p.assunto,
          p.classe,
          p.tribunal,
          p.orgao_julgador,
          p.uf,
          p.ramo,
          p.cnj_justica,
          p.data_ajuizamento_dt,
          p.data_ultimo_movimento_dt,
          p.mais_tramitacoes,
          p.coletado_em,
          p.atualizado_em
        FROM {_JOIN}
        WHERE regexp_replace(p.numero_processo, '\\D', '', 'g') LIKE :cnj
        ORDER BY i.slug
        """,
        {"cnj": digits[:20] if len(digits) >= 20 else f"%{digits}%"},
    )


def qualidade_panorama(recorte: dict | None = None):
    """Agregados de qualidade no recorte. DV CNJ fica em qualidade_cnj_dv (consulta pesada sob demanda)."""
    from jusbr_analises.qualidade import (
        ASS_OK,
        AJUIZ_OK,
        CLS_OK,
        CNJ_FMT,
        MOV_OK,
        ORG_OK,
        RAMO_OK,
        TRIB_OK,
        TPU_OK,
        UFS_SQL,
    )

    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH tot AS (
          SELECT
            COUNT(*) AS ocorrencias,
            COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
            COUNT(DISTINCT p.instituicao_id) AS inst_recorte,
            COUNT(*) FILTER (WHERE {ASS_OK}) AS com_assunto,
            COUNT(*) FILTER (WHERE {CLS_OK}) AS com_classe,
            COUNT(*) FILTER (WHERE {TRIB_OK}) AS com_tribunal,
            COUNT(*) FILTER (WHERE {ORG_OK}) AS com_orgao,
            COUNT(*) FILTER (WHERE {RAMO_OK}) AS com_ramo,
            COUNT(*) FILTER (WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '') AS com_uf,
            COUNT(*) FILTER (WHERE {AJUIZ_OK}) AS com_ajuiz,
            COUNT(*) FILTER (WHERE {MOV_OK}) AS com_mov,
            COUNT(*) FILTER (WHERE {AJUIZ_OK} AND {MOV_OK}) AS com_ajuiz_e_mov,
            COUNT(*) FILTER (WHERE p.coletado_em IS NOT NULL) AS com_coleta,
            COUNT(*) FILTER (WHERE p.atualizado_em IS NOT NULL) AS com_atualizacao,
            COUNT(*) FILTER (WHERE {TPU_OK}) AS com_tpu,
            COUNT(*) FILTER (WHERE p.mais_tramitacoes IS TRUE) AS capa_incompleta,
            COUNT(*) FILTER (WHERE p.mais_tramitacoes IS NOT TRUE) AS capa_completa,
            COUNT(*) FILTER (WHERE NOT ({CNJ_FMT})) AS cnj_formato_invalido,
            COUNT(*) FILTER (WHERE {CNJ_FMT}) AS cnj_formato_ok,
            COUNT(*) FILTER (WHERE p.ramo = 'estadual') AS estadual,
            COUNT(*) FILTER (WHERE p.ramo = 'federal') AS federal,
            COUNT(*) FILTER (WHERE COALESCE(p.ramo, '') NOT IN ('estadual', 'federal')) AS outro_ramo,
            COUNT(*) FILTER (WHERE p.uf IS NULL AND p.ramo = 'estadual') AS uf_ausente_estadual,
            COUNT(*) FILTER (WHERE p.uf IS NULL AND p.ramo = 'federal') AS uf_nao_aplicavel_federal,
            COUNT(*) FILTER (
              WHERE p.uf IS NULL AND COALESCE(p.ramo, '') NOT IN ('estadual', 'federal')
            ) AS uf_nula_outro,
            COUNT(*) FILTER (
              WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '' AND p.uf NOT IN ({UFS_SQL})
            ) AS uf_invalida,
            COUNT(*) FILTER (WHERE p.data_ajuizamento_dt IS NULL) AS sem_ajuiz_dt,
            COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt IS NULL) AS sem_mov_dt,
            COUNT(*) FILTER (WHERE p.data_ajuizamento_dt < DATE '1990-01-01') AS ajuiz_antes_1990,
            COUNT(*) FILTER (WHERE p.data_ajuizamento_dt > CURRENT_DATE) AS ajuiz_futuro,
            COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt > CURRENT_DATE) AS mov_futuro,
            COUNT(*) FILTER (
              WHERE p.data_ultimo_movimento_dt IS NOT NULL
                AND p.data_ajuizamento_dt IS NOT NULL
                AND p.data_ultimo_movimento_dt < p.data_ajuizamento_dt
            ) AS mov_antes_ajuiz,
            COUNT(*) FILTER (WHERE p.coletado_em IS NULL) AS sem_coleta,
            MIN(p.coletado_em) AS coleta_min,
            MAX(p.coletado_em) AS coleta_max,
            MIN(p.atualizado_em) AS atualizado_min,
            MAX(p.atualizado_em) AS atualizado_max
          FROM {_JOIN}
          {where}
        ),
        dup AS (
          SELECT COUNT(*) AS pares_duplicados
          FROM (
            SELECT p.instituicao_id, p.numero_processo
            FROM {_JOIN}
            {where}
            GROUP BY p.instituicao_id, p.numero_processo
            HAVING COUNT(*) > 1
          ) d
        ),
        mult AS (
          SELECT
            COUNT(*) FILTER (WHERE n_inst > 1) AS compartilhados,
            COUNT(*) FILTER (WHERE n_inst = 1) AS exclusivos
          FROM (
            SELECT COUNT(DISTINCT p.instituicao_id) AS n_inst
            FROM {_JOIN}
            {where}
            GROUP BY p.numero_processo
          ) s
        )
        SELECT tot.*, dup.pares_duplicados, mult.compartilhados, mult.exclusivos
        FROM tot CROSS JOIN dup CROSS JOIN mult
        """,
        params,
    )


def qualidade_cnj_dv(recorte: dict | None = None):
    """Validação módulo 97 em SQL agregado (não há um SELECT por processo)."""
    from jusbr_analises.qualidade import DV_NOK, DV_OK, CNJ_FMT

    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT
          COUNT(*) FILTER (WHERE {CNJ_FMT}) AS avaliados,
          COUNT(*) FILTER (WHERE {DV_OK}) AS dv_ok,
          COUNT(*) FILTER (WHERE {DV_NOK}) AS dv_invalido
        FROM {_JOIN}
        {where}
        """,
        params,
    )


def qualidade_por_instituicao(recorte: dict | None = None):
    from jusbr_analises.qualidade import ASS_OK, AJUIZ_OK, CLS_OK, CNJ_FMT, MOV_OK, ORG_OK, RAMO_OK, TRIB_OK, TPU_OK

    clause, params = clausula_recorte(recorte)
    join_extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT
          i.slug,
          COUNT(p.id) AS n,
          COUNT(DISTINCT p.numero_processo) AS cnj_unicos,
          COUNT(*) FILTER (WHERE {ASS_OK}) AS com_assunto,
          COUNT(*) FILTER (WHERE {CLS_OK}) AS com_classe,
          COUNT(*) FILTER (WHERE {TRIB_OK}) AS com_tribunal,
          COUNT(*) FILTER (WHERE {ORG_OK}) AS com_orgao,
          COUNT(*) FILTER (WHERE {RAMO_OK}) AS com_ramo,
          COUNT(*) FILTER (WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '') AS com_uf,
          COUNT(*) FILTER (WHERE {AJUIZ_OK}) AS com_ajuiz,
          COUNT(*) FILTER (WHERE {MOV_OK}) AS com_mov,
          COUNT(*) FILTER (WHERE p.coletado_em IS NOT NULL) AS com_coleta,
          COUNT(*) FILTER (WHERE {TPU_OK}) AS com_tpu,
          COUNT(*) FILTER (WHERE p.mais_tramitacoes IS NOT TRUE) AS capa_completa,
          COUNT(*) FILTER (WHERE p.mais_tramitacoes IS TRUE) AS capa_incompleta,
          COUNT(*) FILTER (WHERE p.ramo = 'estadual') AS estadual,
          COUNT(*) FILTER (WHERE p.uf IS NULL AND p.ramo = 'estadual') AS uf_ausente_estadual,
          COUNT(*) FILTER (WHERE NOT ({CNJ_FMT})) AS cnj_formato_invalido,
          COUNT(*) FILTER (WHERE p.data_ajuizamento_dt > CURRENT_DATE) AS ajuiz_futuro,
          COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt > CURRENT_DATE) AS mov_futuro,
          COUNT(*) FILTER (
            WHERE p.data_ultimo_movimento_dt IS NOT NULL
              AND p.data_ajuizamento_dt IS NOT NULL
              AND p.data_ultimo_movimento_dt < p.data_ajuizamento_dt
          ) AS mov_antes_ajuiz,
          COUNT(*) FILTER (WHERE p.data_ajuizamento_dt < DATE '1990-01-01') AS ajuiz_antes_1990,
          MAX(p.coletado_em) AS coleta_max,
          MAX(p.atualizado_em) AS atualizado_max
        FROM {I} i
        LEFT JOIN {P} p ON p.instituicao_id = i.id{join_extra}
        GROUP BY i.slug
        ORDER BY i.slug
        """,
        params,
    )


def qualidade_idade_coleta(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT
          CASE
            WHEN p.coletado_em IS NULL THEN 'sem_coleta'
            WHEN (CURRENT_DATE - p.coletado_em::date) <= 7 THEN '0_7'
            WHEN (CURRENT_DATE - p.coletado_em::date) <= 30 THEN '8_30'
            WHEN (CURRENT_DATE - p.coletado_em::date) <= 90 THEN '31_90'
            WHEN (CURRENT_DATE - p.coletado_em::date) <= 180 THEN '91_180'
            ELSE '181mais'
          END AS faixa,
          COUNT(*) AS n
        FROM {_JOIN}
        {where}
        GROUP BY 1
        ORDER BY 1
        """,
        params,
    )


def divergencias_cnj_recorte(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH mult AS (
          SELECT p.numero_processo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
          HAVING COUNT(DISTINCT p.instituicao_id) > 1
        ),
        attrs AS (
          SELECT
            m.numero_processo,
            COUNT(DISTINCT COALESCE(p.assunto, '')) AS n_assunto,
            COUNT(DISTINCT COALESCE(p.classe, '')) AS n_classe,
            COUNT(DISTINCT COALESCE(p.uf, '')) AS n_uf,
            COUNT(DISTINCT COALESCE(p.tribunal, '')) AS n_tribunal,
            COUNT(DISTINCT COALESCE(p.ramo, '')) AS n_ramo,
            COUNT(DISTINCT COALESCE(p.orgao_julgador, '')) AS n_orgao,
            COUNT(DISTINCT COALESCE(p.data_ajuizamento_dt::text, '')) AS n_ajuiz,
            COUNT(DISTINCT COALESCE(p.data_ultimo_movimento_dt::text, '')) AS n_mov,
            COUNT(DISTINCT p.mais_tramitacoes::int) AS n_capa
          FROM mult m
          JOIN {P} p ON p.numero_processo = m.numero_processo
          GROUP BY m.numero_processo
        )
        SELECT
          COUNT(*) AS cnj_compartilhados,
          COUNT(*) FILTER (WHERE n_assunto > 1) AS dif_assunto,
          COUNT(*) FILTER (WHERE n_classe > 1) AS dif_classe,
          COUNT(*) FILTER (WHERE n_uf > 1) AS dif_uf,
          COUNT(*) FILTER (WHERE n_tribunal > 1) AS dif_tribunal,
          COUNT(*) FILTER (WHERE n_ramo > 1) AS dif_ramo,
          COUNT(*) FILTER (WHERE n_orgao > 1) AS dif_orgao,
          COUNT(*) FILTER (WHERE n_ajuiz > 1) AS dif_ajuizamento,
          COUNT(*) FILTER (WHERE n_mov > 1) AS dif_movimento,
          COUNT(*) FILTER (WHERE n_capa > 1) AS dif_capa_incompleta,
          COUNT(*) FILTER (
            WHERE n_assunto > 1 OR n_classe > 1 OR n_uf > 1 OR n_tribunal > 1
               OR n_ramo > 1 OR n_orgao > 1 OR n_ajuiz > 1 OR n_capa > 1
          ) AS cnj_div_confirmavel
        FROM attrs
        """,
        params,
    )


_DIV_CONFIRM = (
    "n_assunto > 1 OR n_classe > 1 OR n_uf > 1 OR n_tribunal > 1 "
    "OR n_ramo > 1 OR n_orgao > 1 OR n_ajuiz > 1 OR n_capa > 1"
)


def _cte_div(where: str) -> str:
    return f"""
        WITH mult AS (
          SELECT p.numero_processo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
          HAVING COUNT(DISTINCT p.instituicao_id) > 1
        ),
        attrs AS (
          SELECT
            m.numero_processo,
            COUNT(DISTINCT COALESCE(p.assunto, '')) AS n_assunto,
            COUNT(DISTINCT COALESCE(p.classe, '')) AS n_classe,
            COUNT(DISTINCT COALESCE(p.uf, '')) AS n_uf,
            COUNT(DISTINCT COALESCE(p.tribunal, '')) AS n_tribunal,
            COUNT(DISTINCT COALESCE(p.ramo, '')) AS n_ramo,
            COUNT(DISTINCT COALESCE(p.orgao_julgador, '')) AS n_orgao,
            COUNT(DISTINCT COALESCE(p.data_ajuizamento_dt::text, '')) AS n_ajuiz,
            COUNT(DISTINCT COALESCE(p.data_ultimo_movimento_dt::text, '')) AS n_mov,
            COUNT(DISTINCT p.mais_tramitacoes::int) AS n_capa
          FROM mult m
          JOIN {P} p ON p.numero_processo = m.numero_processo
          GROUP BY m.numero_processo
        )
    """


def auditoria_div_contar(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        {_cte_div(where)}
        SELECT COUNT(*) AS n FROM attrs WHERE {_DIV_CONFIRM}
        """,
        params,
    )


def auditoria_div_pagina(recorte: dict | None = None, pagina: int = 1, tamanho: int = 25, limite_max: int | None = None):
    where, params = _sql_where(recorte)
    tamanho = max(1, min(int(tamanho), limite_max or PAGINA_MAX))
    pagina = max(1, int(pagina))
    return ler_sql(
        f"""
        {_cte_div(where)}
        SELECT
          numero_processo,
          (n_assunto > 1) AS dif_assunto,
          (n_classe > 1) AS dif_classe,
          (n_tribunal > 1) AS dif_tribunal,
          (n_orgao > 1) AS dif_orgao,
          (n_ramo > 1) AS dif_ramo,
          (n_uf > 1) AS dif_uf,
          (n_ajuiz > 1) AS dif_ajuiz,
          (n_mov > 1) AS dif_mov,
          (n_capa > 1) AS dif_capa
        FROM attrs
        WHERE {_DIV_CONFIRM}
        ORDER BY numero_processo
        LIMIT :lim OFFSET :off
        """,
        {**params, "lim": tamanho, "off": (pagina - 1) * tamanho},
    )


def auditoria_contar(regra_id: str, recorte: dict | None = None):
    from jusbr_analises.qualidade import regra as get_regra

    r = get_regra(regra_id)
    if not r:
        return ler_sql("SELECT 0 AS n")
    where, params = _sql_where(recorte)
    extra = f" AND {r.sql}"
    base = where if where else "WHERE TRUE"
    return ler_sql(f"SELECT COUNT(*) AS n FROM {_JOIN} {base}{extra}", params)


def auditoria_pagina(regra_id: str, recorte: dict | None = None, pagina: int = 1, tamanho: int = 25, limite_max: int | None = None):
    from jusbr_analises.qualidade import regra as get_regra

    r = get_regra(regra_id)
    if not r:
        return ler_sql("SELECT 1 WHERE FALSE")
    where, params = _sql_where(recorte)
    extra = f" AND {r.sql}"
    base = where if where else "WHERE TRUE"
    tamanho = max(1, min(int(tamanho), limite_max or PAGINA_MAX))
    pagina = max(1, int(pagina))
    return ler_sql(
        f"""
        SELECT
          i.slug,
          p.numero_processo,
          p.assunto,
          p.classe,
          p.tribunal,
          p.orgao_julgador,
          p.uf,
          p.ramo,
          p.data_ajuizamento_dt,
          p.data_ultimo_movimento_dt,
          p.mais_tramitacoes,
          p.coletado_em,
          p.atualizado_em
        FROM {_JOIN}
        {base}{extra}
        ORDER BY p.numero_processo, i.slug
        LIMIT :lim OFFSET :off
        """,
        {**params, "lim": tamanho, "off": (pagina - 1) * tamanho},
    )


def coorte_recencia(recorte: dict | None = None, granularidade: str = "ano", data_ref: str | None = None):
    trunc = {"mes": "month", "trimestre": "quarter", "ano": "year"}.get(granularidade, "year")
    where, params = _sql_where(recorte)
    extra = f" AND {clausula_recorte(recorte)[0]}" if clausula_recorte(recorte)[0] else ""
    params["data_ref"] = data_ref
    return ler_sql(
        f"""
        SELECT
          DATE_TRUNC('{trunc}', p.data_ajuizamento_dt)::date AS periodo,
          COUNT(*) AS n,
          COUNT(*) FILTER (WHERE p.data_ultimo_movimento_dt IS NULL) AS sem_mov,
          percentile_cont(0.50) WITHIN GROUP (
            ORDER BY (CAST(:data_ref AS date) - p.data_ultimo_movimento_dt)
          ) FILTER (
            WHERE p.data_ultimo_movimento_dt IS NOT NULL
              AND p.data_ultimo_movimento_dt >= DATE '1990-01-01'
              AND p.data_ultimo_movimento_dt <= CURRENT_DATE
          ) AS med_recencia
        FROM {_JOIN}
        WHERE p.data_ajuizamento_dt >= DATE '1990-01-01'
          AND p.data_ajuizamento_dt <= CURRENT_DATE
          {extra}
        GROUP BY 1
        ORDER BY 1
        """,
        params,
    )


def cruz_panorama(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH base AS (
          SELECT p.numero_processo, p.instituicao_id
          FROM {_JOIN}
          {where}
        ),
        mult AS (
          SELECT numero_processo, COUNT(DISTINCT instituicao_id) AS n_inst
          FROM base
          GROUP BY numero_processo
        )
        SELECT
          (SELECT COUNT(*) FROM base) AS ocorrencias,
          (SELECT COUNT(*) FROM mult) AS cnj_unicos,
          (SELECT COUNT(*) FILTER (WHERE n_inst = 1) FROM mult) AS exclusivos,
          (SELECT COUNT(*) FILTER (WHERE n_inst > 1) FROM mult) AS compartilhados,
          (SELECT MAX(n_inst) FROM mult) AS max_inst,
          (SELECT COUNT(DISTINCT instituicao_id) FROM base) AS n_instituicoes
        """,
        params,
    )


def cruz_multiplicidade(recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT n_inst, COUNT(*) AS cnjs
        FROM (
          SELECT p.numero_processo, COUNT(DISTINCT p.instituicao_id) AS n_inst
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
        ) s
        GROUP BY n_inst
        ORDER BY n_inst
        """,
        params,
    )


def cruz_pares(recorte: dict | None = None):
    """Interseção de CNJs distintos entre pares. Um par A×B, sem duplicar B×A."""
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH base AS (
          SELECT DISTINCT i.slug, p.numero_processo
          FROM {_JOIN}
          {where}
        ),
        vol AS (
          SELECT slug, COUNT(*) AS n FROM base GROUP BY slug
        ),
        pares AS (
          SELECT a.slug AS slug_a, b.slug AS slug_b, COUNT(*) AS intersecao
          FROM base a
          JOIN base b
            ON a.numero_processo = b.numero_processo
           AND a.slug < b.slug
          GROUP BY a.slug, b.slug
        )
        SELECT
          p.slug_a, p.slug_b, p.intersecao,
          va.n AS n_a, vb.n AS n_b
        FROM pares p
        JOIN vol va ON va.slug = p.slug_a
        JOIN vol vb ON vb.slug = p.slug_b
        ORDER BY p.intersecao DESC
        """,
        params,
    )


def cruz_volumes(recorte: dict | None = None):
    clause, params = clausula_recorte(recorte)
    join_extra = f" AND {clause}" if clause else ""
    return ler_sql(
        f"""
        SELECT i.slug, COUNT(DISTINCT p.numero_processo) AS cnj_unicos, COUNT(p.id) AS ocorrencias
        FROM {I} i
        LEFT JOIN {P} p ON p.instituicao_id = i.id{join_extra}
        GROUP BY i.slug
        ORDER BY i.slug
        """,
        params,
    )


def cruz_combos(recorte: dict | None = None, minimo: int = 3, limite: int = 24):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT combo, n_inst, COUNT(*) AS cnjs
        FROM (
          SELECT
            p.numero_processo,
            COUNT(DISTINCT i.slug) AS n_inst,
            STRING_AGG(DISTINCT i.slug, '|' ORDER BY i.slug) AS combo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
          HAVING COUNT(DISTINCT i.slug) >= :minimo
        ) s
        GROUP BY combo, n_inst
        ORDER BY cnjs DESC, n_inst DESC
        LIMIT :limite
        """,
        {**params, "minimo": int(minimo), "limite": int(limite)},
    )


def cruz_par_contar(slug_a: str, slug_b: str, recorte: dict | None = None):
    extra = f" AND {clausula_recorte(recorte)[0]}" if clausula_recorte(recorte)[0] else ""
    _, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT COUNT(*) AS n FROM (
          SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sa{extra}
          INTERSECT
          SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sb{extra}
        ) s
        """,
        {**params, "sa": slug_a, "sb": slug_b},
    )


def cruz_par_pagina(
    slug_a: str,
    slug_b: str,
    recorte: dict | None = None,
    pagina: int = 1,
    tamanho: int = 25,
    limite_max: int | None = None,
):
    extra = f" AND {clausula_recorte(recorte)[0]}" if clausula_recorte(recorte)[0] else ""
    _, params = _sql_where(recorte)
    tamanho = max(1, min(int(tamanho), limite_max or PAGINA_MAX))
    pagina = max(1, int(pagina))
    return ler_sql(
        f"""
        WITH comuns AS (
          SELECT numero_processo FROM (
            SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sa{extra}
            INTERSECT
            SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sb{extra}
          ) x
        )
        SELECT
          i.slug,
          p.numero_processo,
          p.assunto,
          p.classe,
          p.tribunal,
          p.uf,
          p.ramo,
          p.data_ajuizamento_dt
        FROM comuns c
        JOIN {P} p ON p.numero_processo = c.numero_processo
        JOIN {I} i ON i.id = p.instituicao_id
        WHERE i.slug IN (:sa, :sb)
        ORDER BY p.numero_processo, i.slug
        LIMIT :lim OFFSET :off
        """,
        {**params, "sa": slug_a, "sb": slug_b, "lim": tamanho, "off": (pagina - 1) * tamanho},
    )


def cruz_combo_contar(combo: str, recorte: dict | None = None):
    where, params = _sql_where(recorte)
    return ler_sql(
        f"""
        SELECT COUNT(*) AS n FROM (
          SELECT p.numero_processo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
          HAVING STRING_AGG(DISTINCT i.slug, '|' ORDER BY i.slug) = :combo
        ) s
        """,
        {**params, "combo": combo},
    )


def cruz_combo_pagina(combo: str, recorte: dict | None = None, pagina: int = 1, tamanho: int = 25):
    where, params = _sql_where(recorte)
    tamanho = max(1, min(int(tamanho), PAGINA_MAX))
    pagina = max(1, int(pagina))
    return ler_sql(
        f"""
        WITH hit AS (
          SELECT p.numero_processo
          FROM {_JOIN}
          {where}
          GROUP BY p.numero_processo
          HAVING STRING_AGG(DISTINCT i.slug, '|' ORDER BY i.slug) = :combo
        )
        SELECT
          i.slug,
          p.numero_processo,
          p.assunto,
          p.classe,
          p.tribunal,
          p.uf,
          p.data_ajuizamento_dt
        FROM hit h
        JOIN {P} p ON p.numero_processo = h.numero_processo
        JOIN {I} i ON i.id = p.instituicao_id
        ORDER BY p.numero_processo, i.slug
        LIMIT :lim OFFSET :off
        """,
        {**params, "combo": combo, "lim": tamanho, "off": (pagina - 1) * tamanho},
    )


def cruz_sankey(recorte: dict | None = None, n_assunto: int = 8, n_uf: int = 8):
    extra = f" AND {clausula_recorte(recorte)[0]}" if clausula_recorte(recorte)[0] else ""
    _, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH ta AS (
          SELECT p.assunto FROM {_JOIN}
          WHERE p.assunto IS NOT NULL AND BTRIM(p.assunto) <> '' {extra}
          GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT :na
        ),
        tu AS (
          SELECT p.uf FROM {_JOIN}
          WHERE p.uf IS NOT NULL AND BTRIM(p.uf) <> '' {extra}
          GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT :nu
        )
        SELECT i.slug, p.assunto, p.uf, COUNT(*) AS n
        FROM {_JOIN}
        JOIN ta ON ta.assunto = p.assunto
        JOIN tu ON tu.uf = p.uf
        WHERE TRUE {extra}
        GROUP BY i.slug, p.assunto, p.uf
        """,
        {**params, "na": int(n_assunto), "nu": int(n_uf)},
    )


def cruz_par_serie(slug_a: str, slug_b: str, recorte: dict | None = None):
    extra = f" AND {clausula_recorte(recorte)[0]}" if clausula_recorte(recorte)[0] else ""
    _, params = _sql_where(recorte)
    return ler_sql(
        f"""
        WITH comuns AS (
          SELECT numero_processo FROM (
            SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sa{extra}
            INTERSECT
            SELECT DISTINCT p.numero_processo FROM {_JOIN} WHERE i.slug = :sb{extra}
          ) x
        )
        SELECT
          EXTRACT(YEAR FROM p.data_ajuizamento_dt)::int AS ano,
          COUNT(DISTINCT p.numero_processo) AS cnjs
        FROM comuns c
        JOIN {P} p ON p.numero_processo = c.numero_processo
        WHERE p.data_ajuizamento_dt >= DATE '1990-01-01'
          AND p.data_ajuizamento_dt <= CURRENT_DATE
        GROUP BY 1
        ORDER BY 1
        """,
        {**params, "sa": slug_a, "sb": slug_b},
    )
