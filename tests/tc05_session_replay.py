"""
TC-05 — Session Replay Defense
Contract: a proof_session can only be consumed once. A second verify_proof_session
call with the same requestKey must return False (pop already removed the record).
Also: a session bound > max_age_s seconds ago must be rejected.
"""
import asyncio
import time

import pytest

from mcpkey_core.gateway import Fido2Gateway
from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore


@pytest.mark.asyncio
async def test_replay_blocked_by_pop():
    """Second verify call with same requestKey returns False (record consumed)."""
    store = InMemoryReconcileStore()
    gateway = Fido2Gateway(
        base_url="http://localhost:3001",
        rp_id="localhost",
        username="poc_user",
        store=store,
    )

    await gateway.bind_proof_session(
        request_key="rk-replay",
        proof_session="ps-replay",
        args_hash="hash-abc",
        issued_at=time.time(),
    )

    first = await gateway.verify_proof_session("rk-replay", max_age_s=60)
    assert first is True, "First verify should succeed"

    second = await gateway.verify_proof_session("rk-replay", max_age_s=60)
    assert second is False, "TC-05 FAIL: replay was not blocked"
    print("TC-05 PASS: second verify_proof_session call correctly blocked.")


@pytest.mark.asyncio
async def test_ttl_expired_blocked():
    """Session bound 90 seconds ago is rejected by max_age_s=60."""
    store = InMemoryReconcileStore()
    gateway = Fido2Gateway(
        base_url="http://localhost:3001",
        rp_id="localhost",
        username="poc_user",
        store=store,
    )

    old_issued_at = time.time() - 90  # 90s ago
    await gateway.bind_proof_session(
        request_key="rk-ttl",
        proof_session="ps-ttl",
        args_hash="hash-old",
        issued_at=old_issued_at,
    )

    result = await gateway.verify_proof_session("rk-ttl", max_age_s=60)
    assert result is False, "TC-05 FAIL: expired session was not blocked"
    print("TC-05 PASS: expired session correctly blocked by TTL check.")


if __name__ == "__main__":
    asyncio.run(test_replay_blocked_by_pop())
    asyncio.run(test_ttl_expired_blocked())
    print("TC-05 all checks passed.")
