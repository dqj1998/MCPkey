"""Spike-0 / Phase-4 verifier for the MCPkey web demo.

Two paths — the module picks whichever is available:

  A) Playwright path (preferred): launch a headless Chromium with a virtual
     WebAuthn authenticator, open the demo at DEMO_URL, click Transfer Funds,
     let the browser complete the ceremony, and assert that
       (a) /api/webauthn/assert returned a proof_session, and
       (b) fido2-node /usr/validsession confirms that session is live.

  B) Fallback path: if `playwright` is not installed, hit fido2-node's
     /auth/challenge directly (urllib) and assert that a challenge + argsHash
     come back. This validates the fido2-node side without a browser.

Exit code:
    0 on PASS, non-zero on FAIL.

Environment:
    FIDO2_GATEWAY_URL   default http://localhost:3001
    DEMO_URL            default http://localhost:8000
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

FIDO2_URL = os.environ.get("FIDO2_GATEWAY_URL", "http://localhost:3001").rstrip("/")
DEMO_URL = os.environ.get("DEMO_URL", "http://localhost:8000").rstrip("/")


def _pass(msg: str) -> None:
    print(f"PASS: {msg}", flush=True)


def _fail(msg: str) -> None:
    print(f"FAIL: {msg}", flush=True)


# ── fallback: server-side probe (no browser required) ───────────────────

def fallback_probe() -> bool:
    """POST fido2-node /auth/challenge and assert challenge + argsHash."""
    payload = {
        "serviceId": "demo",
        "toolName": "transfer_funds",
        "arguments": {"amount": 500, "recipient": "Alice"},
    }
    req = urllib.request.Request(
        url=f"{FIDO2_URL}/auth/challenge",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        _fail(f"fido2 /auth/challenge unreachable at {FIDO2_URL}: {e}")
        return False
    except json.JSONDecodeError as e:
        _fail(f"fido2 /auth/challenge returned non-JSON: {e}")
        return False

    if not isinstance(body, dict) or body.get("status") != "ok":
        _fail(f"unexpected /auth/challenge body: {body}")
        return False
    if not body.get("challenge") or not body.get("argsHash"):
        _fail(f"missing challenge/argsHash: {body}")
        return False
    _pass(
        f"/auth/challenge returned challenge={str(body['challenge'])[:16]}... "
        f"argsHash={str(body['argsHash'])[:16]}..."
    )
    return True


# ── playwright: real end-to-end ceremony ────────────────────────────────

def playwright_probe() -> bool:
    """Drive a Chromium virtual authenticator through the demo UI."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        _fail(f"playwright import failed unexpectedly: {e}")
        return False

    proof_session: dict[str, str | None] = {"value": None}

    def _on_response(r):
        try:
            if r.url.endswith("/api/webauthn/assert") and r.ok:
                body = r.json()
                if isinstance(body, dict) and body.get("proof_session"):
                    proof_session["value"] = body["proof_session"]
        except Exception:
            pass  # non-JSON or race — polling loop handles it

    # sync_playwright() returns a context-manager wrapper. Use start/stop so
    # any early failure (missing chromium binary, driver bootstrap) still
    # lets us shut down cleanly and print a single FAIL line.
    manager = sync_playwright()
    try:
        pw = manager.start()
    except Exception as e:
        _fail(f"playwright driver failed to start: {e}")
        return False

    try:
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as e:
            _fail(
                f"chromium launch failed: {type(e).__name__}. "
                f"Run `python3 -m playwright install chromium` and retry."
            )
            return False

        try:
            context = browser.new_context()
            page = context.new_page()

            # Attach a virtual WebAuthn authenticator via CDP before we
            # navigate so the site sees it from first paint.
            cdp = context.new_cdp_session(page)
            cdp.send("WebAuthn.enable", {"enableUI": False})
            cdp.send(
                "WebAuthn.addVirtualAuthenticator",
                {
                    "options": {
                        "protocol": "ctap2",
                        "transport": "internal",
                        "hasResidentKey": True,
                        "hasUserVerification": True,
                        "isUserVerified": True,
                        "automaticPresenceSimulation": True,
                    }
                },
            )

            page.on("response", _on_response)
            page.goto(DEMO_URL, wait_until="domcontentloaded", timeout=15_000)
            page.click("#btn-transfer")

            deadline = time.time() + 30
            while time.time() < deadline and not proof_session["value"]:
                page.wait_for_timeout(500)

            if not proof_session["value"]:
                _fail(
                    "no proof_session captured within 30s — likely the "
                    "virtual authenticator has no registered credential "
                    "for rpId=localhost. Register a credential first, "
                    "or run the fallback probe."
                )
                return False

            ps = proof_session["value"]
            _pass(f"proof_session obtained: {ps[:16]}...")
        finally:
            try:
                browser.close()
            except Exception:
                pass
    finally:
        try:
            manager.__exit__(None, None, None)
        except Exception:
            pass

    # Independent /usr/validsession probe → confirms the session is live
    # in fido2-node's in-memory store (not a random UUID).
    req = urllib.request.Request(
        url=f"{FIDO2_URL}/usr/validsession",
        data=json.dumps({"session": ps, "rpId": "localhost"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        _fail(f"/usr/validsession unreachable at {FIDO2_URL}: {e}")
        return False
    if not isinstance(body, dict) or body.get("status") != "ok":
        _fail(f"/usr/validsession did not confirm session: {body}")
        return False
    _pass("/usr/validsession confirms live proof_session")
    return True


# ── driver ──────────────────────────────────────────────────────────────

def main() -> int:
    try:
        import playwright  # noqa: F401  (probe availability only)
    except ImportError:
        print("playwright not installed → running fallback server-side probe.",
              flush=True)
        return 0 if fallback_probe() else 1

    print("playwright detected → running end-to-end browser probe.", flush=True)
    return 0 if playwright_probe() else 1


if __name__ == "__main__":
    sys.exit(main())
