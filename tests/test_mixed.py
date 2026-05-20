from jsonrepair import loads


def test_literal_and_trailing_comma():
    data, report = loads('{"ok": True, "items": [1, 2,],}')

    assert data == {"ok": True, "items": [1, 2]}
    assert report.repair_count == 3  # 1 literal + 2 trailing commas (array and object)
    assert report.repaired is True
    assert report.valid is True


def test_all_literals_and_trailing_commas():
    data, report = loads(
        '{"a": True, "b": False, "c": None, "d": [1, 2,],}'
    )

    assert data == {"a": True, "b": False, "c": None, "d": [1, 2]}
    assert report.repair_count == 5  # 3 literals + 2 trailing commas


def test_nested_trailing_commas():
    data, report = loads('{"outer": {"inner": [1, 2,],},}')

    assert data == {"outer": {"inner": [1, 2]}}
    assert report.repair_count == 3  # trailing in array, inner object, outer object


def test_mixed_fix_types_in_report():
    _, report = loads('{"x": True,}')

    types = {fix.type for fix in report.fixes}
    assert "InvalidLiteral" in types
    assert "TrailingComma" in types
    assert report.repair_count == 2
