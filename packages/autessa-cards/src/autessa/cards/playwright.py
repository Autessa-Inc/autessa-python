# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Fill a checkout page's card fields with an approved card, using Playwright.

Install the extra: ``pip install "autessa-cards[playwright]"``.

The fields are looked for on the page and inside its frames, which covers the common hosted
payment fields that live in iframes. Nothing here logs or prints the card's values, and errors
name only the field, never what was typed into it::

    from autessa.cards.playwright import fill_checkout

    details = cards.card_details(request.id)      # code reads the card, never the model
    filled = fill_checkout(page, details)
    page.click("button[type=submit]")
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ._details import CardDetails

__all__ = ["fill_checkout", "async_fill_checkout", "DEFAULT_SELECTORS", "CheckoutFillError", "FIELDS"]

#: The fields, in the order they are filled.
FIELDS = ("number", "expiry", "exp_month", "exp_year", "cvc", "name", "postal_code")

#: CSS selectors tried for each field, in order, on the page and in every frame.
DEFAULT_SELECTORS: dict[str, tuple[str, ...]] = {
    "number": (
        'input[autocomplete="cc-number"]',
        'input[name="cardnumber"]',
        'input[name="cardNumber"]',
        'input[name="card-number"]',
        'input[name="number"]',
        'input[data-elements-stable-field-name="cardNumber"]',
        'input[id*="card" i][id*="number" i]',
        'input[name*="card" i][name*="number" i]',
        'input[placeholder*="card number" i]',
        'input[aria-label*="card number" i]',
    ),
    "expiry": (
        'input[autocomplete="cc-exp"]',
        'input[name="exp-date"]',
        'input[name="expiry"]',
        'input[name="expirationDate"]',
        'input[name="cardExpiry"]',
        'input[data-elements-stable-field-name="cardExpiry"]',
        'input[placeholder*="MM / YY" i]',
        'input[placeholder*="MM/YY" i]',
        'input[aria-label*="expiration date" i]',
        'input[aria-label*="expiry date" i]',
    ),
    "exp_month": (
        'select[autocomplete="cc-exp-month"]',
        'input[autocomplete="cc-exp-month"]',
        'select[name*="exp" i][name*="month" i]',
        'input[name*="exp" i][name*="month" i]',
        'select[id*="exp" i][id*="month" i]',
    ),
    "exp_year": (
        'select[autocomplete="cc-exp-year"]',
        'input[autocomplete="cc-exp-year"]',
        'select[name*="exp" i][name*="year" i]',
        'input[name*="exp" i][name*="year" i]',
        'select[id*="exp" i][id*="year" i]',
    ),
    "cvc": (
        'input[autocomplete="cc-csc"]',
        'input[name="cvc"]',
        'input[name="cvv"]',
        'input[name="securityCode"]',
        'input[name="cardCvc"]',
        'input[data-elements-stable-field-name="cardCvc"]',
        'input[name*="cvc" i]',
        'input[name*="cvv" i]',
        'input[placeholder*="CVC" i]',
        'input[placeholder*="CVV" i]',
        'input[aria-label*="security code" i]',
    ),
    "name": (
        'input[autocomplete="cc-name"]',
        'input[name="ccname"]',
        'input[name="cardholderName"]',
        'input[name="cardholder-name"]',
        'input[name*="name_on_card" i]',
        'input[name*="cardholder" i]',
        'input[placeholder*="name on card" i]',
    ),
    "postal_code": (
        'input[autocomplete="postal-code"]',
        'input[autocomplete="billing postal-code"]',
        'input[name="postal"]',
        'input[name="postalCode"]',
        'input[name="billingPostalCode"]',
        'input[data-elements-stable-field-name="postalCode"]',
        'input[name*="zip" i]',
        'input[name*="postal" i]',
    ),
}

_FILL_TIMEOUT_MS = 5000


class CheckoutFillError(RuntimeError):
    """A card field was found but could not be filled. The message names the field, never its value."""


def _values(details: CardDetails) -> dict[str, str | None]:
    return {
        "number": details.number,
        "expiry": details.expiry,
        "exp_month": f"{details.exp_month:02d}",
        "exp_year": str(details.exp_year),
        "cvc": details.cvc,
        "name": details.cardholder_name,
        "postal_code": details.billing_postal_code,
    }


def _selectors(overrides: Mapping[str, str | Sequence[str]] | None) -> dict[str, tuple[str, ...]]:
    out = dict(DEFAULT_SELECTORS)
    for field, value in (overrides or {}).items():
        if field not in DEFAULT_SELECTORS:
            raise ValueError(f"Unknown checkout field {field!r}. Use one of: {', '.join(FIELDS)}.")
        out[field] = (value,) if isinstance(value, str) else tuple(value)
    return out


