from typing import NamedTuple
from decimal import Decimal, ROUND_DOWN

class DivisionResult(NamedTuple):
    q: Decimal
    r: Decimal

def warizan(a: Decimal, b: Decimal) -> DivisionResult:
    da = Decimal(str(a))
    db = Decimal(str(b))

    if db == 0:
        raise ValueError("b must be NON-zero")

    q = (da / db).to_integral_value(rounding=ROUND_DOWN)
    r = da - (q * db)
    
    return DivisionResult(q, r)

if __name__ == "__main__":
    res = warizan(0.3, 0.1)
    print(f"0.3 / 0.1 -> 商: {res.q}, 余り: {res.r}")
    res_neg = warizan(-3.4, 0.6)
    print(f"-3.4 / 0.6 -> 商: {res_neg.q}, 余り: {res_neg.r}")