import json

from .repairer import (
    extract_valid,
    repair_comments,
    repair_extra_commas,
    repair_hex,
    repair_literals,
    repair_markdown_fences,
    repair_missing_commas,
    repair_single_quotes,
    repair_trailing_commas,
    repair_undefined,
    repair_unquoted_keys,
    repair_unterminated,
)
from .report import ReportBuilder


def loads(text: str):
    report = ReportBuilder()
    repaired = text

    repaired = repair_markdown_fences(repaired, report)
    repaired = repair_single_quotes(repaired, report)
    repaired = repair_comments(repaired, report)
    repaired = repair_unquoted_keys(repaired, report)
    repaired = repair_undefined(repaired, report)
    repaired = repair_hex(repaired, report)
    repaired = repair_literals(repaired, report)
    repaired = repair_missing_commas(repaired, report)
    repaired = repair_extra_commas(repaired, report)
    repaired = repair_trailing_commas(repaired, report)
    repaired = repair_unterminated(repaired, report)

    try:
        repaired = extract_valid(repaired, report)
    except json.JSONDecodeError:
        pass

    data = json.loads(repaired)

    final_report = report.build()
    final_report.valid = True

    return data, final_report
