"""Cenários sintéticos de reconciliação (sem banco)."""

from jusbr_analises.invariantes import erros_reconcilicao, ocorrencias_adicionais


def _ok(**kwargs):
    assert erros_reconcilicao(**kwargs) == []


def test_uma_instituicao_varios_processos():
    _ok(
        ocorrencias=5,
        cnj_unicos=5,
        compartilhados=0,
        exclusivos=5,
        soma_ocorrencias_por_instituicao=5,
        soma_unicos_por_instituicao=5,
    )


def test_duas_instituicoes_um_cnj_compartilhado():
    _ok(
        ocorrencias=3,
        cnj_unicos=2,
        compartilhados=1,
        exclusivos=1,
        soma_ocorrencias_por_instituicao=3,
        soma_unicos_por_instituicao=3,
    )
    assert ocorrencias_adicionais(3, 2) == 1


def test_tres_instituicoes_mesmo_cnj():
    _ok(
        ocorrencias=3,
        cnj_unicos=1,
        compartilhados=1,
        exclusivos=0,
        soma_ocorrencias_por_instituicao=3,
        soma_unicos_por_instituicao=3,
    )
    assert ocorrencias_adicionais(3, 1) == 2
    assert ocorrencias_adicionais(3, 1) != 1


def test_instituicao_sem_processos_nao_altera_soma():
    _ok(
        ocorrencias=4,
        cnj_unicos=4,
        compartilhados=0,
        exclusivos=4,
        soma_ocorrencias_por_instituicao=4,
        soma_unicos_por_instituicao=4,
    )


def test_resultado_vazio():
    _ok(
        ocorrencias=0,
        cnj_unicos=0,
        compartilhados=0,
        exclusivos=0,
        soma_ocorrencias_por_instituicao=0,
        soma_unicos_por_instituicao=0,
    )


def test_cnj_atributos_divergentes_nao_mudam_contagem():
    """Dois bancos, mesmo CNJ, assuntos diferentes: ainda 2 ocorrências e 1 único compartilhado."""
    _ok(
        ocorrencias=2,
        cnj_unicos=1,
        compartilhados=1,
        exclusivos=0,
        soma_ocorrencias_por_instituicao=2,
        soma_unicos_por_instituicao=2,
    )
