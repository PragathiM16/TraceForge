# Modernized Application (vertical slice)

Only the **pricing service** is a working vertical slice in this prototype.
`pricing_service/pricing.py` is the reference modern implementation of the
approved specification; the Transformation Agent generates an equivalent,
versioned copy per change artifact under `backend/generated_changes/`.

Order, shipment, invoicing and status-tracking capabilities exist as
**architectural boundaries only** (see `docs/architecture.md`); they are not
fully implemented services.
