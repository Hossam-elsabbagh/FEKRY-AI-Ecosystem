"""External execution boundary and instrumented demo providers."""

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Protocol


class PreDispatchFailure(Exception):
    """The connector can establish that the provider received no operation."""


class ProviderRejected(Exception):
    """A definitive provider rejection that will not be retried."""


class Connector(Protocol):
    def execute(self, intent: str, payload: dict, *, operation_id: str) -> dict: ...


@dataclass
class MockConnector:
    calls: list = field(default_factory=list)
    attempts: list = field(default_factory=list)
    failure: str | None = None

    def execute(self, intent, payload, *, operation_id):
        entry = {"intent": intent, "parameters": deepcopy(payload), "operation_id": operation_id}
        self.attempts.append(entry)
        if self.failure == "before_dispatch":
            raise PreDispatchFailure("simulated pre-dispatch failure")
        self.calls.append(entry)
        if self.failure == "unknown":
            raise TimeoutError("simulated lost provider response")
        if self.failure == "rejected":
            raise ProviderRejected("simulated definitive rejection")
        if intent == "check_availability":
            return {"mode": "mock", "busy": []}
        return {"mode": "mock", "receipt": f"mock-{len(self.calls)}"}
