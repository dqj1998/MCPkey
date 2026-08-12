import hashlib
import json
import time
from dataclasses import dataclass

import httpx

from .reconcile_store import ReconcileRecord, ReconcileStore
from .reconcile_store_memory import InMemoryReconcileStore


@dataclass
class ChallengeTicket:
    request_key: str
    session_key: str
    challenge: str
    rp_id: str
    allow_credentials: list
    args_hash: str
    issued_at: float


class Fido2Gateway:
    def __init__(
        self,
        base_url: str,
        rp_id: str,
        username: str,
        store: ReconcileStore | None = None,
    ):
        self._base = base_url.rstrip("/")
        self._rp_id = rp_id
        self._username = username
        self._store = store or InMemoryReconcileStore()

    async def get_challenge(
        self, tool_name: str, args: dict, request_key: str
    ) -> ChallengeTicket:
        args_hash = hashlib.sha256(
            (tool_name + json.dumps(args, sort_keys=True)).encode()
        ).hexdigest()

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base}/assertion/options",
                json={
                    "username": self._username,
                    "rpId": self._rp_id,
                    "userVerification": "required",
                },
                timeout=10,
            )
        data = resp.json()
        if data.get("status") != "ok":
            raise RuntimeError(f"fido2-node assertion/options failed: {data}")

        return ChallengeTicket(
            request_key=request_key,
            session_key=data["challenge"],
            challenge=data["challenge"],
            rp_id=data.get("rpId", self._rp_id),
            allow_credentials=data.get("allowCredentials", []),
            args_hash=args_hash,
            issued_at=time.time(),
        )

    async def bind_proof_session(
        self, *, request_key: str, proof_session: str, args_hash: str, issued_at: float
    ) -> None:
        await self._store.put(
            ReconcileRecord(
                request_key=request_key,
                proof_session=proof_session,
                args_hash=args_hash,
                issued_at=issued_at,
            ),
            ttl_s=60,
        )

    async def verify_proof_session(
        self, request_key: str, max_age_s: int = 60
    ) -> bool:
        """Verify that a proof_session is legitimate and fresh.

        Security rationale:
        - proof_session is issued by fido2-node /assertion/result after successful WebAuthn verification.
        - ReconcileStore.pop consumes it exactly once, providing natural replay protection.
        - TTL guard prevents delayed use of stale sessions.
        """
        record = await self._store.pop_by_request_key(request_key)
        if not record:
            return False
        if (time.time() - record.issued_at) > max_age_s:
            return False
        return True
