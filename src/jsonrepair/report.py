from .models import Fix, RepairReport

PENALTIES = {
    "TrailingComma": 0.01,
    "MarkdownFence": 0.01,
    "CommentStripped": 0.01,
    "InvalidLiteral": 0.02,
    "UndefinedLiteral": 0.02,
    "UnquotedKey": 0.03,
    "HexLiteral": 0.03,
    "SingleQuoteString": 0.05,
    "ExtraComma": 0.05,
    "TrailingGarbage": 0.05,
    "MissingComma": 0.08,
    "StructuralClosure": 0.15,
}


class ReportBuilder:
    def __init__(self):
        self.report = RepairReport()

    def add_fix(
        self,
        type_: str,
        position: int,
        original: str,
        replacement: str,
        message: str,
    ):
        self.report.repaired = True

        self.report.fixes.append(
            Fix(
                type=type_,
                position=position,
                original=original,
                replacement=replacement,
                message=message,
            )
        )

        self.report.confidence -= PENALTIES.get(type_, 0.05)
        self.report.confidence = max(
            self.report.confidence,
            0.0
        )

    def build(self):
        return self.report
