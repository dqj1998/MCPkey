import time

from .reconcile_store import ReconcileRecord


class InMemoryReconcileStore:
    def __init__(self):
        self._by_request_key: dict[str, ReconcileRecord] = {}
        self._session_to_key: dict[str, str] = {}

    def _cleanup(self) -> None:
        now = time.time()
        expired_keys = [
            k for k, v in self._by_request_key.items()
            if (now - v.issued_at) > 120
        ]
        for key in expired_keys:
            rec = self._by_request_key.pop(key, None)
            if rec:
                self._session_to_key.pop(rec.proof_session, None)

    async def put(self, record: ReconcileRecord, ttl_s: int) -> None:
        self._cleanup()
        self._by_request_key[record.request_key] = record
        self._session_to_key[record.proof_session] = record.request_key

    async def pop_by_request_key(self, request_key: str) -> ReconcileRecord | None:
        rec = self._by_request_key.pop(request_key, None)
        if rec:
            self._session_to_key.pop(rec.proof_session, None)
        return rec

    async def pop_by_proof_session(self, proof_session: str) -> ReconcileRecord | None:
        request_key = self._session_to_key.pop(proof_session, None)
        if not request_key:
            return None
        return self._by_request_key.pop(request_key, None)
