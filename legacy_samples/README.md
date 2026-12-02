# Synthetic Legacy Sample

These files are **synthetic, illustrative** stand-ins for a business-critical
legacy order-management application. They are not real company source code.

## Contents

| File | Role in the demo |
|---|---|
| `pricing/order_pricing.py` | Application-layer pricing: `quantity > 100` triggers a 10% discount (evidence EVD-001) |
| `pricing/billing_rules.sql` | Database procedure with a re-implemented discount: `quantity >= 100` (evidence EVD-002) |
| `pricing/order_status.py` | Order status flow (context/discovery noise) |
| `pricing/shipment_config.ini` | Shipment configuration (context evidence) |

The two pricing implementations conflict at quantity exactly 100:
the Python path gives no discount, the SQL path gives 10%. TraceForge must
detect this, block transformation, and require accountable human approval.
