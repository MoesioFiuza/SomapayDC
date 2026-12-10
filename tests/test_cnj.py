from jusbr_analises.cnj import dv_valido, formato_valido, so_digitos


def test_formato():
    assert formato_valido("0000001-00.2024.8.26.0100")
    assert not formato_valido("0000001-00.2024.8.26")
    assert not formato_valido("")


def test_dv_conhecido():
    corpo = "000000120248260100"
    resto = int(corpo + "00") % 97
    dv = f"{98 - resto:02d}"
    numero = f"0000001-{dv}.2024.8.26.0100"
    assert so_digitos(numero)[7:9] == dv
    assert dv_valido(numero)
    assert not dv_valido("0000001-00.2024.8.26.0100") or dv == "00"


def test_dv_rejeita_formato_ruim():
    assert not dv_valido("abc")
