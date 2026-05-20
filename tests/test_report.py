from jsonrepair import loads


def test_no_repairs_report():
    data, report = loads('{"x": 1}')

    assert data == {"x": 1}
    assert report.valid is True
    assert report.repaired is False
    assert report.confidence == 1.0
    assert report.repair_count == 0
    assert report.fixes == []


def test_repaired_flag():
    _, report = loads('{"x": True}')
    assert report.repaired is True


def test_literal_fix_fields():
    _, report = loads('{"x": True}')

    assert report.repair_count == 1
    fix = report.fixes[0]
    assert fix.type == "InvalidLiteral"
    assert fix.original == "True"
    assert fix.replacement == "true"
    assert fix.message == "Replaced True with true"


def test_trailing_comma_fix_fields():
    _, report = loads('{"x": 1,}')

    assert report.repair_count == 1
    fix = report.fixes[0]
    assert fix.type == "TrailingComma"
    assert fix.original == ","
    assert fix.replacement == ""
    assert fix.message == "Removed trailing comma"


def test_confidence_decay_single_fix():
    _, report = loads('{"x": True}')
    assert report.confidence == 0.98  # 1.0 - 0.02


def test_confidence_decay_mixed():
    _, report = loads('{"x": True, "y": False,}')

    assert report.repair_count == 3
    # Two InvalidLiteral (0.02 each) + one TrailingComma (0.01) = 0.05 total
    assert report.confidence == 0.95


def test_confidence_never_negative():
    # Many fixes should floor at 0.0, not go negative
    text = "[" + ",".join(["True"] * 60) + ",]"
    _, report = loads(text)
    assert report.confidence >= 0.0


def test_position_is_int():
    _, report = loads('{"x": True}')
    assert isinstance(report.fixes[0].position, int)
    assert report.fixes[0].position >= 0
