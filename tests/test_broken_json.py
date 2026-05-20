import math

import pytest

from jsonrepair import loads

_SKIP = object()


def _data_equal(a, b):
    if a is b:
        return True
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return False
        return all(_data_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(_data_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) and math.isnan(b):
            return True
        return a == b
    return a == b


SUCCESS_CASES = [
    # -- Python literals --
    ('{"ok": True}', {"ok": True}, 1, {"InvalidLiteral"}, "True literal"),
    ('{"ok": False}', {"ok": False}, 1, {"InvalidLiteral"}, "False literal"),
    ('{"ok": None}', {"ok": None}, 1, {"InvalidLiteral"}, "None literal"),
    ('{"a": True, "b": False, "c": None}',
     {"a": True, "b": False, "c": None}, 3, {"InvalidLiteral"}, "All three literals"),
    ("[True, False, None]", [True, False, None], 3, {"InvalidLiteral"}, "Literals in array"),
    ('{"nested": {"deep": True}}', {"nested": {"deep": True}}, 1, {"InvalidLiteral"},
     "Nested literal"),
    ('{"True": True}', {"True": True}, 1, {"InvalidLiteral"},
     "Key named True: only value repaired"),
    ('{"dupe": True, "also": True}', {"dupe": True, "also": True}, 2, {"InvalidLiteral"},
     "Duplicate literals"),
    ('{"a": True, "b": True, "c": True, "d": True, "e": True}',
     {"a": True, "b": True, "c": True, "d": True, "e": True}, 5, {"InvalidLiteral"},
     "Many True literals"),
    ('"True"', "True", 0, set(), "String True: preserved"),
    ('"The value is True or False"', "The value is True or False", 0, set(),
     "Literals inside string: no false positives"),

    # -- Trailing commas --
    ('{"a": 1,}', {"a": 1}, 1, {"TrailingComma"}, "Trailing comma in object"),
    ('[1, 2,]', [1, 2], 1, {"TrailingComma"}, "Trailing comma in array"),
    ('{"a": {"b": 2,},}', {"a": {"b": 2}}, 2, {"TrailingComma"},
     "Nested trailing commas"),
    ('[[1, 2,], [3, 4,],]', [[1, 2], [3, 4]], 3, {"TrailingComma"},
     "Nested array trailing commas"),
    ('{"a": 1,\n}', {"a": 1}, 1, {"TrailingComma"}, "Trailing comma + whitespace"),
    ('{"a": 1, "b": 2, "c": 3,}', {"a": 1, "b": 2, "c": 3}, 1, {"TrailingComma"},
     "Only last comma is trailing"),
    ('{"x": [1, 2,], "y": [3, 4,]}', {"x": [1, 2], "y": [3, 4]}, 2, {"TrailingComma"},
     "Multiple sibling trailing commas"),
    ('{"key": "value,",}', {"key": "value,"}, 1, {"TrailingComma"},
     "Comma inside string vs trailing comma"),

    # -- Mixed --
    ('{"ok": True, "items": [1, 2,],}',
     {"ok": True, "items": [1, 2]}, 3, {"InvalidLiteral", "TrailingComma"},
     "Literal + trailing commas"),
    ('{"a": True, "b": False, "c": None, "d": [1, 2,],}',
     {"a": True, "b": False, "c": None, "d": [1, 2]}, 5,
     {"InvalidLiteral", "TrailingComma"}, "All literals + trailing commas"),
    ('{"deep": {"x": True,},}',
     {"deep": {"x": True}}, 3, {"InvalidLiteral", "TrailingComma"},
     "Literal + nested trailing commas"),
    ('[True, False, None,]',
     [True, False, None], 4, {"InvalidLiteral", "TrailingComma"},
     "Literals + trailing comma in array"),

    # -- Unquoted keys --
    ('{key: "value"}', {"key": "value"}, 1, {"UnquotedKey"}, "Unquoted single key"),
    ('{name: "Alice", age: 30, city: "Paris"}',
     {"name": "Alice", "age": 30, "city": "Paris"}, 3, {"UnquotedKey"},
     "Multiple unquoted keys"),
    ('{items: [1, 2, 3], meta: {page: 1}}',
     {"items": [1, 2, 3], "meta": {"page": 1}}, 3, {"UnquotedKey"},
     "Nested unquoted keys"),
    ('{"ok": True, reason: "see issue #42"}',
     {"ok": True, "reason": "see issue #42"}, 2, {"InvalidLiteral", "UnquotedKey"},
     "Mixed quoted and unquoted keys"),

    # -- Single-quoted strings --
    ("{'key': 'value'}", {"key": "value"}, 2, {"SingleQuoteString"},
     "Single-quoted keys and values"),
    ('{"mixed": \'value\'}', {"mixed": "value"}, 1, {"SingleQuoteString"},
     "Single-quoted value"),
    ("['a', 'b', 'c']", ["a", "b", "c"], 3, {"SingleQuoteString"},
     "Single-quoted array elements"),

    # -- Comments --
    ('{"a": 1 /* inline comment */}', {"a": 1}, 1, {"CommentStripped"},
     "Block comment stripped"),
    ('// line comment\n{"a": 1}', {"a": 1}, 1, {"CommentStripped"},
     "Line comment before JSON"),
    ('{"a": 1 // trailing comment\n}', {"a": 1}, 1, {"CommentStripped"},
     "Trailing line comment"),
    ('{"a": 1, # hash comment\n"b": 2}', {"a": 1, "b": 2}, 1, {"CommentStripped"},
     "Hash comment"),

    # -- Missing/extra commas --
    ('{"a": 1 "b": 2}', {"a": 1, "b": 2}, 1, {"MissingComma"},
     "Missing comma between pairs"),
    ('[1 2 3]', [1, 2, 3], 2, {"MissingComma"}, "Missing commas in array"),
    ('{"a": 1,, "b": 2}', {"a": 1, "b": 2}, 1, {"ExtraComma"},
     "Double comma collapsed"),

    # -- Unterminated structures --
    ('{"a": 1', {"a": 1}, 1, {"StructuralClosure"}, "Missing closing brace"),
    ('[1, 2, 3', [1, 2, 3], 1, {"StructuralClosure"}, "Missing closing bracket"),
    ('{"a": "unclosed string}', {"a": "unclosed string"}, 1, {"StructuralClosure"},
     "Unterminated string closed"),
    ('{"nested": {"a": 1}', {"nested": {"a": 1}}, 1, {"StructuralClosure"},
     "Missing outer brace"),

    # -- Trailing garbage / fences --
    ('{"a": 1} extra text', {"a": 1}, 1, {"TrailingGarbage"},
     "Trailing garbage discarded"),
    ('{"a": 1}\n{"b": 2}', {"a": 1}, 2, {"MissingComma", "TrailingGarbage"},
     "Concatenated JSON: first value extracted"),
    ('```json\n{"a": 1}\n```', {"a": 1}, 1, {"MarkdownFence"},
     "Markdown fence extracted"),
    ('{"a": 1} Sure! Here you go:', {"a": 1}, 2, {"UnquotedKey", "TrailingGarbage"},
     "Suffix text discarded"),

    # -- Hex / undefined --
    ('{"hex": 0xFF}', {"hex": 255}, 1, {"HexLiteral"}, "Hex to decimal"),
    ('{"a": undefined}', {"a": None}, 1, {"UndefinedLiteral"}, "undefined → null"),

    # -- NaN / Infinity --
    ('{"value": NaN}', _SKIP, 0, set(), "NaN literal"),
    ('{"value": Infinity}', _SKIP, 0, set(), "Infinity literal"),
    ('{"value": -Infinity}', _SKIP, 0, set(), "Negative Infinity"),
    ("[NaN, Infinity, -Infinity]", _SKIP, 0, set(), "NaN/Infinity in array"),

    # -- Edge: valid JSON --
    ('{"a": 1, "a": 2}', {"a": 2}, 0, set(), "Duplicate keys: last wins"),
    ('{"big": 123e456}', _SKIP, 0, set(), "Large exponent → inf"),
    ('{"a": 1, "b": "hello", "c": true, "d": false, "e": null}',
     {"a": 1, "b": "hello", "c": True, "d": False, "e": None}, 0, set(),
     "Already-valid JSON"),
    ('[1, 2.5, -3, "text", true, null]', [1, 2.5, -3, "text", True, None], 0, set(),
     "Already-valid array"),
    ('{}', {}, 0, set(), "Empty object"),
    ('[]', [], 0, set(), "Empty array"),
    ('""', "", 0, set(), "Empty string"),
    ('42', 42, 0, set(), "Bare number"),
    ('true', True, 0, set(), "Bare JSON true"),
    ('null', None, 0, set(), "Bare null"),
    ('{"escaped": "quote\\"inside", "newline": "line1\\nline2", '
     '"tab": "col1\\tcol2", "unicode": "\\u2603"}',
     {"escaped": 'quote"inside', "newline": "line1\nline2",
      "tab": "col1\tcol2", "unicode": "☃"}, 0, set(),
     "Properly escaped strings"),
    ('{"deep": {"a": [1, 2, {"b": [3, 4]}]}}',
     {"deep": {"a": [1, 2, {"b": [3, 4]}]}}, 0, set(),
     "Deeply nested valid JSON"),

    # -- Stress --
    ("[" + ",".join(["True"] * 60) + ",]",
     [True] * 60, 61, {"InvalidLiteral", "TrailingComma"},
     "Stress: 60 True + trailing comma"),
    ('{"' + '": True, "'.join([f"k{i}" for i in range(20)]) + '": True}',
     {f"k{i}": True for i in range(20)}, 20, {"InvalidLiteral"},
     "Stress: 20 keys with True values"),
    ('{' + ",".join([f'"k{i}": {i}' for i in range(1, 51)]) + ',}',
     {f"k{i}": i for i in range(1, 51)}, 1, {"TrailingComma"},
     "Stress: 50 key-value pairs + trailing comma"),

    # -- Realistic LLM outputs --
    ('{\n  "name": "Alice",\n  "age": 30,\n  "hobbies": ["reading", "coding",],\n'
     '  "active": True,\n}',
     {"name": "Alice", "age": 30, "hobbies": ["reading", "coding"], "active": True},
     3, {"InvalidLiteral", "TrailingComma"}, "Realistic: LLM pretty-printed response"),
    ('{"users": [{"name": "Bob", "admin": False}, {"name": "Eve", "admin": True},]}',
     {"users": [{"name": "Bob", "admin": False}, {"name": "Eve", "admin": True}]},
     3, {"InvalidLiteral", "TrailingComma"}, "Realistic: objects with literals"),
    ('{\n  // This is a comment\n  "debug": True,\n  "log_level": "info",\n}',
     {"debug": True, "log_level": "info"}, 3,
     {"InvalidLiteral", "CommentStripped", "TrailingComma"},
     "Realistic: comment + literal + comma"),
    ('{\n  name: "Project",\n  version: "1.0",\n  dependencies: [\n'
     '    "llmjson",\n    "requests",\n  ],\n}',
     {"name": "Project", "version": "1.0", "dependencies": ["llmjson", "requests"]},
     5, {"UnquotedKey", "TrailingComma"}, "Realistic: unquoted keys everywhere"),
]


FAILURE_CASES = [
    ("{1: 'one', 2: 'two'}", "Numeric keys: not fixable"),
    ('{: 1}', "Empty key: not fixable"),
    ('{"a": }', "Missing value: not fixable"),
    ('{"leading": 007}', "Leading zeros: not valid JSON"),
    ('{"plus": +5}', "Leading plus sign: not valid JSON"),
    ('{"fn": function() { return 1; }}', "JS function literal: not fixable"),
    ('Here is your JSON: {"a": 1}', "Prefix text: can't locate JSON start"),
    ('{"a": 1, "b":}', "Missing value after comma: not fixable"),
    ('{"empty": }', "Empty value: not fixable"),
]


@pytest.mark.parametrize("raw, expected_data, expected_fixes, fix_types, label",
                         SUCCESS_CASES)
def test_repair_success(raw, expected_data, expected_fixes, fix_types, label):
    data, report = loads(raw)

    assert report.valid is True
    assert report.repair_count == expected_fixes

    got_types = {fix.type for fix in report.fixes}
    assert got_types == fix_types

    if expected_data is not _SKIP:
        assert _data_equal(data, expected_data)


@pytest.mark.parametrize("raw, label", FAILURE_CASES)
def test_repair_failure(raw, label):
    with pytest.raises(Exception):
        loads(raw)
