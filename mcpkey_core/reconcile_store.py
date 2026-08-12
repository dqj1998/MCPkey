from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class ReconcileRecord:
    request_key: str
    proof_session: str
    args_hash: str
    issued_at: float


class ReconcileStore(Protocol):
    async def put(self, record: ReconcileRecord, ttl_s: int) -> None:
        ...

    async def pop_by_request_key(self, request_key: str) -> ReconcileRecord | None:
        ...

    async def pop_by_proof_session(self, proof_session: str) -> ReconcileRecord | None:
        ...
