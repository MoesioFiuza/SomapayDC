from jusbr_analises.tratar import parse_assunto, parse_classe, rotulo_ramo, ano_exibivel


def test_classe_codigo():
    d = parse_classe("Procedimento Comum Cível (7)")
    assert d["classe_nome"] == "Procedimento Comum Cível"
    assert d["classe_codigo"] == "7"
    assert d["classe_invalida"] is False


def test_classe_invalida():
    d = parse_classe("Código de movimento inválido na origem (-1)")
    assert d["classe_invalida"] is True
    assert d["classe_codigo"] == "-1"


def test_assunto_folha_consignado():
    bruto = (
        "(11806) Empréstimo consignado | (7752) Bancários | "
        "(7771) Contratos de Consumo | (1156) DIREITO DO CONSUMIDOR"
    )
    d = parse_assunto(bruto)
    assert d["assunto_folha"] == "Empréstimo consignado"
    assert d["assunto_folha_codigo"] == "11806"
    assert d["consignado"] is True


def test_ramo_j3_stj():
    assert rotulo_ramo(None, "3") == "Superior Tribunal de Justiça"


def test_ramo_sem_mapa():
    assert "sem mapa" in rotulo_ramo(None, "0")


def test_ano_lixo():
    assert ano_exibivel(16) is None
    assert ano_exibivel(9999) is None
    assert ano_exibivel(2024) == 2024
