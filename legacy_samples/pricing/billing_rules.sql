-- legacy_samples/pricing/billing_rules.sql
-- SYNTHETIC LEGACY SAMPLE — illustrative SQL, not real company source.
-- Represents the billing/reporting side of the same hypothetical ERP,
-- where the quantity discount is re-implemented inside a SQL procedure.

CREATE OR REPLACE PROCEDURE sp_apply_order_discount(IN p_quantity INT, IN p_unit_price DECIMAL(12,2))
LANGUAGE SQL
BEGIN
    -- Reporting and invoicing use their own copy of the discount rule.
    -- NOTE: threshold comparison differs from the application layer.
    SELECT
        p_unit_price * p_quantity
        - CASE
            WHEN p_quantity >= 100 THEN p_unit_price * p_quantity * 0.10
            ELSE 0.00
          END;
END;
