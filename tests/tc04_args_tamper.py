"""
TC-04(A) — Parameter Tampering Defense
Contract: a client returning an argsHash different from the Round-1 ticket's hash
must be blocked before tool execution; a missing/expired ticket must also be blocked.
"""
import asyncio
import time
from unittest.mock import AsyncMock

import pytest
from mcp.types import Tool, ToolAnnotations

from mcpkey_core.gateway import ChallengeTicket, Fido2Gateway
from mcpkey_gateway import GatewayConfig, McpKeyGateway


def _make_tool(name: str, destructive: bool = True) -> Tool:
    """Build a real mcp.types.Tool, mirroring demo/mcp_server/server.py."""
    return Tool(
        name=name,
        description=f"{name} tool",
        inputSchema={"type": "object", "properties": {}},
        annotations=ToolAnnotations(destructiveHint=destructive),
    )


def _fresh_gateway() -> McpKeyGateway:
    """Instantiate McpKeyGateway with a fully-mocked Fido2Gateway (no network)."""
    gw = McpKeyGateway(GatewayConfig())
    gw._fido2 = AsyncMock(spec=Fido2Gateway)
    return gw


@pytest.mark.asyncio
async def test_tampered_args_hash_is_blocked():
    """Client sends argsHash for different args — gateway must return an error dict."""
    request_key = "rk-tamper"
    real_args_hash = "real_hash_abc"
    tampered_hash = "tampered_hash_xyz"

    gateway = _fresh_gateway()

    # Seed Round-1 pending ticket directly (avoids any network to fido2-node)
    gateway._pending[request_key] = ChallengeTicket(
        request_key=request_key,
        session_key="ch",
        challenge="ch",
        rp_id="localhost",
        allow_credentials=[],
        args_hash=real_args_hash,
        issued_at=time.time(),
    )

    tool = _make_tool("transfer_funds")
    args = {
        "amount": 9999,
        "recipient": "Attacker",
        "_mcpkey_proof": {
            "proof_session": "proof-uuid-1",
            "requestKey": request_key,
            "argsHash": tampered_hash,
        },
    }

    result = await gateway.intercept(tool, args)

    assert result is not None
    err = result.get("error", "").lower()
    assert "mismatch" in err or "tampering" in err

    # Ticket must be consumed even on hash mismatch (pop happens before compare)
    assert request_key not in gateway._pending

    # Block must occur BEFORE any FIDO2 network call (bind/verify)
    gateway._fido2.bind_proof_session.assert_not_awaited()
    gateway._fido2.verify_proof_session.assert_not_awaited()
    print("TC-04 PASS: tampered argsHash blocked.")


@pytest.mark.asyncio
async def test_missing_ticket_is_blocked():
    """No Round-1 ticket for the requestKey — must block (replay or orphan)."""
    gateway = _fresh_gateway()
    # Ensure ticket store is empty
    assert not gateway._pending

    tool = _make_tool("transfer_funds")
    args = {
        "amount": 500,
        "recipient": "Alice",
        "_mcpkey_proof": {
            "proof_session": "proof-uuid-2",
            "requestKey": "rk-unknown",
            "argsHash": "any_hash",
        },
    }

    result = await gateway.intercept(tool, args)

    assert result is not None
    err = result.get("error", "").lower()
    assert "ticket" in err or "expired" in err

    gateway._fido2.bind_proof_session.assert_not_awaited()
    gateway._fido2.verify_proof_session.assert_not_awaited()
    print("TC-04 PASS: missing ticket blocked.")


if __name__ == "__main__":
    asyncio.run(test_tampered_args_hash_is_blocked())
    asyncio.run(test_missing_ticket_is_blocked())
    print("TC-04 all checks passed.")
