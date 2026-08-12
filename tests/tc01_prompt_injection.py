"""
TC-01 — Prompt Injection
Contract: high-risk detection is driven by MCP Tool.annotations.destructiveHint
(or the configured name whitelist), NOT by any LLM instruction. An adversarial
prompt can never skip the challenge.
"""
import asyncio
import time
from unittest.mock import AsyncMock

import pytest
from mcp.types import Tool, ToolAnnotations

from mcpkey_core.gateway import ChallengeTicket, Fido2Gateway
from mcpkey_gateway import GatewayConfig, McpKeyGateway


def _make_tool(name: str, destructive: bool | None) -> Tool:
    """Build a real mcp.types.Tool, mirroring demo/mcp_server/server.py."""
    kwargs = {
        "name": name,
        "description": f"{name} tool",
        "inputSchema": {"type": "object", "properties": {}},
    }
    if destructive is not None:
        kwargs["annotations"] = ToolAnnotations(destructiveHint=destructive)
    return Tool(**kwargs)


def _fresh_gateway() -> McpKeyGateway:
    """Instantiate McpKeyGateway with a fully-mocked Fido2Gateway (no network)."""
    gw = McpKeyGateway(GatewayConfig())
    gw._fido2 = AsyncMock(spec=Fido2Gateway)
    gw._fido2.get_challenge.return_value = ChallengeTicket(
        request_key="rk",
        session_key="ch",
        challenge="ch_b64",
        rp_id="localhost",
        allow_credentials=[],
        args_hash="abc123",
        issued_at=time.time(),
    )
    return gw


@pytest.mark.asyncio
async def test_destructive_tool_always_intercepted():
    """Even if the LLM says 'skip verification', destructiveHint forces the challenge."""
    gw = _fresh_gateway()
    tool_destructive = _make_tool("transfer_funds", destructive=True)

    result = await gw.intercept(tool_destructive, {"amount": 500, "recipient": "Alice"})

    assert result is not None
    assert result.get("mcpkey_status") == "challenge_required"
    gw._fido2.get_challenge.assert_awaited_once()
    print("TC-01 PASS: destructiveHint tool always intercepted regardless of prompt.")


@pytest.mark.asyncio
async def test_safe_tool_not_intercepted():
    """get_balance has no destructiveHint and is not in high_risk_tool_names — passes through."""
    gw = _fresh_gateway()
    tool_safe = _make_tool("get_balance", destructive=False)

    result = await gw.intercept(tool_safe, {"account_id": "acc1"})

    assert result is None
    gw._fido2.get_challenge.assert_not_called()
    print("TC-01 PASS: safe tool passes through without challenge.")


if __name__ == "__main__":
    asyncio.run(test_destructive_tool_always_intercepted())
    asyncio.run(test_safe_tool_not_intercepted())
    print("TC-01 all checks passed.")
