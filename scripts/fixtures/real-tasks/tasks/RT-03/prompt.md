Fix the bugs in `src/orders.py` so `calculate_total` follows its docstring exactly.

Existing public tests are in `tests/test_public.py`; hidden tests cover every rule in the
docstring, including validation, case-insensitive coupons, discount-before-tax ordering,
and 2-decimal rounding. Do not change the function signature or the `DISCOUNTS` mapping.
