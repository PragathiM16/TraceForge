# legacy_samples/pricing/order_status.py
# SYNTHETIC LEGACY SAMPLE — order status tracking helper (non-pricing context).

STATUS_FLOW = ["NEW", "CONFIRMED", "SHIPPED", "INVOICED", "CLOSED"]


def next_status(current: str) -> str:
    try:
        idx = STATUS_FLOW.index(current)
    except ValueError:
        return "NEW"
    return STATUS_FLOW[min(idx + 1, len(STATUS_FLOW) - 1)]
