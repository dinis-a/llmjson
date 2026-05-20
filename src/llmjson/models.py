from dataclasses import dataclass, field

@dataclass
class Fix:
    type: str
    position: int
    original: str
    replacement: str
    message: str

@dataclass
class RepairReport:
    valid: bool = False
    repaired: bool = False
    confidence: float = 1.0
    fixes: list[Fix] = field(default_factory=list)

    @property
    def repair_count(self) -> int:
        return len(self.fixes)