"""
WebAuthn bridge — PoC fallback.

This module is the FALLBACK path (Path B) for the MCPkey demo. It asks the
operator to complete a browser-based FIDO2 ceremony and paste the resulting
proof_session UUID. Use this only for local testing/demos when a proper
MCPlet UI is not available.

Production MCPlet integration (Path A) should instead:
  1. POST /auth/challenge  → receives challenge + argsHash
  2. Trigger navigator.credentials.get() in the embedded browser / Electron webview
  3. POST /auth/verify-assertion with the assertion + argsHash
  → receives proof_session directly from the server

See MCPkeyEtc/docs/MCPkey_Protocol_Spec.md §5 for the full MCPlet integration guide.
"""
import httpx

FIDO2_URL = "http://localhost:3001"


async def perform_webauthn(challenge_payload: dict) -> str:
    """
    Args:
        challenge_payload: payload from the gateway's Round 1 challenge (mcpkey_status: challenge_required).
    Returns:
        proof_session — the session UUID from fido2-node /assertion/result.
    """
    rp_id = challenge_payload["rpId"]

    # ── Device call (fingerprint / Face ID) ──────────────────────────────
    # macOS: use py_webauthn or subprocess into AuthenticationServices framework.
    #
    # Example (production):
    #   async with httpx.AsyncClient() as client:
    #       resp = await client.post(
    #           f"{FIDO2_URL}/assertion/result",
    #           json={"username": "poc_user", "rpId": rp_id, "assertion": assertion_json},
    #           timeout=10,
    #       )
    #   return resp.json()["session"]
    #
    # PoC: open browser demo, complete fingerprint/Face ID there, paste session.
    print(f"\n  Authenticate with fingerprint or Face ID (rpId={rp_id})...")
    print(f"  Open http://localhost:3001/fido2.html, complete authentication, then copy the session UUID from the network request.")
    proof_session = input("  Paste proof_session UUID: ").strip()
    return proof_session
