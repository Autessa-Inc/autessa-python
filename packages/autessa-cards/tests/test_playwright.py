# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""fill_checkout against a fake Playwright page (no browser). All test data is synthetic."""

import pytest

from autessa.cards import CardDetails
from autessa.cards.playwright import CheckoutFillError, async_fill_checkout, fill_checkout

NUMBER = "4242424242424242"
DETAILS = CardDetails(number=NUMBER, cvc="123", exp_month=4, exp_year=2029, cardholder_name="Example Co",
                      billing_postal_code="94105", limit_cents=4250, merchant="Staples")


class FakeLocator:
    def __init__(self, frame, selector):
        self.frame, self.selector = frame, selector

    @property
    def first(self):
        return self

    def _field(self):
        return self.frame.fields.get(self.selector)

    def count(self):
        return 1 if self._field() else 0

    def is_visible(self):
        return bool(self._field()) and self._field().get("visible", True)

    def evaluate(self, _script):
        return self._field()["tag"]

    def fill(self, value, timeout=None):
        field = self._field()
        if field.get("broken"):
            raise RuntimeError(f'fill("{value}") failed: element is not editable')
        self.frame.filled[self.selector] = value

    def select_option(self, value, timeout=None):
        if value not in self._field()["options"]:
            raise RuntimeError(f"no option {value}")
        self.frame.filled[self.selector] = value


class AsyncLocator(FakeLocator):
    async def count(self):  # type: ignore[override]
        return FakeLocator.count(self)

    async def is_visible(self):  # type: ignore[override]
        return FakeLocator.is_visible(self)

    async def evaluate(self, script):  # type: ignore[override]
        return FakeLocator.evaluate(self, script)

    async def fill(self, value, timeout=None):  # type: ignore[override]
        FakeLocator.fill(self, value, timeout)

    async def select_option(self, value, timeout=None):  # type: ignore[override]
        FakeLocator.select_option(self, value, timeout)


class FakeFrame:
    def __init__(self, fields, locator=FakeLocator):
        self.fields, self.filled, self._locator = fields, {}, locator

    def locator(self, selector):
        return self._locator(self, selector)


class FakePage:
    def __init__(self, main, *frames):
        self.main_frame = main
        self.frames = [main, *frames]


def _hosted_fields_page(locator=FakeLocator):
    main = FakeFrame({
        'input[autocomplete="cc-name"]': {"tag": "INPUT"},
        'input[autocomplete="postal-code"]': {"tag": "INPUT"},
        'input[name="cardnumber"]': {"tag": "INPUT", "visible": False},  # a hidden decoy on the page
    }, locator)
    card_frame = FakeFrame({
        'input[name="cardnumber"]': {"tag": "INPUT"},
        'input[name="exp-date"]': {"tag": "INPUT"},
        'input[name="cvc"]': {"tag": "INPUT"},
    }, locator)
    return FakePage(main, card_frame), main, card_frame


def test_fills_fields_on_the_page_and_in_the_payment_iframe():
    page, main, card_frame = _hosted_fields_page()
    filled = fill_checkout(page, DETAILS)
    assert filled == ["number", "expiry", "cvc", "name", "postal_code"]
    assert card_frame.filled == {'input[name="cardnumber"]': NUMBER, 'input[name="exp-date"]': "04/29", 'input[name="cvc"]': "123"}
    assert main.filled == {'input[autocomplete="cc-name"]': "Example Co", 'input[autocomplete="postal-code"]': "94105"}


def test_month_and_year_selects():
    main = FakeFrame({
        'input[autocomplete="cc-number"]': {"tag": "INPUT"},
        'select[autocomplete="cc-exp-month"]': {"tag": "SELECT", "options": ["4"]},
        'select[autocomplete="cc-exp-year"]': {"tag": "SELECT", "options": ["29"]},
        'input[autocomplete="cc-csc"]': {"tag": "INPUT"},
    })
    assert fill_checkout(FakePage(main), DETAILS) == ["number", "exp_month", "exp_year", "cvc"]
    assert main.filled['select[autocomplete="cc-exp-month"]'] == "4"
    assert main.filled['select[autocomplete="cc-exp-year"]'] == "29"


def test_custom_selectors_and_unknown_fields():
    main = FakeFrame({"#pan": {"tag": "INPUT"}})
    assert fill_checkout(FakePage(main), DETAILS, selectors={"number": "#pan"}) == ["number"]
    with pytest.raises(ValueError):
        fill_checkout(FakePage(main), DETAILS, selectors={"pin": "#pin"})
    with pytest.raises(TypeError):
        fill_checkout(FakePage(main), {"number": NUMBER})  # type: ignore[arg-type]


def test_errors_never_carry_the_card_number():
    main = FakeFrame({'input[autocomplete="cc-number"]': {"tag": "INPUT", "broken": True}})
    with pytest.raises(CheckoutFillError) as exc:
        fill_checkout(FakePage(main), DETAILS)
    assert "number field" in str(exc.value) and NUMBER not in str(exc.value)
    assert exc.value.__cause__ is None and exc.value.__context__ is None


async def test_async_fill_checkout():
    page, main, card_frame = _hosted_fields_page(AsyncLocator)
    assert await async_fill_checkout(page, DETAILS) == ["number", "expiry", "cvc", "name", "postal_code"]
    assert card_frame.filled['input[name="cardnumber"]'] == NUMBER
