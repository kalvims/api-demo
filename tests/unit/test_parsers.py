from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from api_demo.infrastructure.http.portal_transparencia import parsers


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (1234.56, Decimal("1234.56")),
        (0, Decimal("0")),
        ("1.234,56", Decimal("1234.56")),  # formato pt-BR
        ("R$ 1.234,56", Decimal("1234.56")),
        ("3500.00", Decimal("3500.00")),
        (None, Decimal("0")),
        ("", Decimal("0")),
        ("valor inválido", Decimal("0")),
    ],
)
def test_dinheiro_aceita_numero_e_texto_ptbr(entrada: object, esperado: Decimal) -> None:
    assert parsers.dinheiro(entrada) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("2026-11-10", date(2026, 11, 10)),
        ("10/11/2026", date(2026, 11, 10)),
        (date(2026, 11, 10), date(2026, 11, 10)),
        (None, None),
        ("", None),
        ("data ruim", None),
    ],
)
def test_data_aceita_iso_e_ptbr(entrada: object, esperado: date | None) -> None:
    assert parsers.data(entrada) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [("  MEC ", "MEC"), ("", None), ("-", None), ("Sem informação", None), (None, None)],
)
def test_texto_normaliza_vazios_e_placeholders(entrada: object, esperado: str | None) -> None:
    assert parsers.texto(entrada) == esperado


def test_inteiro_ignora_valores_nao_numericos() -> None:
    assert parsers.inteiro("2026") == 2026
    assert parsers.inteiro("abc") is None
    assert parsers.inteiro(True) is None