def _frames(page: Any) -> list[Any]:
    """The page's main frame first, then its other frames (payment fields often live in iframes)."""
    main = getattr(page, "main_frame", None)
    frames = list(getattr(page, "frames", None) or [])
    if main is None:
        return frames or [page]
    return [main, *[f for f in frames if f is not main]]


def _plan(details: CardDetails, overrides: Mapping[str, str | Sequence[str]] | None) -> list[tuple[str, str, tuple[str, ...]]]:
    if not isinstance(details, CardDetails):
        raise TypeError("fill_checkout needs the CardDetails from AutessaCards.card_details().")
    values = _values(details)
    selectors = _selectors(overrides)
    return [(field, values[field] or "", selectors[field]) for field in FIELDS if values[field]]


def _year_options(value: str) -> Iterable[str]:
    yield value
    yield value[-2:]


def _fill_error(field: str, exc: BaseException) -> CheckoutFillError:
    return CheckoutFillError(f"Could not fill the {field} field on the checkout ({type(exc).__name__}).")


def _fill_one(locator: Any, field: str, value: str) -> None:
    tag = (locator.evaluate("el => el.tagName") or "").lower()
    if tag == "select":
        options = [value] if field != "exp_year" else list(_year_options(value))
        if field == "exp_month":
            options.append(str(int(value)))
        for option in options:
            try:
                locator.select_option(option, timeout=_FILL_TIMEOUT_MS)
                return
            except Exception:  # noqa: BLE001 - try the next spelling of the option
                continue
        raise CheckoutFillError(f"Could not pick the {field} option on the checkout.")
    locator.fill(value, timeout=_FILL_TIMEOUT_MS)


async def _async_fill_one(locator: Any, field: str, value: str) -> None:
    tag = (await locator.evaluate("el => el.tagName") or "").lower()
    if tag == "select":
        options = [value] if field != "exp_year" else list(_year_options(value))
        if field == "exp_month":
            options.append(str(int(value)))
        for option in options:
            try:
                await locator.select_option(option, timeout=_FILL_TIMEOUT_MS)
                return
            except Exception:  # noqa: BLE001 - try the next spelling of the option
                continue
        raise CheckoutFillError(f"Could not pick the {field} option on the checkout.")
    await locator.fill(value, timeout=_FILL_TIMEOUT_MS)


def fill_checkout(
    page: Any, details: CardDetails, *, selectors: Mapping[str, str | Sequence[str]] | None = None
) -> list[str]:
    """Fill the card fields of a checkout page (Playwright sync API) and return the names of the fields filled.

    Fields: ``number``, ``expiry`` (``MM/YY`` in one box) or ``exp_month`` and ``exp_year``, ``cvc``,
    ``name`` and ``postal_code``. Each is looked for on the page, then in its frames. ``selectors`` replaces
    the CSS selectors tried for a field, for example ``{"number": "#card"}``. A field that isn't on the
    page is skipped: check that ``"number"`` is in the result before you submit.
    """
    filled: list[str] = []
    for field, value, sels in _plan(details, selectors):
        if field in ("exp_month", "exp_year") and "expiry" in filled:
            continue
        if field == "expiry" and ("exp_month" in filled or "exp_year" in filled):
            continue
        done = False
        for frame in _frames(page):
            for sel in sels:
                try:
                    locator = frame.locator(sel).first
                    if not locator.count() or not locator.is_visible():
                        continue
                except Exception:  # noqa: BLE001 - a frame that went away, or a selector it can't run
                    continue
                failure: CheckoutFillError | None = None
                try:
                    _fill_one(locator, field, value)
                except CheckoutFillError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    failure = _fill_error(field, exc)
                if failure is not None:
                    # Raised outside the except block, so Playwright's error (which may echo what was typed)
                    # isn't attached to it.
                    raise failure
                filled.append(field)
                done = True
                break
            if done:
                break
    return filled


async def async_fill_checkout(
    page: Any, details: CardDetails, *, selectors: Mapping[str, str | Sequence[str]] | None = None
) -> list[str]:
    """Async version of :func:`fill_checkout`, for Playwright's async API."""
    filled: list[str] = []
    for field, value, sels in _plan(details, selectors):
        if field in ("exp_month", "exp_year") and "expiry" in filled:
            continue
        if field == "expiry" and ("exp_month" in filled or "exp_year" in filled):
            continue
        done = False
        for frame in _frames(page):
            for sel in sels:
                try:
                    locator = frame.locator(sel).first
                    if not await locator.count() or not await locator.is_visible():
                        continue
                except Exception:  # noqa: BLE001 - a frame that went away, or a selector it can't run
                    continue
                failure: CheckoutFillError | None = None
                try:
                    await _async_fill_one(locator, field, value)
                except CheckoutFillError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    failure = _fill_error(field, exc)
                if failure is not None:
                    # Raised outside the except block, so Playwright's error (which may echo what was typed)
                    # isn't attached to it.
                    raise failure
                filled.append(field)
                done = True
                break
            if done:
                break
    return filled
