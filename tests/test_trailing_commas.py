from jsonrepair import loads


def test_trailing_comma_in_object():
    data, report = loads('{"a": 1,}')

    assert data["a"] == 1
    assert report.repair_count == 1


def test_trailing_comma_in_array():
    data, report = loads('[1, 2,]')

    assert data == [1, 2]
    assert report.repair_count == 1


def test_trailing_comma_in_nested_object():
    data, report = loads('{"a": {"b": 2,},}')

    assert data == {"a": {"b": 2}}
    assert report.repair_count == 2


def test_trailing_comma_in_nested_array():
    data, report = loads('[[1, 2,], [3, 4,],]')

    assert data == [[1, 2], [3, 4]]
    assert report.repair_count == 3


def test_multiple_trailing_commas_in_object():
    data, report = loads('{"a": 1, "b": 2, "c": 3,}')

    assert data == {"a": 1, "b": 2, "c": 3}
    # Only the final comma before } is trailing; the others separate valid key-value pairs
    assert report.repair_count == 1


def test_trailing_comma_with_whitespace():
    data, report = loads('{"a": 1,\n}')

    assert data["a"] == 1
    assert report.repair_count == 1
