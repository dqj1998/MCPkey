"""
MCPkey Standalone Demo — no LLM required; directly demonstrates the two-round gateway security mechanism.

Prerequisites: fido2-node running at http://localhost:3001 with poc_user already registered.

Usage:
    cd MCPkey
    python3 -m demo.standalone_demo                    # normal flow
    python3 -m demo.standalone_demo --tamper-args      # demonstrate parameter tampering defense
    python3 -m demo.standalone_demo --replay           # demonstrate session replay defense (fully offline)
    python3 -m demo.standalone_demo --reject           # demonstrate user rejection
"""
import asyncio
import sys

from mcp.types import Tool, ToolAnnotations

from mcpkey_core.gateway import Fido2Gateway
from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore
from mcpkey_gateway import GatewayConfig, McpKeyGateway

FIDO2_URL = "http://localhost:3001"
RP_ID = "localhost"
USERNAME = "poc_user"
TOOL_NAME = "transfer_funds"
TOOL_ARGS = {"amount": 500, "recipient": "Alice"}


def _make_tool(name: str, destructive: bool = True) -> Tool:
    return Tool(
        name=name,
        description="Demo tool",
        inputSchema={
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "recipient": {"type": "string"},
            },
        },
        annotations=ToolAnnotations(destructiveHint=destructive) if destructive else None,
    )


def _banner(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


async def demo_normal(gateway: McpKeyGateway):
    _banner("Normal flow: transfer_funds requires biometric verification")

    tool = _make_tool(TOOL_NAME)
    print(f"\n[Round 1] Triggering tool call: {TOOL_NAME}({TOOL_ARGS})")

    result1 = await gateway.intercept(tool, dict(TOOL_ARGS))
    if not result1 or result1.get("mcpkey_status") != "challenge_required":
        print(f"❌  UNEXPECTED — Round 1 did not return a challenge: {result1}")
        return

    print(f"[Round 1] Gateway returned: mcpkey_status={result1.get('mcpkey_status')}")
    print(f"[Round 1] challenge   = {str(result1.get('challenge', ''))[:40]}...")
    print(f"[Round 1] argsHash    = {result1.get('argsHash', '')[:20]}...")
    print(f"[Round 1] requestKey  = {result1.get('requestKey')}")

    print(f"\n[WebAuthn] Complete WebAuthn authentication in the browser (fingerprint / Face ID):")
    print(f"           open http://localhost:3001/fido2.html")
    proof_session = input("           Paste proof_session UUID: ").strip()

    retry_args = dict(TOOL_ARGS)
    retry_args["_mcpkey_proof"] = {
        "proof_session": proof_session,
        "requestKey": result1["requestKey"],
        "argsHash": result1["argsHash"],
    }
    result2 = await gateway.intercept(tool, retry_args)

    print(f"\n[Round 2] Verification result: {result2}")
    if result2 is None:
        print(f"✅  PASS — verification succeeded, tool executing")
        print(f"    → Transferred ${TOOL_ARGS['amount']} to {TOOL_ARGS['recipient']} (simulated)")
    else:
        print(f"❌  BLOCKED — {result2.get('error', result2)}")


async def demo_tamper_args(gateway: McpKeyGateway):
    _banner("Attack demo: parameter tampering defense (TC-04)  [requires fido2-node]")
    print("\nScenario: Round 1 obtains a real challenge; attacker replaces argsHash in Round 2")

    tool = _make_tool(TOOL_NAME)

    # Round 1: real challenge via gateway.intercept
    result1 = await gateway.intercept(tool, dict(TOOL_ARGS))
    if not result1 or result1.get("mcpkey_status") != "challenge_required":
        print(f"❌  UNEXPECTED — Round 1 did not return a challenge: {result1}")
        return

    print(f"[Round 1] Real challenge obtained")
    print(f"[Round 1] argsHash (correct) = {result1.get('argsHash', '')[:20]}...")

    # Round 2: attacker sends a tampered argsHash + tampered args
    tampered_hash = "deadbeef" * 8
    print(f"[Round 2] Attacker sends     = {tampered_hash[:20]}...")

    retry_args = {"amount": 9999, "recipient": "Attacker"}
    retry_args["_mcpkey_proof"] = {
        "proof_session": "fake-session-uuid",
        "requestKey": result1["requestKey"],
        "argsHash": tampered_hash,
    }
    result2 = await gateway.intercept(tool, retry_args)

    print(f"\n[Round 2] Result: {result2}")
    err = (result2 or {}).get("error", "").lower()
    if result2 and ("mismatch" in err or "tampering" in err):
        print("✅  PASS — parameter tampering blocked")
    else:
        print(f"❌  UNEXPECTED — {result2}")


async def demo_replay(gateway: Fido2Gateway):
    _banner("Attack demo: session replay defense (TC-05)  [fully offline]")
    print("\nScenario: attacker reuses a legitimate but already-consumed proof_session")
    print("Defense layer: InMemoryReconcileStore.pop_by_request_key() — single-use POP semantics\n")

    import time

    await gateway.bind_proof_session(
        request_key="replay-rk",
        proof_session="replay-ps",
        args_hash="hash-abc",
        issued_at=time.time(),
    )

    # Direct store pop — tests the offline replay-prevention layer without an online call
    rec1 = await gateway._store.pop_by_request_key("replay-rk")
    rec2 = await gateway._store.pop_by_request_key("replay-rk")

    print(f"  Legitimate call (1st pop): {'✅ proof_session found & consumed' if rec1 else '❌ not found'}")
    print(f"  Replay attempt  (2nd pop): {'❌ not blocked!' if rec2 else '✅ PASS — record already consumed, replay blocked'}")


async def demo_reject(gateway: McpKeyGateway):
    _banner("User rejection demo  [requires fido2-node]")
    print("\nScenario: Round 1 obtains a real challenge; user declines biometrics in Round 2")

    tool = _make_tool(TOOL_NAME)

    # Round 1: real challenge via gateway.intercept
    result1 = await gateway.intercept(tool, dict(TOOL_ARGS))
    if not result1 or result1.get("mcpkey_status") != "challenge_required":
        print(f"❌  UNEXPECTED — Round 1 did not return a challenge: {result1}")
        return

    print(f"[Round 1] Real challenge obtained, awaiting user response")

    # Round 2: user declines — retry carries no proof_session
    retry_args = dict(TOOL_ARGS)
    retry_args["_mcpkey_proof"] = {
        "requestKey": result1["requestKey"],
        "argsHash": result1["argsHash"],
    }
    result2 = await gateway.intercept(tool, retry_args)

    print(f"\n[Round 2] Result: {result2}")
    err = (result2 or {}).get("error", "").lower()
    if result2 and "missing proof_session" in err:
        print("✅  PASS — user rejected, operation cancelled")
    else:
        print(f"Result: {result2}")


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""

    if mode == "--replay":
        gw = Fido2Gateway(FIDO2_URL, RP_ID, USERNAME, store=InMemoryReconcileStore())
        await demo_replay(gw)
        return

    gw = McpKeyGateway(GatewayConfig())
    if mode == "--tamper-args":
        await demo_tamper_args(gw)
    elif mode == "--reject":
        await demo_reject(gw)
    else:
        await demo_normal(gw)


if __name__ == "__main__":
    asyncio.run(main())
