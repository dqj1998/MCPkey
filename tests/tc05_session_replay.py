"""
TC-05 — Session Replay Defense
Contract: a proof_session can only be consumed once. A second verify_proof_session
call with the same requestKey must return False (pop already removed the record).
Also: a session bound > max_age_s seconds ago must be rejected.
Also (Phase 1): a random UUID that was never issued by fido2-node is rejected by the
online /usr/validsession check even if it arrives within the TTL window.
"""
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcpkey_core.gateway import Fido2Gateway
from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore

# Shared mock factory: simulates fido2-node /usr/validsession returning "ok"
def _mock_http_ok():
    resp = MagicMock()
    resp.json.return_value = {"status": "ok"}
    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=cm)
    cm.__aexit__ = AsyncMock(return_value=False)
    cm.post = AsyncMock(return_value=resp)
    return cm

def _mock_http_fail():
    resp = MagicMock()
    resp.json.return_value = {"status": "fail"}
    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=cm)
    cm.__aexit__ = AsyncMock(return_value=False)
    cm.post = AsyncMock(return_value=resp)
    return cm


@pytest.mark.asyncio
async def test_replay_blocked_by_pop():
    """Second verify call with same requestKey returns False (record already consumed)."""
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

    # First verify: store pop succeeds, online check passes
    with patch("mcpkey_core.gateway.httpx.AsyncClient", return_value=_mock_http_ok()):
        first = await gateway.verify_proof_session("rk-replay", max_age_s=60)
    assert first is True, "First verify should succeed"

    # Second verify: store is empty — returns False without reaching online check
    second = await gateway.verify_proof_session("rk-replay", max_age_s=60)
    assert second is False, "TC-05 FAIL: replay was not blocked"
    print("TC-05 PASS: second verify_proof_session call correctly blocked.")


@pytest.mark.asyncio
async def test_ttl_expired_blocked():
    """Session bound 90 seconds ago is rejected by max_age_s=60 before online check."""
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

    # TTL check fires before online check — no HTTP call expected
    result = await gateway.verify_proof_session("rk-ttl", max_age_s=60)
    assert result is False, "TC-05 FAIL: expired session was not blocked"
    print("TC-05 PASS: expired session correctly blocked by TTL check.")


@pytest.mark.asyncio
async def test_random_uuid_rejected_by_online_check():
    """A random UUID proof_session passes TTL and store checks but fails online validation.

    This verifies that an attacker who somehow bypasses ReconcileStore (e.g. by directly
    forging a requestKey / proof_session pair) cannot succeed because the online
    /usr/validsession call will reject any UUID that was not issued by a real WebAuthn
    ceremony on fido2-node.
    """
    store = InMemoryReconcileStore()
    gateway = Fido2Gateway(
        base_url="http://localhost:3001",
        rp_id="localhost",
        username="poc_user",
        store=store,
    )

    fake_uuid = "00000000-dead-beef-cafe-000000000000"
    await gateway.bind_proof_session(
        request_key="rk-fake",
        proof_session=fake_uuid,
        args_hash="hash-fake",
        issued_at=time.time(),
    )

    # Online check returns "fail" — simulating fido2-node rejecting an unknown session UUID
    with patch("mcpkey_core.gateway.httpx.AsyncClient", return_value=_mock_http_fail()):
        result = await gateway.verify_proof_session("rk-fake", max_age_s=60)

    assert result is False, (
        "TC-05 FAIL: random UUID proof_session was not blocked by online /usr/validsession check"
    )
    print("TC-05 PASS: random UUID correctly rejected by online /usr/validsession check.")


if __name__ == "__main__":
    asyncio.run(test_replay_blocked_by_pop())
    asyncio.run(test_ttl_expired_blocked())
    asyncio.run(test_random_uuid_rejected_by_online_check())
    print("TC-05 all checks passed.")
