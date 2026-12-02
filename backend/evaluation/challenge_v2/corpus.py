"""Synthetic reference transcripts and annotations, fixed independently of parser output.

Page labels pair a literal transcript with a rendering condition. Each positive field
annotation names its page, literal value, and (only when different) normalized value.
All unlisted slots in the original, independent class manifest are expected absent,
except for the explicitly enumerated conflicts.
"""

DOCUMENTS = {
    "incorporation": (
        "registration",
        [
            (
                "native",
                "Certificate of Incorporation\nLegal name: Kaveri Looms Private Limited\nCorporate Identity Number: SYN-CIN-018\nRegistered office: Unit 12 Pune\nIncorporation date: 18 November 2020",
            )
        ],
        {
            "legal_name": (1, "Kaveri Looms Private Limited"),
            "registration_number": (1, "SYN-CIN-018"),
            "registered_address": (1, "Unit 12 Pune"),
            "incorporation_date": (1, "18 November 2020", "2020-11-18"),
        },
    ),
    "gst": (
        "tax",
        [
            (
                "native",
                "GST Registration Certificate\nLegal name of business: Kaveri Looms Private Limited\nGSTIN: DEMO-GST-018\nTrade name: Kaveri Weaving\nIssue date: 19/11/2020",
            )
        ],
        {
            "business_name": (1, "Kaveri Looms Private Limited"),
            "tax_id": (1, "DEMO-GST-018"),
            "trading_name": (1, "Kaveri Weaving"),
            "issue_date": (1, "19/11/2020", "2020-11-19"),
        },
    ),
    "bank_alias": (
        "bank",
        [
            (
                "native",
                "Bank verification letter\nAccount holder: Kaveri Looms Pvt Ltd\nBank name: Fictional Deccan Bank\nIFSC: DEMO0001234",
            )
        ],
        {
            "account_holder": (1, "Kaveri Looms Pvt Ltd"),
            "bank_name": (1, "Fictional Deccan Bank"),
            "ifsc": (1, "DEMO0001234"),
        },
    ),
    "bank_neighbor": (
        "bank",
        [
            (
                "native",
                "Bank verification document\nAccount holder: Kaveri Loom Private Limited\nRegistered address: Unit 21 Pune",
            )
        ],
        {
            "account_holder": (1, "Kaveri Loom Private Limited"),
            "registered_address": (1, "Unit 21 Pune"),
        },
    ),
    "tax_changed": (
        "tax",
        [
            (
                "native",
                "Tax registration certificate\nTax ID: DEMO-GST-081\nRegistered business name: Kaveri Looms Private Limited",
            )
        ],
        {
            "tax_id": (1, "DEMO-GST-081"),
            "business_name": (1, "Kaveri Looms Private Limited"),
        },
    ),
    "scan": (
        "insurance",
        [
            (
                "scan",
                "Certificate of insurance\nPolicyholder: Indigo Freight\nPolicy number: TEST-P42\nCoverage end: 2026-01-31",
            )
        ],
        {
            "policyholder": (1, "Indigo Freight"),
            "policy_number": (1, "TEST-P42"),
            "expiry_date": (1, "2026-01-31"),
        },
    ),
    "quarter_turn": (
        "bank",
        [
            (
                "scan90",
                "Bank verification letter\nAccount holder: Synthetic Amber\nBank name: Test Valley Bank",
            )
        ],
        {
            "account_holder": (1, "Synthetic Amber"),
            "bank_name": (1, "Test Valley Bank"),
        },
    ),
    "reverse_turn": (
        "registration",
        [
            (
                "scan270",
                "Company registration certificate\nLegal name: Test Harbour Limited\nRegistration number: SAMPLE-278",
            )
        ],
        {
            "legal_name": (1, "Test Harbour Limited"),
            "registration_number": (1, "SAMPLE-278"),
        },
    ),
    "inverted": (
        "agreement",
        [
            (
                "scan180",
                "Supplier agreement\nParties: Indigo Freight and Test Harbour\nAgreement date: 2023-05-18",
            )
        ],
        {
            "parties": (1, "Indigo Freight and Test Harbour"),
            "agreement_date": (1, "2023-05-18"),
        },
    ),
    "rotated_metadata": (
        "insurance",
        [
            (
                "metadata90",
                "Insurance certificate\nInsurer: Synthetic Valley Cover\nCoverage end: 2028-10-31",
            )
        ],
        {"insurer": (1, "Synthetic Valley Cover"), "expiry_date": (1, "2028-10-31")},
    ),
    "low_resolution": (
        "tax",
        [
            (
                "low",
                "Tax registration document\nTax ID: TEST-O0I1\nRegistered business name: Demo Mill",
            )
        ],
        {"tax_id": (1, "TEST-O0I1"), "business_name": (1, "Demo Mill")},
    ),
    "office_copy": (
        "insurance",
        [
            (
                "noisy",
                "Insurance certificate\nPolicy number: TEST-Z8\nPolicyholder: Demo Meadow",
            )
        ],
        {"policy_number": (1, "TEST-Z8"), "policyholder": (1, "Demo Meadow")},
    ),
    "unreadable": ("unknown", [("blank", "")], {}),
    "unsupported": (
        "unknown",
        [
            (
                "native",
                "Stock ledger\nCompany name: Synthetic Metal\nClosing balance: 21",
            )
        ],
        {},
    ),
    "competing_headings": (
        "unknown",
        [("native", "Insurance certificate\nSupplier agreement\nParties: Demo West")],
        {},
    ),
    "missing": (
        "bank",
        [("native", "Bank verification letter\nAccount holder:\nIFSC: DEMO0007042")],
        {"ifsc": (1, "DEMO0007042")},
    ),
    "competing_values": (
        "tax",
        [("native", "Tax registration certificate\nTax ID: DEMO-A1\nTax ID: DEMO-B1")],
        {},
    ),
    "two_pages": (
        "insurance",
        [
            ("native", "Insurance certificate\nPolicy number: SYNTH-814"),
            ("scan", "Insurer: Example Cover\nExpiry date: 2027-03-25"),
        ],
        {
            "policy_number": (1, "SYNTH-814"),
            "insurer": (2, "Example Cover"),
            "expiry_date": (2, "2027-03-25"),
        },
    ),
    "ambiguous_date": (
        "tax",
        [("native", "Tax registration document\nExpiry date: 02/03/2026")],
        {"expiry_date": (1, "02/03/2026", None)},
    ),
    "impossible_date": (
        "tax",
        [("native", "Tax registration document\nExpiry date: 2025-02-29")],
        {"expiry_date": (1, "2025-02-29", None)},
    ),
    "crossed_dates": (
        "insurance",
        [
            (
                "native",
                "Certificate of insurance\nCoverage start: 23 Dec 2025\nCoverage end: 22 Dec 2025",
            )
        ],
        {
            "coverage_date": (1, "23 Dec 2025", "2025-12-23"),
            "expiry_date": (1, "22 Dec 2025", "2025-12-22"),
        },
    ),
    "unsupported_table": (
        "bank",
        [
            (
                "native",
                "Bank verification letter\nItem                     Value\nAccount holder           Test Orchard\nBank name                Fictional Bank",
            )
        ],
        {"account_holder": (1, "Test Orchard"), "bank_name": (1, "Fictional Bank")},
    ),
    "wrapped_address": (
        "registration",
        [
            (
                "native",
                "Company registration certificate\nRegistered office: Unit 21\n                   Synthetic Dock Road",
            )
        ],
        {"registered_address": (1, "Unit 21 Synthetic Dock Road")},
    ),
    "masked_holder": (
        "bank",
        [("native", "Bank verification letter\nAccount holder: [REDACTED]")],
        {"account_holder": (1, "[REDACTED]")},
    ),
}
CONFLICTS = {("competing_values", "tax_id"): {(1, "DEMO-A1"), (1, "DEMO-B1")}}
# The second specimen is deliberately the same byte string, with a distinct inventory ID.
DUPLICATES = {"incorporation_copy": "incorporation"}

