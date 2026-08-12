"""
MCPkey unified demo entry point.

Thin CLI router around demo.standalone_demo functions, driven by McpKeyGateway.
No LLM, no ADK — the gateway performs the two-round FIDO2 intercept directly.

Scenarios that require fido2-node (http://localhost:3001):
  Normal flow (default) + attack demos --tamper-args, --reject

Fully offline (no fido2-node needed):
  --replay  (replay defense runs at the ReconcileStore.pop layer)

Usage:
    cd MCPkey
    python3 -m demo.run [--tamper-args | --replay | --reject]

    # Normal flow (requires fido2-node)
    python3 -m demo.run

    # Attack demos
    python3 -m demo.run --tamper-args   # Round 1 real challenge, Round 2 tampered argsHash blocked
    python3 -m demo.run --reject        # Round 1 real challenge, Round 2 user declines biometrics
    python3 -m demo.run --replay        # Replay defense (fully offline)
"""
import asyncio
import sys


async def main():
    from demo.standalone_demo import demo_normal, demo_tamper_args, demo_replay, demo_reject
    from mcpkey_gateway import GatewayConfig, McpKeyGateway
    from mcpkey_core.gateway import Fido2Gateway
    from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore

    args = sys.argv[1:]
    gw = McpKeyGateway(GatewayConfig())

    if "--tamper-args" in args:
        print("[MCPkey] Attack demo mode — parameter tampering (requires fido2-node, no LLM)")
        await demo_tamper_args(gw)
    elif "--replay" in args:
        print("[MCPkey] Attack demo mode — session replay (fully offline)")
        await demo_replay(Fido2Gateway("http://localhost:3001", "localhost", "poc_user", store=InMemoryReconcileStore()))
    elif "--reject" in args:
        print("[MCPkey] Attack demo mode — user rejection (requires fido2-node, no LLM)")
        await demo_reject(gw)
    else:
        print("[MCPkey] Normal flow demo — requires fido2-node at http://localhost:3001")
        await demo_normal(gw)


if __name__ == "__main__":
    asyncio.run(main())
