"""Fachada: notebook e dashboard chamam isto, não o SQL cru."""

from __future__ import annotations

import pandas as pd

from jusbr_analises import queries
from jusbr_analises.indices import iep_tabela, ql_tabela, status_instituicao
from jusbr_analises.invariantes import erros_reconcilicao, ocorrencias_adicionais, proporcao
from jusbr_analises.tratar import (
    enriquecer_assunto,
    enriquecer_banco,
    enriquecer_classe,
    enriquecer_ramo,
    eixo_geo,
    filtrar_anos_validos,
    nome_curto,
    rotulo_ramo,
)


class CapaAnalise:
    def qualidade(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = queries.qualidade_capa(assuntos=assuntos, recorte=recorte)
        if df.empty:
            return df
        row = df.iloc[0]
        extra = {
            "ocorrencias_adicionais": ocorrencias_adicionais(
                int(row["ocorrencias"]), int(row["cnj_unicos"])
            ),
            "part_consignado_ocorrencias": proporcao(
                int(row["ocorrencias_consignado"]), int(row["ocorrencias"])
            ),
            "part_consignado_unicos": proporcao(
                int(row["cnj_consignado"]), int(row["cnj_unicos"])
            ),
        }
        for k, v in extra.items():
            df[k] = v
        return df

    def erros_totais(self, assuntos: list[str] | None = None) -> list[str]:
        q = self.qualidade(assuntos=assuntos)
        if q.empty:
            return ["qualidade vazia"]
        r = q.iloc[0]
        bancos = self.bancos(assuntos=assuntos)
        return erros_reconcilicao(
            ocorrencias=int(r["ocorrencias"]),
            cnj_unicos=int(r["cnj_unicos"]),
            compartilhados=int(r["compartilhados"]),
            exclusivos=int(r["exclusivos"]),
            soma_ocorrencias_por_instituicao=int(bancos["n"].sum()),
            soma_unicos_por_instituicao=int(bancos["cnj_unicos"].sum())
            if "cnj_unicos" in bancos.columns
            else None,
        )

    def bancos(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.por_banco(assuntos=assuntos, recorte=recorte))
        if df.empty:
            return df
        if "n_coleta" in df.columns:
            df["status_inst"] = [
                status_instituicao(int(n or 0), int(c or 0)) for n, c in zip(df["n"], df["n_coleta"])
            ]
        return df

    def panorama_institucional(self, recorte: dict | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.panorama_institucional(recorte=recorte))
        if df.empty:
            return df
        df["status_inst"] = [
            status_instituicao(int(n or 0), int(c or 0)) for n, c in zip(df["n"], df["n_coleta"])
        ]
        total = int(df["n"].sum())
        df["part"] = df["n"] / total if total else 0
        df["part_cons"] = [
            (int(c) / int(n)) if int(n or 0) else None for n, c in zip(df["n"], df["n_cons"])
        ]
        return df

    @staticmethod
    def recorte_iep(recorte: dict | None) -> dict:
        return queries.recorte_referencia(recorte, sem=("instituicoes", "assuntos", "consignado"))

    @staticmethod
    def recorte_ql(recorte: dict | None) -> dict:
        return queries.recorte_referencia(recorte, sem=("instituicoes", "ufs"))

    def iep(self, recorte: dict | None = None, limite_assunto: int = 25) -> pd.DataFrame:
        ref = self.recorte_iep(recorte)
        bruto = queries.assunto_por_banco(recorte=ref, limite_assunto=limite_assunto)
        if bruto.empty:
            return bruto
        df = enriquecer_banco(enriquecer_assunto(bruto))
        df = df.dropna(subset=["assunto_folha"])
        top = (
            df.groupby("assunto_folha", as_index=False)["n"].sum().sort_values("n", ascending=False).head(limite_assunto)
        )
        df = df[df["assunto_folha"].isin(top["assunto_folha"])]
        return iep_tabela(df)

    def ql(self, recorte: dict | None = None) -> pd.DataFrame:
        ref = self.recorte_ql(recorte)
        df = self.banco_uf(recorte=ref)
        return ql_tabela(df)

    def classes_banco(self, recorte: dict | None = None, limite: int = 80) -> pd.DataFrame:
        return enriquecer_classe(enriquecer_banco(queries.classe_por_banco(recorte=recorte, limite=limite)))

    def ramos_banco(self, recorte: dict | None = None) -> pd.DataFrame:
        return enriquecer_ramo(enriquecer_banco(queries.ramo_por_banco(recorte=recorte)))

    def banco_ramo(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.banco_ramo(assuntos=assuntos))
        return enriquecer_ramo(df)

    def banco_uf(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.banco_uf(assuntos=assuntos, recorte=recorte))
        df = enriquecer_ramo(df)
        df["eixo_geo"] = [
            eixo_geo(u, r) for u, r in zip(df["uf"], df["ramo"])
        ]
        return df

    def heatmap_banco_uf(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = self.banco_uf(assuntos=assuntos, recorte=recorte)
        so_uf = df[df["uf"].notna() & (df["uf"].astype(str) != "")]
        if so_uf.empty:
            return pd.DataFrame()
        return (
            so_uf.pivot_table(
                index="banco_curto",
                columns="uf",
                values="n",
                aggfunc="sum",
                fill_value=0,
            )
            .astype(int)
            .sort_index()
        )

    def mapa_uf(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = self.banco_uf(assuntos=assuntos, recorte=recorte)
        so_uf = df[df["uf"].notna() & (df["uf"].astype(str) != "")]
        return so_uf.groupby("uf", as_index=False)["n"].sum().sort_values("n", ascending=False)

    def sem_uf(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        df = queries.sem_uf(assuntos=assuntos)
        df["ramo_rotulo"] = [
            rotulo_ramo(r or None, j or None)
            for r, j in zip(df["ramo"], df["cnj_justica"])
        ]
        return df

    def ajuizamento(self, assuntos: list[str] | None = None, recorte: dict | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.ajuizamento_ano(assuntos=assuntos, recorte=recorte))
        return filtrar_anos_validos(df)

    def referencia_temporal(self) -> dict:
        df = queries.referencia_temporal()
        if df.empty:
            return {}
        return df.iloc[0].to_dict()

    def serie_temporal_total(self, recorte: dict | None = None, granularidade: str = "mes") -> pd.DataFrame:
        return queries.serie_temporal_total(recorte=recorte, granularidade=granularidade)

    def serie_temporal_instituicao(self, recorte: dict | None = None, granularidade: str = "mes") -> pd.DataFrame:
        return enriquecer_banco(queries.serie_temporal_instituicao(recorte=recorte, granularidade=granularidade))

    def serie_temporal_assunto(self, recorte: dict | None = None, granularidade: str = "mes", limite: int = 16) -> pd.DataFrame:
        return enriquecer_assunto(queries.serie_temporal_assunto(recorte=recorte, granularidade=granularidade, limite=limite))

    def serie_temporal_uf(self, recorte: dict | None = None, granularidade: str = "mes") -> pd.DataFrame:
        return queries.serie_temporal_uf(recorte=recorte, granularidade=granularidade)

    def recencia_movimento(self, recorte: dict | None = None, data_ref: str | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.recencia_movimento(recorte=recorte, data_ref=data_ref))

    def recencia_movimento_assunto(self, recorte: dict | None = None, data_ref: str | None = None) -> pd.DataFrame:
        return enriquecer_assunto(queries.recencia_movimento_assunto(recorte=recorte, data_ref=data_ref))

    def ultimo_movimento(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        df = enriquecer_banco(queries.movimento_ano(assuntos=assuntos))
        return filtrar_anos_validos(df)

    def datas_extremas(self) -> pd.DataFrame:
        return queries.datas_extremas()

    def classes(
        self,
        geral: bool = True,
        limite: int = 25,
        assuntos: list[str] | None = None,
        recorte: dict | None = None,
    ) -> pd.DataFrame:
        bruto = (
            queries.top_classe_geral(limite, assuntos=assuntos, recorte=recorte)
            if geral
            else queries.top_classe(limite, assuntos=assuntos)
        )
        if not geral:
            bruto = enriquecer_banco(bruto)
        return enriquecer_classe(bruto)

    def assuntos(
        self,
        geral: bool = True,
        limite: int = 25,
        assuntos: list[str] | None = None,
        recorte: dict | None = None,
    ) -> pd.DataFrame:
        bruto = (
            queries.top_assunto_geral(limite, assuntos=assuntos, recorte=recorte)
            if geral
            else queries.top_assunto(limite, assuntos=assuntos)
        )
        if not geral:
            bruto = enriquecer_banco(bruto)
        return enriquecer_assunto(bruto)

    def consignado(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.consignado_por_banco(assuntos=assuntos))

    def cruzados(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return queries.cnj_cruzado(assuntos=assuntos)

    def cruzado_pares(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        df = queries.cruzado_pares(assuntos=assuntos)
        df["banco_a_curto"] = df["banco_a"].map(nome_curto)
        df["banco_b_curto"] = df["banco_b"].map(nome_curto)
        return df

    def orgaos(self, limite: int = 25, assuntos: list[str] | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.top_orgao(limite, assuntos=assuntos))

    def multiplicidade(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return queries.multiplicidade_cnj(assuntos=assuntos)

    def auditoria_consignado(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return queries.auditoria_consignado(assuntos=assuntos)

    def divergencias_cnj(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return queries.divergencias_cnj_compartilhado(assuntos=assuntos)

    def qualidade_campos(self, assuntos: list[str] | None = None) -> pd.DataFrame:
        return queries.qualidade_campos(assuntos=assuntos)

    def qualidade_panorama(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.qualidade_panorama(recorte=recorte)

    def qualidade_cnj_dv(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.qualidade_cnj_dv(recorte=recorte)

    def qualidade_por_instituicao(self, recorte: dict | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.qualidade_por_instituicao(recorte=recorte))

    def qualidade_idade_coleta(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.qualidade_idade_coleta(recorte=recorte)

    def divergencias_cnj_recorte(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.divergencias_cnj_recorte(recorte=recorte)

    def auditoria_contar(self, regra_id: str, recorte: dict | None = None) -> int:
        if regra_id == "Q-DIV-CNJ":
            df = queries.auditoria_div_contar(recorte=recorte)
        else:
            df = queries.auditoria_contar(regra_id, recorte=recorte)
        if df.empty:
            return 0
        return int(df.iloc[0]["n"] or 0)

    def auditoria_pagina(self, regra_id: str, recorte: dict | None = None, pagina: int = 1, tamanho: int = 25, limite_max: int | None = None) -> pd.DataFrame:
        if regra_id == "Q-DIV-CNJ":
            return queries.auditoria_div_pagina(recorte=recorte, pagina=pagina, tamanho=tamanho, limite_max=limite_max)
        df = queries.auditoria_pagina(regra_id, recorte=recorte, pagina=pagina, tamanho=tamanho, limite_max=limite_max)
        if df.empty:
            return df
        return enriquecer_ramo(enriquecer_classe(enriquecer_assunto(enriquecer_banco(df))))

    def cobertura_coleta(self) -> pd.DataFrame:
        return queries.cobertura_coleta()

    def estrutura_partes(self) -> pd.DataFrame:
        return queries.amostra_estrutura_partes()

    def panorama_processual(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.panorama_processual(recorte=recorte)

    def ranking_dimensao(self, coluna: str, recorte: dict | None = None, limite: int = 25) -> pd.DataFrame:
        df = queries.ranking_dimensao(coluna, recorte=recorte, limite=limite)
        if coluna == "assunto":
            return enriquecer_assunto(df.rename(columns={"rotulo": "assunto"}))
        if coluna == "classe":
            return enriquecer_classe(df.rename(columns={"rotulo": "classe"}))
        if coluna == "ramo":
            tmp = df.rename(columns={"rotulo": "ramo"})
            return enriquecer_ramo(tmp)
        return df

    def ranking_completo(self, coluna: str, recorte: dict | None = None) -> pd.DataFrame:
        df = queries.ranking_completo(coluna, recorte=recorte)
        if coluna == "assunto":
            return enriquecer_assunto(df.rename(columns={"rotulo": "assunto"}))
        if coluna == "classe":
            return enriquecer_classe(df.rename(columns={"rotulo": "classe"}))
        return df

    def inst_por_dimensao(self, coluna: str, recorte: dict | None = None, limite_cat: int = 12) -> pd.DataFrame:
        df = enriquecer_banco(queries.inst_por_dimensao(coluna, recorte=recorte, limite_cat=limite_cat))
        if coluna == "assunto":
            return enriquecer_assunto(df.rename(columns={"rotulo": "assunto"}))
        if coluna == "classe":
            return enriquecer_classe(df.rename(columns={"rotulo": "classe"}))
        if coluna == "ramo":
            return enriquecer_ramo(df.rename(columns={"rotulo": "ramo"}))
        return df

    def heatmap_assunto_classe(self, recorte: dict | None = None) -> pd.DataFrame:
        df = queries.heatmap_assunto_classe(recorte=recorte)
        if df.empty:
            return df
        a = enriquecer_assunto(df.rename(columns={"dim_a": "assunto"}))
        c = enriquecer_classe(a.rename(columns={"dim_b": "classe"}))
        c["dim_a"] = c.get("assunto_folha", c["assunto"])
        c["dim_b"] = c.get("classe_nome", c["classe"])
        return c

    def shares_inst(self, coluna: str, recorte: dict | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.shares_inst_categoria(coluna, recorte=recorte))

    def serie_dimensao(self, coluna: str, recorte: dict | None = None, granularidade: str = "ano", limite: int = 8) -> pd.DataFrame:
        df = queries.serie_dimensao(coluna, recorte=recorte, granularidade=granularidade, limite=limite)
        if coluna == "assunto" and not df.empty:
            extra = enriquecer_assunto(df.rename(columns={"rotulo": "assunto"}))
            extra["rotulo"] = extra["assunto_folha"].fillna(extra["assunto"])
            return extra
        if coluna == "classe" and not df.empty:
            extra = enriquecer_classe(df.rename(columns={"rotulo": "classe"}))
            extra["rotulo"] = extra["classe_nome"].fillna(extra["classe"])
            return extra
        return df

    def cruzamento_dims(self, a: str, b: str, recorte: dict | None = None, limite: int = 40) -> pd.DataFrame:
        return queries.cruzamento_dims(a, b, recorte=recorte, limite=limite)

    def dim_classes(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.dim_classes(recorte=recorte)

    def dim_tribunais(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.dim_tribunais(recorte=recorte)

    def explorer_contar(self, recorte: dict | None = None, modo: str = "ocorrencia") -> int:
        df = queries.explorer_contar(recorte=recorte, modo=modo)
        if df.empty:
            return 0
        return int(df.iloc[0]["n"] or 0)

    def explorer_pagina(self, **kwargs) -> pd.DataFrame:
        df = queries.explorer_pagina(**kwargs)
        if df.empty:
            return df
        if "slug" in df.columns:
            df = enriquecer_banco(df)
        if "assunto" in df.columns:
            df = enriquecer_assunto(df)
        if "classe" in df.columns:
            df = enriquecer_classe(df)
        if "ramo" in df.columns:
            df = enriquecer_ramo(df)
        return df

    def explorer_detalhe(self, numero: str) -> pd.DataFrame:
        df = queries.explorer_detalhe(numero)
        if df.empty:
            return df
        return enriquecer_ramo(enriquecer_classe(enriquecer_assunto(enriquecer_banco(df))))

    def coorte_recencia(self, recorte: dict | None = None, granularidade: str = "ano", data_ref: str | None = None) -> pd.DataFrame:
        return queries.coorte_recencia(recorte=recorte, granularidade=granularidade, data_ref=data_ref)

    def cruz_panorama(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.cruz_panorama(recorte=recorte)

    def cruz_multiplicidade(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.cruz_multiplicidade(recorte=recorte)

    def cruz_pares(self, recorte: dict | None = None) -> pd.DataFrame:
        from jusbr_analises.cruzamentos import enriquecer_pares

        return enriquecer_pares(queries.cruz_pares(recorte=recorte))

    def cruz_volumes(self, recorte: dict | None = None) -> pd.DataFrame:
        return enriquecer_banco(queries.cruz_volumes(recorte=recorte))

    def cruz_combos(self, recorte: dict | None = None, minimo: int = 3, limite: int = 24) -> pd.DataFrame:
        return queries.cruz_combos(recorte=recorte, minimo=minimo, limite=limite)

    def cruz_par_contar(self, slug_a: str, slug_b: str, recorte: dict | None = None) -> int:
        df = queries.cruz_par_contar(slug_a, slug_b, recorte=recorte)
        if df.empty:
            return 0
        return int(df.iloc[0]["n"] or 0)

    def cruz_par_pagina(self, slug_a: str, slug_b: str, recorte: dict | None = None, pagina: int = 1, tamanho: int = 25, **kwargs) -> pd.DataFrame:
        df = queries.cruz_par_pagina(slug_a, slug_b, recorte=recorte, pagina=pagina, tamanho=tamanho, **kwargs)
        if df.empty:
            return df
        return enriquecer_ramo(enriquecer_classe(enriquecer_assunto(enriquecer_banco(df))))

    def cruz_combo_contar(self, combo: str, recorte: dict | None = None) -> int:
        df = queries.cruz_combo_contar(combo, recorte=recorte)
        if df.empty:
            return 0
        return int(df.iloc[0]["n"] or 0)

    def cruz_combo_pagina(self, combo: str, recorte: dict | None = None, pagina: int = 1, tamanho: int = 25, **kwargs) -> pd.DataFrame:
        df = queries.cruz_combo_pagina(combo, recorte=recorte, pagina=pagina, tamanho=tamanho, **kwargs)
        if df.empty:
            return df
        return enriquecer_assunto(enriquecer_banco(df))

    def cruz_sankey(self, recorte: dict | None = None) -> pd.DataFrame:
        return queries.cruz_sankey(recorte=recorte)

    def cruz_par_serie(self, slug_a: str, slug_b: str, recorte: dict | None = None) -> pd.DataFrame:
        return queries.cruz_par_serie(slug_a, slug_b, recorte=recorte)

    @staticmethod
    def consignado_percentual_trivial(assuntos: list[str] | None) -> bool:
        if not assuntos:
            return False
        return all("consignad" in str(a).lower() for a in assuntos)

    @staticmethod
    def recorte_consignado_trivial(recorte: dict | None) -> bool:
        recorte = recorte or {}
        if recorte.get("consignado"):
            return True
        return CapaAnalise.consignado_percentual_trivial(recorte.get("assuntos"))
