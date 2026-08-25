"""End-to-end verifier for the MCPkey web demo.

Self-contained: boots fido2-node (mem mode) + the web bridge, registers a
real Passkey through fido2-node's own fido2.html UI (virtual authenticator),
then drives all four demo scenarios through the real browser UI and asserts
the expected outcomes.

This is the rigorous "verified by execution" check for the happy path
(normal flow -> verified:true) plus the three negative scenarios.

Usage:
    python3 demo/web_demo/e2e_verify.py
Exit code 0 = all scenarios passed, non-zero = at least one failed.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # .../MCPkey
FIDO_DIR = os.path.join(os.path.dirname(REPO_ROOT), "fido2-node")  # .../MCPkeyPrj/fido2-node
FIDO_PORT = 3001
DEMO_PORT = 8000
FIDO_ORIGIN = f"http://localhost:{DEMO_PORT}"

_started: list[subprocess.Popen] = []


def _wait_get(url: str, timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.4)
    return False


def start_servers():
    # kill stragglers from a previous run (by listening port, since the
    # node cmdline is just "node main.js" and pattern matches are unreliable)
    os.system("lsof -tiTCP:%d -sTCP:LISTEN 2>/dev/null | xargs -r kill -9" % FIDO_PORT)
    os.system("lsof -tiTCP:%d -sTCP:LISTEN 2>/dev/null | xargs -r kill -9" % DEMO_PORT)
    time.sleep(1)

    fido = subprocess.Popen(
        [
            "node", "main.js",
        ],
        cwd=FIDO_DIR,
        env={
            **os.environ,
            "SSLKEY": "", "SSLCRT": "",
            "PORT": str(FIDO_PORT),
            "STORAGE_TYPE": "mem",
            "EXT_FEATURES": "1",
            "FIDO_ORIGIN": FIDO_ORIGIN,
            "DEFAULT_FIDO_RPID": "localhost",
        },
        stdout=open("/tmp/fido2_e2e.log", "w"),
        stderr=subprocess.STDOUT,
    )
    bridge = subprocess.Popen(
        [sys.executable, "-m", "demo.web_demo.server"],
        cwd=REPO_ROOT,
        env={
            **os.environ,
            "PORT": str(DEMO_PORT),
            "FIDO2_GATEWAY_URL": f"http://localhost:{FIDO_PORT}",
        },
        stdout=open("/tmp/bridge_e2e.log", "w"),
        stderr=subprocess.STDOUT,
    )
    _started.extend([fido, bridge])

    if not _wait_get(f"http://localhost:{FIDO_PORT}/isworking", 30):
        raise RuntimeError("fido2-node did not come up; see /tmp/fido2_e2e.log")
    if not _wait_get(f"http://localhost:{DEMO_PORT}/", 30):
        raise RuntimeError("bridge did not come up; see /tmp/bridge_e2e.log")
    print("  servers up (fido2 :%d, bridge :%d)" % (FIDO_PORT, DEMO_PORT))


def stop_servers():
    for p in _started:
        try:
            p.terminate()
        except Exception:
            pass
    os.system("pkill -f 'fido2-node/main.js' 2>/dev/null; pkill -f 'demo.web_demo.server' 2>/dev/null")
    _started.clear()


def main() -> int:
    from playwright.sync_api import sync_playwright

    start_servers()
    failures: list[str] = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context()
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            cdp.send("WebAuthn.enable", {"enableUI": False})
            cdp.send("WebAuthn.addVirtualAuthenticator", {
                "options": {
                    "protocol": "ctap2",
                    "transport": "internal",
                    "hasResidentKey": True,
                    "hasUserVerification": True,
                    "isUserVerified": True,
                    "automaticPresenceSimulation": True,
                }
            })

            dialogs: list[str] = []
            page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
            page.on("pageerror", lambda e: print("  [pageerror]", e))
            page.on("console", lambda m: print("  [console]", m.type, m.text) if m.type in ("error", "warning") else None)

            # ---- register a real Passkey via the demo's own UI button ----
            # Exercises the bridge proxy (/api/register/options, /api/register/result)
            # which forwards to fido2-node with attestation:'none' (avoids the FIDO
            # Metadata Service 429 in sandboxed environments). The credential is
            # created discoverable (requireResidentKey:true) for rpId 'localhost',
            # so the demo's discovery assertion can find it.
            print("[register] via demo UI button #btn-register (bridge -> fido2-node)")
            page.goto(f"http://localhost:{DEMO_PORT}/", wait_until="domcontentloaded")
            page.click("#btn-register")
            try:
                page.wait_for_function(
                    "document.getElementById('register-status') && "
                    "document.getElementById('register-status').textContent.includes('已注册')",
                    timeout=30000,
                )
                print("  registration: OK")
            except Exception as e:
                status = page.text_content("#register-status") or ""
                failures.append(f"registration failed (status='{status}'): {e}")

            # ---- language toggle must actually switch rendered text ----
            print("[i18n] switch EN / 日本語 / 中")
            page.click('[data-lang="en"]')
            en_banner = page.text_content(".in-band-banner") or ""
            page.click('[data-lang="ja"]')
            ja_banner = page.text_content(".in-band-banner") or ""
            page.click('[data-lang="zh"]')
            zh_banner = page.text_content(".in-band-banner") or ""
            if ("Signed in" in en_banner) and ("ログイン中" in ja_banner) and ("已登录" in zh_banner):
                print("  i18n: PASS (toggle switches language)")
            else:
                failures.append(f"i18n: en='{en_banner}' ja='{ja_banner}' zh='{zh_banner}'")

            # ---- scenario 1: normal (happy path -> verified:true) ----
            print("[scenario] normal")
            page.goto(f"http://localhost:{DEMO_PORT}/", wait_until="domcontentloaded")
            page.click("#btn-normal")
            page.click("#btn-transfer")
            try:
                page.wait_for_selector("#result-area:not(.hidden)", timeout=30000)
            except Exception as e:
                failures.append(f"normal: result area never shown ({e})")
            txt = page.text_content("#result-text") or ""
            cls = page.get_attribute("#result-text", "class") or ""
            if "已转账" in txt and "success" in cls:
                print("  normal: PASS (verified:true)")
            else:
                failures.append(f"normal: expected success, got text='{txt}' class='{cls}'")

            # ---- scenario 2: tamper (real WebAuthn, argsHash mismatch) ----
            print("[scenario] tamper")
            page.click("#btn-tamper")
            page.click("#btn-transfer")
            try:
                page.wait_for_selector("#result-area:not(.hidden)", timeout=30000)
            except Exception as e:
                failures.append(f"tamper: result area never shown ({e})")
            txt = page.text_content("#result-text") or ""
            cls = page.get_attribute("#result-text", "class") or ""
            if "error" in cls and ("hash" in txt.lower() or "不匹配" in txt or "Missing" in txt or "failed" in txt.lower()):
                print("  tamper: PASS (rejected)")
            else:
                failures.append(f"tamper: expected rejection, got text='{txt}' class='{cls}'")
                
            try:
                page.wait_for_selector("#call-input-area:not(.hidden)", timeout=5000)
                call_txt = page.text_content("#call-input-area") or ""
                if "Attacker" not in call_txt or "500" not in call_txt:
                    failures.append(f"tamper: call input text missing expected content, got '{call_txt}'")
            except Exception as e:
                failures.append(f"tamper: call input area never shown ({e})")

            # ---- scenario 3: reject (simulated user cancel) ----
            print("[scenario] reject")
            page.click("#btn-reject")
            page.click("#btn-transfer")
            try:
                page.wait_for_selector("#result-area:not(.hidden)", timeout=30000)
            except Exception as e:
                failures.append(f"reject: result area never shown ({e})")
            txt = page.text_content("#result-text") or ""
            cls = page.get_attribute("#result-text", "class") or ""
            if "error" in cls:
                print("  reject: PASS (rejected)")
            else:
                failures.append(f"reject: expected rejection, got text='{txt}' class='{cls}'")

            # ---- scenario 4: replay (offline replay protection) ----
            print("[scenario] replay")
            page.click("#btn-replay")
            page.click("#btn-transfer")
            try:
                page.wait_for_selector("#replay-result-area:not(.hidden)", timeout=30000)
            except Exception as e:
                failures.append(f"replay: result area never shown ({e})")
            legit = page.text_content("#replay-legitimate") or ""
            blocked = page.text_content("#replay-blocked") or ""
            # Language-independent: assert the success (✅) icon on both items.
            if "✅" in legit and "❌" in blocked:
                print("  replay: PASS (legitimate consumed + replay blocked)")
            else:
                failures.append(f"replay: legit='{legit}' blocked='{blocked}'")
                
            try:
                page.wait_for_selector("#call-input-area:not(.hidden)", timeout=5000)
                call_txt = page.text_content("#call-input-area") or ""
                if "proof_session" not in call_txt:
                    failures.append(f"replay: call input text missing expected content, got '{call_txt}'")
            except Exception as e:
                failures.append(f"replay: call input area never shown ({e})")

            # ---- verify a server error localizes under EN and JA ----
            # Exercises the same SERVER_ERROR_MAP path used by all 4 gateway errors.
            print("[i18n-err] tamper error localized per language")
            page.click('[data-lang="en"]')
            page.click("#btn-tamper")
            page.click("#btn-transfer")
            page.wait_for_selector("#result-area:not(.hidden)", timeout=30000)
            en_err = page.text_content("#result-text") or ""
            page.click('[data-lang="ja"]')
            page.click("#btn-tamper")
            page.click("#btn-transfer")
            page.wait_for_selector("#result-area:not(.hidden)", timeout=30000)
            ja_err = page.text_content("#result-text") or ""
            if ("Args hash mismatch" in en_err) and ("引数ハッシュ不一致" in ja_err):
                print("  i18n-err: PASS (tamper error localized EN/JA)")
            else:
                failures.append(f"i18n-err: en='{en_err}' ja='{ja_err}'")
            page.click('[data-lang="zh"]')

            browser.close()
    finally:
        stop_servers()

    print()
    if failures:
        print("E2E RESULT: FAIL")
        for f in failures:
            print("  -", f)
        return 1
    print("E2E RESULT: PASS (all 4 scenarios verified by execution)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
