from jusbr_analises.analises import CapaAnalise
from jusbr_analises.filtros import recorte_assuntos
from jusbr_analises.metricas import CONTRATOS
from jusbr_analises.queries import _filtro_assunto
from jusbr_analises.tratar import parse_assunto, parse_classe


def test_recorte_vazio():
    assert recorte_assuntos(None).lista_assuntos() is None
    assert recorte_assuntos([]).lista_assuntos() is None


def test_filtro_sql_parametrizado():
    clause, params = _filtro_assunto(["Empréstimo consignado"])
    assert "ILIKE" in clause
    assert params["ass0"] == "%Empréstimo consignado%"
    assert ";" not in clause


def test_filtro_vazio():
    assert _filtro_assunto(None) == ("", {})


def test_trivial_consignado():
    assert CapaAnalise.consignado_percentual_trivial(["Empréstimo consignado"])
    assert not CapaAnalise.consignado_percentual_trivial(None)
    assert not CapaAnalise.consignado_percentual_trivial(["Alienação Fiduciária"])


def test_contratos_existem():
    for chave in (
        "ocorrencias",
        "cnj_unicos",
        "compartilhados",
        "exclusivos",
        "ocorrencias_adicionais",
        "consignado_ocorrencias",
        "consignado_unicos",
        "consignado_part_ocorrencias",
        "inst_cadastradas",
        "inst_com_dados",
        "inst_recorte",
    ):
        assert chave in CONTRATOS
        assert CONTRATOS[chave].numerador
        assert CONTRATOS[chave].limitacoes


def test_parsers_regressao():
    d = parse_classe("Procedimento Comum Cível (7)")
    assert d["classe_codigo"] == "7"
    a = parse_assunto("(11806) Empréstimo consignado | (1156) DIREITO DO CONSUMIDOR")
    assert a["consignado"] is True
