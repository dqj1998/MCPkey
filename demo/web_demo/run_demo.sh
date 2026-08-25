#!/usr/bin/env bash
# MCPkey Web Demo — one-shot launcher for fido2-node (mem) + web bridge.
#
# Starts BOTH processes with the CORRECT environment. The critical detail:
#   FIDO_ORIGIN must equal the demo origin (http://localhost:8000), otherwise
#   fido2-node's /auth/verify-assertion rejects the assertion on origin mismatch.
#
# Usage:
#   ./run_demo.sh                      # defaults: demo :8000, fido2 :3001
#   FIDO_PORT=3100 ./run_demo.sh       # override ports
#   FIDO2_DIR=/path/to/fido2-node ./run_demo.sh
#
# Ctrl-C stops both processes.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"          # .../MCPkey
PRJ_PARENT="$(cd "$REPO_ROOT/.." && pwd)"             # .../MCPkeyPrj
FIDO2_DIR="${FIDO2_DIR:-$PRJ_PARENT/fido2-node}"

PORT="${PORT:-8000}"
FIDO_PORT="${FIDO_PORT:-3001}"
FIDO_ORIGIN="${FIDO_ORIGIN:-http://localhost:$PORT}"

if [ ! -d "$FIDO2_DIR" ]; then
  echo "fido2-node not found at: $FIDO2_DIR" >&2
  echo "Set FIDO2_DIR to its location." >&2
  exit 1
fi

cleanup() {
  echo ""
  echo "Shutting down MCPkey demo…"
  pkill -f "fido2-node/main.js" 2>/dev/null || true
  pkill -f "demo.web_demo.server" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Always restart fido2-node from a clean in-memory store, so a stale
# demo_user credential can't trigger CTAP2_ERR_CREDENTIAL_EXCLUDED on
# re-registration. (mem storage lives in the process, so a fresh start = empty.)
echo "==> Stopping any existing fido2-node / bridge (clean restart)…"
pkill -f "fido2-node/main.js" 2>/dev/null || true
pkill -f "demo.web_demo.server" 2>/dev/null || true
lsof -tiTCP:"$FIDO_PORT" -sTCP:LISTEN 2>/dev/null | xargs -r kill -9 2>/dev/null || true
lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null | xargs -r kill -9 2>/dev/null || true
sleep 1

echo "==> Starting fido2-node (mem) on :$FIDO_PORT  [FIDO_ORIGIN=$FIDO_ORIGIN]"
( cd "$FIDO2_DIR" && SSLKEY= SSLCRT= PORT="$FIDO_PORT" STORAGE_TYPE=mem EXT_FEATURES=1 FIDO_ORIGIN="$FIDO_ORIGIN" DEFAULT_FIDO_RPID=localhost node main.js > /tmp/fido2.log 2>&1 ) &

echo "==> Waiting for fido2-node…"
for _ in $(seq 1 40); do
  if curl -s -o /dev/null -w '%{http_code}' "http://localhost:$FIDO_PORT/isworking" 2>/dev/null | grep -q 200; then
    echo "    fido2-node up."
    break
  fi
  sleep 0.5
done

echo "==> Starting MCPkey web demo bridge on :$PORT"
( cd "$REPO_ROOT" && PORT="$PORT" FIDO2_GATEWAY_URL="http://localhost:$FIDO_PORT" python3 -m demo.web_demo.server > /tmp/bridge.log 2>&1 ) &

echo "==> Waiting for bridge…"
for _ in $(seq 1 40); do
  if curl -s -o /dev/null -w '%{http_code}' "http://localhost:$PORT/" 2>/dev/null | grep -q 200; then
    echo "    bridge up."
    break
  fi
  sleep 0.5
done

echo ""
echo "============================================================"
echo "  MCPkey Web Demo is LIVE"
echo "  Demo UI      : http://localhost:$PORT"
echo "============================================================"
echo "  First use: in the Demo UI, click '注册 Passkey' to register"
echo "  a hardware key (attestation:none — works offline / in sandbox)."
echo "  Then pick a scenario and click 'Transfer Funds \$500 → Alice'."
echo ""
echo "  Fallback: fido2.html at http://localhost:$FIDO_PORT/fido2.html"
echo "  (uses default attestation; needs FIDO Metadata Service access)."
echo ""
echo "  Logs: /tmp/fido2.log  and  /tmp/bridge.log   (Ctrl-C to stop)"
echo ""

# Stay in foreground so Ctrl-C triggers the cleanup trap.
wait
