from dataclasses import dataclass
from enum import Enum
from typing import Optional


class CNameAction(str, Enum):
    ADDED = "added"
    UPDATED = "updated"
    NOOP = "noop"


@dataclass(frozen=True)
class CNameResult:
    action: CNameAction
    domain: str
    target: str
    previous_target: Optional[str] = None

