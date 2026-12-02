"""Static registry of the six specialized agents and their permissions."""

AGENTS = [
    {
        "name": "Discovery Agent",
        "key": "discovery",
        "responsibility": (
            "Inspect supplied synthetic legacy source files, identify Python/SQL/config "
            "files, extract functions, procedures, dependencies and pricing-relevant "
            "evidence with stable IDs and line references."
        ),
        "permissions": [
            "Read-only access to supplied source files",
            "No production write access",
            "Cannot approve business rules",
        ],
    },
    {
        "name": "Business Knowledge Agent",
        "key": "knowledge",
        "responsibility": (
            "Analyse discovered evidence, extract candidate business rules, score "
            "confidence, detect conflicting evidence, and block unresolved critical "
            "conflicts."
        ),
        "permissions": [
            "Can propose interpretations",
            "Cannot independently approve critical business rules",
            "Must block unresolved critical conflicts",
        ],
    },
    {
        "name": "Architecture Agent",
        "key": "architecture",
        "responsibility": (
            "Convert approved business requirements into a target design: pricing module "
            "boundary, API contract, dependencies, data ownership, and Strangler Fig "
            "migration notes."
        ),
        "permissions": [
            "Design proposals only",
            "Cannot modify production systems",
        ],
    },
    {
        "name": "Transformation Agent",
        "key": "transformation",
        "responsibility": (
            "Generate the proposed modern pricing implementation from an approved "
            "specification using Decimal arithmetic, as a versioned change artifact in "
            "an isolated workspace."
        ),
        "permissions": [
            "Cannot transform unresolved critical rules",
            "Cannot access production write credentials",
            "Cannot merge protected branches",
            "Cannot authorize its own release",
        ],
    },
    {
        "name": "Validation Agent",
        "key": "validation",
        "responsibility": (
            "Execute boundary, functional, regression, data-parity and performance checks; "
            "compare the proposed implementation against the deterministic legacy baseline."
        ),
        "permissions": [
            "Test environment only",
            "Failed critical checks block release",
        ],
    },
    {
        "name": "Governance Agent",
        "key": "governance",
        "responsibility": (
            "Verify approval status, traceability completeness, policy compliance and "
            "required test results; record audit events and determine release readiness."
        ),
        "permissions": [
            "Can evaluate policy compliance",
            "Cannot approve its own work",
            "Cannot bypass human approval",
            "Cannot authorize production release",
        ],
    },
]


def agent_by_key(key: str) -> dict:
    for a in AGENTS:
        if a["key"] == key:
            return a
    raise KeyError(key)
