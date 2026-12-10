"""Rótulos de exposição. Não muda a capa no banco."""

from __future__ import annotations

INSTITUICOES: tuple[dict[str, str], ...] = (
    {"slug": "bmg", "nome": "Banco BMG S.A.", "cnpj": "61186680000174", "nome_curto": "BMG"},
    {
        "slug": "c6_consignado",
        "nome": "Banco C6 Consignado S.A.",
        "cnpj": "61348538000186",
        "nome_curto": "C6 Consignado",
    },
    {
        "slug": "daycoval",
        "nome": "Banco Daycoval S.A.",
        "cnpj": "62232889000190",
        "nome_curto": "Daycoval",
    },
    {
        "slug": "banrisul",
        "nome": "Banco do Estado do Rio Grande do Sul S.A. (Banrisul)",
        "cnpj": "92702067000196",
        "nome_curto": "Banrisul",
    },
    {"slug": "pan", "nome": "Banco PAN S.A.", "cnpj": "59285411000113", "nome_curto": "PAN"},
    {"slug": "safra", "nome": "Banco Safra S.A.", "cnpj": "58160789000128", "nome_curto": "Safra"},
    {
        "slug": "brb",
        "nome": "BRB – Banco de Brasília S.A.",
        "cnpj": "00000208000100",
        "nome_curto": "BRB",
    },
    {
        "slug": "facta",
        "nome": "Facta Financeira S.A. – Crédito, Financiamento e Investimento",
        "cnpj": "15581638000130",
        "nome_curto": "Facta",
    },
)

NOME_POR_SLUG = {i["slug"]: i["nome"] for i in INSTITUICOES}
CURTO_POR_SLUG = {i["slug"]: i["nome_curto"] for i in INSTITUICOES}

# Segmento J do CNJ (NNNNNNN-DD.AAAA.J.TR.OOOO). Só rótulo; sem inventar UF.
RAMO_POR_JUSTICA = {
    "1": "STF",
    "2": "CNJ",
    "3": "STJ",
    "4": "federal",
    "5": "trabalhista",
    "6": "eleitoral",
    "7": "militar da União",
    "8": "estadual",
    "9": "militar estadual",
}

RAMO_EXIBICAO = {
    "estadual": "Justiça estadual",
    "federal": "Justiça federal",
    "trabalhista": "Justiça do trabalho",
    "eleitoral": "Justiça eleitoral",
    "STJ": "Superior Tribunal de Justiça",
    "STF": "Supremo Tribunal Federal",
    "CNJ": "Conselho Nacional de Justiça",
}

# Nomes do geojson click_that_hood (sem acento), só para o choropleth.
GEOJSON_NOME_UF = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AM": "Amazonas",
    "AP": "Amapá",
    "BA": "Bahia",
    "CE": "Ceará",
    "DF": "Distrito Federal",
    "ES": "Espírito Santo",
    "GO": "Goiás",
    "MA": "Maranhão",
    "MG": "Minas Gerais",
    "MS": "Mato Grosso do Sul",
    "MT": "Mato Grosso",
    "PA": "Pará",
    "PB": "Paraíba",
    "PE": "Pernambuco",
    "PI": "Piauí",
    "PR": "Paraná",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RO": "Rondônia",
    "RR": "Roraima",
    "RS": "Rio Grande do Sul",
    "SC": "Santa Catarina",
    "SE": "Sergipe",
    "SP": "São Paulo",
    "TO": "Tocantins",
}

UFS_BR = (
    "AC",
    "AL",
    "AM",
    "AP",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MG",
    "MS",
    "MT",
    "PA",
    "PB",
    "PE",
    "PI",
    "PR",
    "RJ",
    "RN",
    "RO",
    "RR",
    "RS",
    "SC",
    "SE",
    "SP",
    "TO",
)
