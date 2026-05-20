import re

INVALID_LITERALS = {
    "True": "true",
    "False": "false",
    "None": "null",
}

# Matches a double-quoted string with escape handling
_DQ_STRING = r'"([^"\\]|\\.)*"'


def _find_string_regions(text):
    """Return (start, end) positions of all double-quoted string regions."""
    regions = []
    in_string = False
    string_start = 0
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and in_string:
            i += 2
            continue
        if c == '"':
            if in_string:
                regions.append((string_start, i + 1))
                in_string = False
            else:
                string_start = i
                in_string = True
        i += 1
    return regions


def _inside_string(pos, regions):
    for start, end in regions:
        if start <= pos < end:
            return True
    return False


def _replace_from_right(text, replacements):
    """Apply (start, end, replacement) tuples from right to left."""
    for start, end, repl in sorted(replacements, key=lambda x: x[0], reverse=True):
        text = text[:start] + repl + text[end:]
    return text


# ---------------------------------------------------------------------------
# Repair functions — each takes (text, ReportBuilder) and returns repaired text
# ---------------------------------------------------------------------------

def repair_markdown_fences(text, report):
    m = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.DOTALL)
    if not m:
        return text
    inner = m.group(1)
    report.add_fix(
        "MarkdownFence",
        m.start(),
        text[m.start():m.end()],
        inner,
        "Extracted JSON from markdown code fence",
    )
    return inner


def repair_comments(text, report):
    string_regions = _find_string_regions(text)
    removals = []

    # Block comments /* ... */
    for m in re.finditer(r"/\*.*?\*/", text, re.DOTALL):
        if not _inside_string(m.start(), string_regions):
            removals.append((m.start(), m.end(), ""))
            report.add_fix(
                "CommentStripped",
                m.start(),
                m.group(0),
                "",
                "Removed block comment",
            )

    # Line comments // and #
    for m in re.finditer(r"(//|#)[^\n]*", text):
        if not _inside_string(m.start(), string_regions):
            removals.append((m.start(), m.end(), ""))
            report.add_fix(
                "CommentStripped",
                m.start(),
                m.group(0),
                "",
                "Removed line comment",
            )

    return _replace_from_right(text, removals)


def repair_single_quotes(text, report):
    """Convert single-quoted strings to double-quoted, escaping inner double quotes."""
    string_regions = _find_string_regions(text)
    replacements = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and _inside_string(i, string_regions):
            i += 2
            continue
        if c == '"' and not _inside_string(i, string_regions):
            # Start of a double-quoted string we track; skip it
            # (the region is already in string_regions, so we skip the whole thing)
            i += 1
            continue
        if c == "'" and not _inside_string(i, string_regions):
            # Find the matching closing single quote
            j = i + 1
            while j < len(text):
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "'":
                    break
                j += 1
            if j >= len(text):
                i += 1
                continue
            # Extract inner content and escape unescaped double quotes
            inner = text[i + 1:j]
            escaped = inner.replace('\\"', '"').replace('"', '\\"')
            replacements.append((i, j + 1, '"' + escaped + '"'))
            report.add_fix(
                "SingleQuoteString",
                i,
                text[i:j + 1],
                '"' + escaped + '"',
                "Converted single-quoted string to double-quoted",
            )
            i = j + 1
            continue
        i += 1

    return _replace_from_right(text, replacements)


def repair_unquoted_keys(text, report):
    """Quote bare identifier keys that appear before : in objects."""
    string_regions = _find_string_regions(text)
    # Known keywords that should not be quoted as keys
    keywords = {"true", "false", "null", "undefined", "NaN", "Infinity"}
    replacements = []
    for m in re.finditer(r"([a-zA-Z_$][a-zA-Z0-9_$]*)(\s*):", text):
        key = m.group(1)
        # pos is inside an already-identified identifier, not inside a string,
        # but re-check: if match start is inside a string region, skip
        if _inside_string(m.start(1), string_regions):
            continue
        if key in keywords:
            continue
        # Check that the identifier is not already inside quotes
        start = m.start(1)
        if start > 0 and text[start - 1] == '"':
            continue
        replacements.append((start, m.end(1), '"' + key + '"'))
        report.add_fix(
            "UnquotedKey",
            start,
            key,
            '"' + key + '"',
            f'Quoted unquoted key "{key}"',
        )
    return _replace_from_right(text, replacements)


