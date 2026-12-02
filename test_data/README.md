# Test Data (synthetic)

`pilot_orders.json` — the synthetic pilot dataset used by the data-parity
check in the Validation Agent (200 order lines, deterministic field). The
records are generated at validation time from a fixed seed; this file
documents the shape for reviewers.

```json
[
  {"line": 1, "unit_price": "50.00", "quantity": 8},
  {"line": 2, "unit_price": "51.00", "quantity": 15}
]
```

Boundary scenarios (unit price ₹100): quantity 50/99/100/101/150 →
final ₹5,000 / ₹9,900 / ₹10,000 / ₹9,090 / ₹13,500.
