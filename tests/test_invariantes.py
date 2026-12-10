from jusbr_analises.invariantes import erros_reconcilicao, ocorrencias_adicionais, proporcao


def test_ocorrencias_adicionais_nao_sao_compartilhados():
    ocorrencias, unicos, compartilhados = 10, 8, 2
    assert ocorrencias_adicionais(ocorrencias, unicos) == 2
    # 1 CNJ em 3 bancos: 3 ocorrências, 1 único, 1 compartilhado, 2 adicionais
    assert ocorrencias_adicionais(3, 1) == 2


def test_reconcilicao_ok():
    assert erros_reconcilicao(
        ocorrencias=10,
        cnj_unicos=8,
        compartilhados=2,
        exclusivos=6,
        soma_ocorrencias_por_instituicao=10,
        soma_unicos_por_instituicao=10,
    ) == []


def test_reconcilicao_quebra_exclusivos():
    erros = erros_reconcilicao(
        ocorrencias=10, cnj_unicos=8, compartilhados=2, exclusivos=5
    )
    assert "exclusivos + compartilhados != cnj_unicos" in erros


def test_proporcao_zero():
    assert proporcao(1, 0) is None
    assert proporcao(1, 4) == 0.25