# Each packet has one primary target, its policy (when needed), and the expected outcome.
PACKETS = [
    (["incorporation", "gst"], "name", "exact_match", []),
    (["incorporation", "bank_alias"], "bank_holder", "normalized_match", []),
    (["incorporation", "bank_neighbor"], "bank_holder", "conflict", []),
    (["incorporation", "bank_neighbor"], "address", "conflict", []),
    (["incorporation", "masked_holder"], "bank_holder", "insufficient", []),
    (
        ["gst", "tax_changed"],
        "identifier",
        "conflict",
        [{"category": "tax", "identifier_scheme": "exact_local"}],
    ),
    (["scan"], "expiry_date", "expired", [{"category": "insurance", "expiry": True}]),
    (
        ["two_pages"],
        "expiry_date",
        "valid",
        [{"category": "insurance", "expiry": True}],
    ),
    (
        ["ambiguous_date"],
        "expiry_date",
        "ambiguous",
        [{"category": "tax", "expiry": True}],
    ),
    (
        ["impossible_date"],
        "expiry_date",
        "unreadable",
        [{"category": "tax", "expiry": True}],
    ),
    (
        ["crossed_dates"],
        "date_order",
        "conflict",
        [{"category": "insurance", "expiry": True}],
    ),
    (["competing_values"], "within_document", "conflict", []),
    (["incorporation", "incorporation_copy"], "duplicate_document", "duplicate", []),
    (["unsupported"], "requirement", "unconfirmed", [{"category": "tax"}]),
    (["quarter_turn"], "requirement", "received", [{"category": "bank"}]),
    (["missing"], "requirement", "missing_document", [{"category": "agreement"}]),
    (["competing_headings"], "classification", "insufficient", []),
]
