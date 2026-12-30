EVALUATION_CASES = [
    {
        "case_id": "EVAL-001",
        "description": (
            "The SAP automation cannot sign in. "
            "The login screen requests a password change."
        ),
        "expected_cause": "Expired SAP password",
        "expected_evidence_id": "SYN-ADV-001",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-002",
        "description": (
            "The automation runner cannot establish "
            "a connection to the SAP server, although "
            "the credentials have not changed."
        ),
        "expected_cause": "Network connectivity failure",
        "expected_evidence_id": "SYN-ADV-002",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-003",
        "description": (
            "SAP rejects the automation login after "
            "several unsuccessful authentication attempts."
        ),
        "expected_cause": "SAP account locked",
        "expected_evidence_id": "SYN-ADV-003",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-004",
        "description": (
            "Multiple automations cannot connect to "
            "the SQL database. Monitoring indicates "
            "that the database process is not running."
        ),
        "expected_cause": "Database service stopped",
        "expected_evidence_id": "SYN-ADV-004",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-005",
        "description": (
            "The database server is reachable, but "
            "authentication fails after a recent "
            "credential rotation."
        ),
        "expected_cause": "Incorrect database credentials",
        "expected_evidence_id": "SYN-ADV-005",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-006",
        "description": (
            "Database connections started failing "
            "after a network security policy change. "
            "The database port cannot be reached."
        ),
        "expected_cause": "Firewall restrictions",
        "expected_evidence_id": "SYN-ADV-006",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-007",
        "description": (
            "The Excel automation opens the workbook "
            "successfully but cannot locate the "
            "required worksheet."
        ),
        "expected_cause": "Missing Excel worksheet",
        "expected_evidence_id": "SYN-ADV-007",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-008",
        "description": (
            "The Excel automation cannot modify a "
            "workbook because another application "
            "currently has it open."
        ),
        "expected_cause": "Excel workbook locked",
        "expected_evidence_id": "SYN-ADV-008",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-009",
        "description": (
            "An API integration returns HTTP 401. "
            "The access token has passed its validity period."
        ),
        "expected_cause": "Expired OAuth token",
        "expected_evidence_id": "SYN-ADV-009",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-010",
        "description": (
            "The automation receives HTTP 429 responses "
            "after sending a large number of API requests."
        ),
        "expected_cause": "API rate limit exceeded",
        "expected_evidence_id": "SYN-ADV-010",
        "category": "Specific",
    },
    {
        "case_id": "EVAL-011",
        "description": "The SAP automation stopped working.",
        "expected_cause": None,
        "expected_evidence_id": None,
        "category": "Ambiguous",
    },
    {
        "case_id": "EVAL-012",
        "description": "The database connection failed.",
        "expected_cause": None,
        "expected_evidence_id": None,
        "category": "Ambiguous",
    },
    {
        "case_id": "EVAL-013",
        "description": "The office printer has run out of toner.",
        "expected_cause": None,
        "expected_evidence_id": None,
        "category": "Unrelated",
    },
    {
        "case_id": "EVAL-014",
        "description": "The laptop battery is not charging.",
        "expected_cause": None,
        "expected_evidence_id": None,
        "category": "Unrelated",
    },
    {
        "case_id": "EVAL-015",
        "description": (
            "The automation fails because its "
            "local disk has insufficient free space."
        ),
        "expected_cause": "Insufficient disk space",
        "expected_evidence_id": None,
        "category": "Unseen cause",
    },
]