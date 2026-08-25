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
        service_id: str = "default",
        store: ReconcileStore | None = None,
    ):
        self._base = base_url.rstrip("/")
        self._rp_id = rp_id
        self._username = username
        self._service_id = service_id
        self._store = store or InMemoryReconcileStore()

    async def get_challenge(
        self, tool_name: str, args: dict, request_key: str
    ) -> ChallengeTicket:
        """Issue an intent-bound FIDO2 challenge via /auth/challenge.

        The server computes argsHash = SHA256(serviceId|toolName|canonicalArgs|timestamp|nonce),
        binding the challenge to this exact tool call.  The gateway stores the server-computed
        argsHash in the ticket so Round 2 can verify the client echoed it back unchanged.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base}/auth/challenge",
                json={
                    "serviceId": self._service_id,
                    "toolName": tool_name,
                    "arguments": args,
                },
                timeout=10,
            )
        data = resp.json()
        if data.get("status") != "ok":
            raise RuntimeError(f"fido2-node /auth/challenge failed: {data}")

        return ChallengeTicket(
            request_key=request_key,
            session_key=data["challenge"],
            challenge=data["challenge"],
            rp_id=data.get("rpId", self._rp_id),
            allow_credentials=data.get("allowCredentials", []),
            args_hash=data["argsHash"],   # server-computed intent binding hash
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

        Security properties:
        - ReconcileStore.pop consumes the record exactly once (replay protection).
        - TTL guard prevents delayed reuse of stale sessions.
        - Online check via /usr/validsession ensures proof_session was actually issued
          by fido2-node after a real WebAuthn ceremony — a random UUID will fail here
          because it was never inserted into fido2-node's user_sessions table.
        """
        record = await self._store.pop_by_request_key(request_key)
        if not record:
            return False
        if (time.time() - record.issued_at) > max_age_s:
            return False
        # Online check: confirm proof_session exists in fido2-node's live session store.
        # A forged/random UUID will not be present and returns status != "ok".
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{self._base}/usr/validsession",
                    json={"session": record.proof_session, "rpId": self._rp_id},
                    timeout=5,
                )
            return resp.json().get("status") == "ok"
        except Exception:
            return False