def repair_undefined(text, report):
    string_regions = _find_string_regions(text)
    replacements = []
    for m in re.finditer(r"\bundefined\b", text):
        if not _inside_string(m.start(), string_regions):
            replacements.append((m.start(), m.end(), "null"))
            report.add_fix(
                "UndefinedLiteral",
                m.start(),
                "undefined",
                "null",
                "Replaced undefined with null",
            )
    return _replace_from_right(text, replacements)


def repair_hex(text, report):
    string_regions = _find_string_regions(text)
    replacements = []
    for m in re.finditer(r"0x([0-9a-fA-F]+)", text):
        if not _inside_string(m.start(), string_regions):
            dec = str(int(m.group(1), 16))
            replacements.append((m.start(), m.end(), dec))
            report.add_fix(
                "HexLiteral",
                m.start(),
                m.group(0),
                dec,
                f"Converted hex {m.group(0)} to decimal {dec}",
            )
    return _replace_from_right(text, replacements)


def repair_literals(text, report):
    string_regions = _find_string_regions(text)
    for bad, good in INVALID_LITERALS.items():
        replacements = []
        for m in re.finditer(rf"\b{bad}\b", text):
            if not _inside_string(m.start(), string_regions):
                replacements.append((m.start(), m.end(), good))
                report.add_fix(
                    "InvalidLiteral",
                    m.start(),
                    bad,
                    good,
                    f"Replaced {bad} with {good}",
                )
        text = _replace_from_right(text, replacements)
    return text


def repair_missing_commas(text, report):
    """Insert missing commas between adjacent values in arrays and objects.

    After literal repair, valid value terminators are: ", 0-9, e (true/false),
    l (null), }, ].
    Valid value starters are: ", 0-9, -, t (true), f (false), n (null), {, [.
    """
    string_regions = _find_string_regions(text)

    def _in_string(pos):
        return _inside_string(pos, string_regions)

    # Patterns: (something that ends a value) whitespace (something that starts a value)
    # with no comma, colon, or closing bracket between them.
    patterns = [
        # String end followed by string start
        (r'"\s+(?=")', lambda m: m.end() if not _in_string(m.start()) else None),
        # String end followed by {, [, -, digit, true, false, null
        (r'"\s+(?=[{\[\-\d]|\btrue\b|\bfalse\b|\bnull\b)', lambda m: m.end() if not _in_string(m.start()) else None),
        # Digit followed by string start
        (r'\d\s+(?=")', lambda m: m.end() if not _in_string(m.start()) else None),
        # Digit followed by {, [, -, digit, true, false, null
        (r'\d\s+(?=[{\[\-\d]|\btrue\b|\bfalse\b|\bnull\b)', lambda m: m.end() if not _in_string(m.start()) else None),
        # true/false/null followed by string
        (r'\b(true|false|null)\b\s+(?=")', lambda m: m.end() if not _in_string(m.start()) else None),
        # true/false/null followed by {, [, -, digit, true, false, null
        (r'\b(true|false|null)\b\s+(?=[{\[\-\d]|\btrue\b|\bfalse\b|\bnull\b)', lambda m: m.end() if not _in_string(m.start()) else None),
        # } or ] followed by string
        (r'[}\]]\s+(?=")', lambda m: m.end() if not _in_string(m.start()) else None),
        # } or ] followed by {, [, -, digit, true, false, null
        (r'[}\]]\s+(?=[{\[\-\d]|\btrue\b|\bfalse\b|\bnull\b)', lambda m: m.end() if not _in_string(m.start()) else None),
    ]

    insertions = []  # (position, text_to_insert) — apply right-to-left
    for pattern, validator in patterns:
        for m in re.finditer(pattern, text):
            pos = validator(m)
            if pos is not None:
                # Insert comma at the whitespace region, keeping trailing whitespace
                ws_end = m.end()
                # Find the start of whitespace
                ws_start = m.end() - 1
                while ws_start >= m.start() and text[ws_start] in ' \t\n\r':
                    ws_start -= 1
                ws_start += 1
                # Insert comma at ws_start
                insertions.append((ws_start, ","))

    # Deduplicate by position
    seen = set()
    unique = []
    for pos, ch in insertions:
        if pos not in seen:
            seen.add(pos)
            unique.append((pos, ch))

    for pos, ch in sorted(unique, key=lambda x: x[0], reverse=True):
        text = text[:pos] + ch + text[pos:]
        report.add_fix(
            "MissingComma",
            pos,
            "",
            ",",
            "Inserted missing comma",
        )

    return text


