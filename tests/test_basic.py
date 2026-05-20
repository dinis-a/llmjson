from jsonrepair import loads


def test_valid_json_object():
    data, report = loads('{"a": 1}')
    assert data["a"] == 1
    assert report.valid


def test_valid_json_array():
    data, report = loads('[1, 2, 3]')
    assert data == [1, 2, 3]
    assert report.valid


def test_valid_json_nested():
    data, report = loads('{"a": {"b": [1, 2]}}')
    assert data == {"a": {"b": [1, 2]}}
    assert report.valid


def test_valid_json_string():
    data, report = loads('{"key": "value"}')
    assert data == {"key": "value"}
    assert report.valid


def test_valid_json_numbers():
    data, report = loads('{"int": 42, "float": 3.14, "neg": -7}')
    assert data == {"int": 42, "float": 3.14, "neg": -7}
    assert report.valid


def test_valid_json_bools_and_null():
    data, report = loads('{"t": true, "f": false, "n": null}')
    assert data == {"t": True, "f": False, "n": None}
    assert report.valid
    assert report.repaired is False
