"""Provider seam for a later authenticated IBM adapter. No model calls in this version."""
from typing import Protocol
class ExplanationProvider(Protocol):
    def explain(self, context: dict) -> str | None: ...
class DisabledProvider:
    def explain(self, context: dict) -> None:
        return None