def repair_extra_commas(text, report):
    """Collapse consecutive commas (, , → ,) and leading/trailing double commas."""
    string_regions = _find_string_regions(text)
    replacements = []
    for m in re.finditer(r",\s*,+", text):
        if not _inside_string(m.start(), string_regions):
            replacements.append((m.start(), m.end(), ","))
            report.add_fix(
                "ExtraComma",
                m.start(),
                m.group(0),
                ",",
                "Collapsed multiple commas into one",
            )
    return _replace_from_right(text, replacements)


def repair_trailing_commas(text, report):
    pattern = r",(\s*[}\]])"
    matches = list(re.finditer(pattern, text))
    for match in matches:
        report.add_fix(
            "TrailingComma",
            match.start(),
            ",",
            "",
            "Removed trailing comma",
        )
    return re.sub(pattern, r"\1", text)


def repair_unterminated(text, report):
    """Close unterminated strings and missing brackets/braces."""
    # Step 1 — Close unterminated strings
    # Scan for unescaped quotes; if we end mid-string, insert " before
    # any trailing structural characters that should stay outside.
    result = list(text)
    i = 0
    in_string = False
    while i < len(result):
        c = result[i]
        if c == "\\" and in_string:
            i += 2
            continue
        if c == '"':
            in_string = not in_string
        i += 1

    if in_string:
        # Find the right insertion point: before trailing } ] and whitespace
        insert_at = len(result)
        while insert_at > 0 and result[insert_at - 1] in "}]\n\r\t ":
            insert_at -= 1
        result.insert(insert_at, '"')
        report.add_fix(
            "StructuralClosure",
            insert_at,
            "",
            '"',
            "Closed unterminated string",
        )

    working = "".join(result)

    # Step 2 — Count open/close braces and brackets (skip inside strings)
    string_regions = _find_string_regions(working)
    depth_map = {"{": "}", "[": "]"}
    stack = []
    for i, c in enumerate(working):
        if _inside_string(i, string_regions):
            continue
        if c in "{[":
            stack.append((c, i))
        elif c in "}]":
            if stack and depth_map.get(stack[-1][0]) == c:
                stack.pop()

    closers = []
    for bracket, pos in reversed(stack):
        closer = depth_map[bracket]
        closers.append(closer)
        report.add_fix(
            "StructuralClosure",
            pos,
            "",
            closer,
            f"Closed missing {closer}",
        )

    return working + "".join(closers)


def extract_valid(text, report):
    """Use json.JSONDecoder.raw_decode to extract the first valid JSON value,
    discarding trailing garbage."""
    import json
    try:
        json.loads(text)
        return text  # already valid
    except json.JSONDecodeError as e:
        if "Extra data" not in str(e) and "extra data" not in str(e).lower():
            raise

    decoder = json.JSONDecoder()
    try:
        data, idx = decoder.raw_decode(text)
    except json.JSONDecodeError:
        return text  # can't extract, let the final loads() fail

    if idx < len(text):
        trailing = text[idx:]
        report.add_fix(
            "TrailingGarbage",
            idx,
            trailing,
            "",
            f"Discarded {len(trailing)} characters of trailing garbage",
        )
    return text[:idx]
