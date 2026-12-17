import pytest

from marketplace.domain import BusinessError, cents
from marketplace.web import integer


@pytest.mark.parametrize(
    "value,zero,expected",
    [
        ("100", False, 10000),
        ("12.34", False, 1234),
        ("0.01", False, 1),
        ("0", True, 0),
        ("0", False, None),
        ("-1", False, None),
        ("1.234", False, None),
        ("1.2300", False, 123),
        ("abc", False, None),
        ("", False, None),
        (None, False, None),
        ("99999999.99", False, 9999999999),
        ("100000000", False, None),
        ("NaN", False, None),
        ("Infinity", False, None),
        ("1e-2000000", False, None),
        ("1.000000000000000000000000000001", False, None),
        ("1e-2", False, 1),
    ],
)
def test_cents(value, zero, expected):
    if expected is None:
        with pytest.raises(BusinessError) as error:
            cents(value, zero)
        assert error.value.status == 400
    else:
        assert cents(value, zero) == expected


@pytest.mark.parametrize("value", [True, False, 1.9, float("inf"), 2**63, str(-(2**63) - 1), "bad"])
def test_invalid_integer(value):
    with pytest.raises(BusinessError) as error:
        integer(value)
    assert error.value.status == 400


def test_integer_boundaries():
    assert integer(None, default=0) == 0
    assert integer(str(2**63 - 1)) == 2**63 - 1
    assert integer(-(2**63)) == -(2**63)
