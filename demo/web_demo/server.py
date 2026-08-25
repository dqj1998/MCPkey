"""MCPkey Web Demo bridge — stdlib-only HTTP bridge for the browser UI.

This module is the "server side" of demo/web_demo. It:

  1. Serves the single-page demo (index.html + app.js + style.css) on PORT.
  2. Wraps the EXISTING mcpkey_gateway.McpKeyGateway with a JSON facade so
     the browser can drive the two-round FIDO2 intercept.
  3. Forwards WebAuthn assertions to a running fido2-node instance at
     FIDO2_GATEWAY_URL (default http://localhost:3001).
  4. Exposes an offline replay-protection demo that reuses only mcpkey_core
     — no fido2-node call needed.

Only Python standard library is used: http.server + urllib.request. Zero
new dependencies. Nothing under mcpkey_core/ or mcpkey_gateway/ is modified.

Usage:
    python3 -m demo.web_demo.server                    # serve on :8000
    python3 -m demo.web_demo.server --offline-replay   # CLI replay demo
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mcp.types import Tool, ToolAnnotations

from mcpkey_core.gateway import Fido2Gateway
from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore
from mcpkey_gateway import GatewayConfig, McpKeyGateway

# ── configuration ────────────────────────────────────────────────────────

PORT = int(os.environ.get("PORT", "8000"))
FIDO2_URL = os.environ.get("FIDO2_GATEWAY_URL", "http://localhost:3001").rstrip("/")
STATIC_DIR = Path(__file__).parent / "static"

# Explicit whitelist of static paths → (relative filename, content-type).
# Any path not in this map returns 404, which also prevents traversal.
_STATIC_ROUTES: dict[str, tuple[str, str]] = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}

# One process-wide gateway instance so pending challenge tickets survive
# across HTTP requests (Round 1 must be reachable from Round 2).
gateway = McpKeyGateway(GatewayConfig())

# Credential id reported by the browser after a successful registration. Used to
# scope the assertion challenge to exactly this credential so the OS passkey
# picker never lists the legacy "demo_user" entries (auto-select instead).
REGISTERED_CRED_ID = {"id": None}


# ── helpers: mcpkey glue ─────────────────────────────────────────────────

def _build_tool(name: str) -> Tool:
    """Construct the demo Tool with destructiveHint=True → high-risk path."""
    return Tool(
        name=name,
        description="Demo tool",
        inputSchema={
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "recipient": {"type": "string"},
            },
            "required": ["amount", "recipient"],
        },
        annotations=ToolAnnotations(destructiveHint=True),
    )


async def _run_intercept(tool_name: str, args: dict, proof: dict | None):
    tool_obj = _build_tool(tool_name)
    # intercept() mutates its arguments dict (pops _mcpkey_proof) → always
    # pass a fresh copy so the caller's payload is not clobbered.
    payload = dict(args)
    if proof is not None:
        payload["_mcpkey_proof"] = proof
    return await gateway.intercept(tool_obj, payload)


async def _run_offline_replay() -> tuple[bool, bool, str]:
    """Reproduce demo.standalone_demo::demo_replay without fido2-node.

    Returns (legitimate, replay, proof_session):
        legitimate — True if the first pop returned the bound record.
        replay     — True if the second pop returned None (replay blocked).
        proof_session — The generated proof_session string.
    """
    gw = Fido2Gateway(
        base_url=FIDO2_URL,       # not called on the offline path
        rp_id="localhost",
        username="poc_user",
        store=InMemoryReconcileStore(),
    )
    proof_session = "ps_" + uuid.uuid4().hex[:16]
    await gw.bind_proof_session(
        request_key="replay-rk",
        proof_session=proof_session,
        args_hash="hash-abc",
        issued_at=time.time(),
    )
    rec1 = await gw._store.pop_by_request_key("replay-rk")
    rec2 = await gw._store.pop_by_request_key("replay-rk")
    return (rec1 is not None), (rec2 is None), proof_session


# ── HTTP handler ─────────────────────────────────────────────────────────

class DemoHandler(BaseHTTPRequestHandler):
    server_version = "MCPkeyWebDemo/1.0"

    # Quieter logs; still visible on stderr for debugging.
    def log_message(self, fmt, *args):  # noqa: D401 (stdlib override)
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    # ── response helpers ─────────────────────────────────────────────
    def _send_json(self, code: int, body) -> None:
        payload = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _send_bytes(self, code: int, ctype: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"invalid JSON body: {e}") from e
        return data if isinstance(data, dict) else {}

    # ── GET: static files ────────────────────────────────────────────
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        route = _STATIC_ROUTES.get(path)
        if not route:
            self._send_bytes(404, "text/plain; charset=utf-8", b"not found")
            return
        filename, ctype = route
        target = STATIC_DIR / filename
        try:
            data = target.read_bytes()
        except FileNotFoundError:
            self._send_bytes(404, "text/plain; charset=utf-8", b"not found")
            return
        self._send_bytes(200, ctype, data)

    # ── POST: JSON API ───────────────────────────────────────────────
    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            if path == "/api/intercept":
                self._h_intercept()
            elif path == "/api/webauthn/assert":
                self._h_webauthn_assert()
            elif path == "/api/register/options":
                self._h_register_options()
            elif path == "/api/register/result":
                self._h_register_result()
            elif path == "/api/register/credid":
                self._h_register_credid()
            elif path == "/api/offline-replay":
                self._h_offline_replay()
            else:
                self._send_json(404, {"error": "not found"})
        except Exception as e:  # last-resort safety net
            self._send_json(500, {"error": f"{type(e).__name__}: {e}"})

    # ---- /api/intercept ----------------------------------------------
    def _h_intercept(self):
        body = self._read_json()
        tool_name = body.get("tool")
        args = body.get("args") or {}
        proof = body.get("proof")  # None → Round 1; dict → Round 2
        if not tool_name:
            self._send_json(400, {"error": "missing 'tool'"})
            return
        if not isinstance(args, dict):
            self._send_json(400, {"error": "'args' must be an object"})
            return

        result = asyncio.run(_run_intercept(tool_name, args, proof))

        if proof is None:
            # Round 1: gateway returned the challenge dict verbatim.
            if isinstance(result, dict):
                # Scope the assertion to the single registered credential so the
                # OS never shows a picker of legacy "demo_user" passkeys.
                cred_id = REGISTERED_CRED_ID["id"]
                if cred_id:
                    result["allowCredentials"] = [{
                        "type": "public-key",
                        "id": cred_id,
                        "transports": ["internal", "hybrid", "usb", "nfc", "ble"],
                    }]
                self._send_json(200, result)
            else:
                # Tool was classified low-risk → intercept returned None.
                self._send_json(200, {
                    "mcpkey_status": "not_required",
                    "hint": "Tool is not high-risk; no challenge issued.",
                })
            return

        # Round 2: None → verified; dict → error.
        if result is None:
            self._send_json(200, {"verified": True})
            return
        err = result.get("error") if isinstance(result, dict) else None
        self._send_json(200, {"verified": False, "error": err or str(result)})

    # ---- /api/register/credid ----------------------------------------
    def _h_register_credid(self):
        body = self._read_json()
        cred_id = body.get("credId")
        if not isinstance(cred_id, str) or not cred_id:
            self._send_json(400, {"error": "missing 'credId'"})
            return
        REGISTERED_CRED_ID["id"] = cred_id
        self._send_json(200, {"ok": True})

    # ---- /api/webauthn/assert ----------------------------------------
    def _h_webauthn_assert(self):
        body = self._read_json()
        # fido2-node's /auth/verify-assertion reads the WebAuthn assertion
        # fields at the TOP LEVEL (id/rawId/type/response), not nested under
        # "assertion". The browser sends them nested, so flatten here.
        assertion = body.get("assertion") or {}
        forward = {
            "id": assertion.get("id"),
            "rawId": assertion.get("rawId"),
            "type": assertion.get("type"),
            "response": assertion.get("response"),
            "origin": body.get("origin"),
            "argsHash": body.get("argsHash"),
        }
        req = urllib.request.Request(
            url=f"{FIDO2_URL}/auth/verify-assertion",
            data=json.dumps(forward).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        raw = b""
        status = 502
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
                status = resp.getcode()
        except urllib.error.HTTPError as e:
            raw = e.read() or b""
            status = e.code
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            self._send_json(502, {"error": f"fido2 upstream unreachable: {e}"})
            return

        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            self._send_json(502, {"error": f"non-json fido2 response: "
                                            f"{raw[:200].decode('utf-8', 'replace')}"})
            return

        if isinstance(data, dict) and data.get("status") == "ok" and data.get("proof_session"):
            self._send_json(200, {"proof_session": data["proof_session"]})
            return

        # Non-ok upstream response: surface the raw text.
        try:
            text = raw.decode("utf-8", "replace")
        except Exception:
            text = str(raw)
        self._send_json(200 if status < 500 else 502, {"error": text})

    # ---- /api/register/* (proxy to fido2-node, attestation:none) -----
    def _fido2_post(self, fido_path, body_dict):
        # Pass-through JSON POST to fido2-node; returns (data_dict, status).
        # Server-to-server: no Referer, so fido2-node treats origin as
        # FIDO_ORIGIN (http://localhost:8000), matching the demo page origin.
        req = urllib.request.Request(
            url=f"{FIDO2_URL}{fido_path}",
            data=json.dumps(body_dict).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
                status = resp.getcode()
        except urllib.error.HTTPError as e:
            raw = e.read() or b""
            status = e.code
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            return ({"error": f"fido2 upstream unreachable: {e}"}, 502)
        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return ({"error": f"non-json fido2 response: {raw[:200].decode('utf-8', 'replace')}"}, 502)
        return (data, status)

    def _h_register_options(self):
        body = self._read_json()
        data, status = self._fido2_post("/attestation/options", body)
        self._send_json(200 if status < 500 else status, data)

    def _h_register_result(self):
        body = self._read_json()
        data, status = self._fido2_post("/attestation/result", body)
        self._send_json(200 if status < 500 else status, data)

    # ---- /api/offline-replay -----------------------------------------
    def _h_offline_replay(self):
        legitimate, replay, proof_session = asyncio.run(_run_offline_replay())
        self._send_json(200, {"legitimate": legitimate, "replay": replay, "proof_session": proof_session})


# ── entry points ─────────────────────────────────────────────────────────

def run_server() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), DemoHandler)
    print(f"[web_demo] listening on http://localhost:{PORT}  "
          f"(fido2 → {FIDO2_URL})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def cli_offline_replay() -> None:
    legitimate, replay, proof_session = asyncio.run(_run_offline_replay())
    print(f"legitimate={legitimate}")
    print(f"replay={replay}")
    print(f"proof_session={proof_session}")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if "--offline-replay" in args:
        cli_offline_replay()
        return 0
    run_server()
    return 0


if __name__ == "__main__":
    sys.exit(main())
