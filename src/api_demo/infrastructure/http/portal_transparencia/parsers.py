from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

_FORMATOS_DATA = ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S")

ZERO = Decimal("0")


def texto(valor: Any) -> str | None:
    """Normaliza strings da origem, convertendo vazios/placeholders em `None`."""
    if valor is None:
        return None
    limpo = str(valor).strip()
    if not limpo or limpo in {"-", "--", "null", "Sem informação"}:
        return None
    return limpo


def inteiro(valor: Any) -> int | None:
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    bruto = texto(valor)
    if bruto is None:
        return None
    try:
        return int(bruto)
    except ValueError:
        return None


def dinheiro(valor: Any) -> Decimal:
    """Converte valores monetários para `Decimal`, aceitando o formato pt-BR.

    A origem pode devolver `1234.56` (número JSON) ou `"1.234,56"` (string).
    Valor ausente ou ilegível é tratado como zero — campos de valor são
    somados nas agregações e `NULL` ali atrapalharia mais do que ajudaria.
    """
    if valor is None:
        return ZERO
    if isinstance(valor, int | float):
        return Decimal(str(valor))
    if isinstance(valor, Decimal):
        return valor

    bruto = texto(valor)
    if bruto is None:
        return ZERO
    bruto = bruto.replace("R$", "").strip()
    if "," in bruto:  # formato pt-BR: separador de milhar "." e decimal ","
        bruto = bruto.replace(".", "").replace(",", ".")
    try:
        return Decimal(bruto)
    except InvalidOperation:
        return ZERO


def data(valor: Any) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    bruto = texto(valor)
    if bruto is None:
        return None
    for formato in _FORMATOS_DATA:
        try:
            return datetime.strptime(bruto[: len(formato) + 2], formato).date()
        except ValueError:
            continue
    return None
