from support_assistant.parsers.excel_parser import _detect_header

def test_header_detection_skips_title_rows():
    rows = [
        ["Operational Escalation Matrix v5.0", "", ""],
        ["", "", ""],
        ["Rule ID", "Category", "Condition", "Route To"],
        ["ACH-01", "Payments", "Pending", "Ops"]
    ]
    assert _detect_header(rows) == 2
