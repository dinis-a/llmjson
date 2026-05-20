from jsonrepair import loads


def test_true_literal():
    data, report = loads('{"ok": True}')

    assert data["ok"] is True
    assert report.repair_count == 1


def test_false_literal():
    data, report = loads('{"ok": False}')

    assert data["ok"] is False
    assert report.repair_count == 1


def test_null_literal():
    data, report = loads('{"ok": None}')

    assert data["ok"] is None
    assert report.repair_count == 1


def test_multiple_literals():
    data, report = loads('{"a": True, "b": False, "c": None}')

    assert data["a"] is True
    assert data["b"] is False
    assert data["c"] is None
    assert report.repair_count == 3


def test_literals_in_array():
    data, report = loads("[True, False, None]")

    assert data == [True, False, None]
    assert report.repair_count == 3


def test_duplicate_literals():
    data, report = loads('{"a": True, "b": True}')

    assert data["a"] is True
    assert data["b"] is True
    assert report.repair_count == 2
