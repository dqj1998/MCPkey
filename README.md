# MCPkey

MCPkey is the out-of-band, hardware-isolated zero-trust defense line for the Model Context Protocol. It gives humans a physical veto over every high-risk AI operation.

The gateway intercepts every high-risk MCP tool call before execution. Users must authenticate with a FIDO2 hardware key, such as a fingerprint or Face ID, before the operation proceeds. The response is bound to the exact parameters of the original call. This ensures that tampered arguments or replayed sessions are rejected automatically.

---

## Architecture

```
Any MCP client (Claude / LangChain / custom runner)
    |   StdioServerParameters(command="python", args=["-m", "mcpkey_gateway", "--cmd", ...])
    v
mcpkey_gateway  (stdio proxy = McpKeyGateway + Fido2Gateway + ReconcileStore)
    |   Round 1: POST /assertion/options  ---> fido2-node
    |   Round 2: verify proof_session        <--- browser /assertion/result
    v
Upstream MCP Server (demo/mcp_server/server.py)
    transfer_funds  [destructiveHint=True]
    get_balance
```

Two-round interception protocol:

- **Round 1** — The gateway intercepts a high-risk tool call. It fetches a FIDO2 challenge from fido2-node and returns a `mcpkey_status: challenge_required` payload to the client. This payload includes a `requestKey`, `challenge`, and `argsHash`. The tool is not executed at this stage.
- **Round 2** — The client completes the WebAuthn assertion in a browser and retries the tool call. It includes a `_mcpkey_proof` object containing the `proof_session`, `requestKey`, and `argsHash`. The gateway verifies the session TTL, ensures one-time consumption to prevent replay attacks, and checks that the `argsHash` matches the original call to prevent parameter tampering. If all checks pass, the gateway forwards the call to the upstream MCP server.

---

## Repository Layout

```
MCPkey/
├── mcpkey_core/                 # Framework-agnostic core (httpx + stdlib only)
│   ├── gateway.py               # Fido2Gateway (challenge + proof_session verification)
│   ├── reconcile_store.py       # ReconcileRecord + ReconcileStore protocol
│   ├── reconcile_store_memory.py
│   └── reconcile_store_redis.py
├── mcpkey_gateway/              # Gateway adapter — transport-agnostic stdio proxy
│   ├── gateway.py               # McpKeyGateway (two-round intercept)
│   ├── proxy.py                 # stdio proxy: exposes upstream tools behind the gateway
│   ├── config.py                # GatewayConfig
│   └── __main__.py              # python -m mcpkey_gateway --cmd <upstream> [-- args]
├── demo/
│   ├── run.py                   # Demo entry point (runs standalone_demo scenarios)
│   ├── standalone_demo.py       # Direct gateway demos (no LLM required)
│   ├── mcp_server/server.py     # Upstream demo MCP server with destructiveHint tools
│   └── client/webauthn_bridge.py# WebAuthn bridge (fingerprint / Face ID)
└── tests/
    ├── tc01_prompt_injection.py
    ├── tc03_audit_log.py
    ├── tc04_args_tamper.py
    └── tc05_session_replay.py
```

---

## Prerequisites

**Python dependencies**

```bash
pip3 install -e ./MCPkey httpx mcp pytest pytest-asyncio
```

**fido2-node** (required for all demos except `--replay`)

Install node dependencies, then start the server and register a test user:

```bash
cd fido2-node
npm install
node start-mem.js
```

`start-mem.js` forces in-memory storage and plain HTTP on port 3001. It requires no MySQL or TLS certificates. The project's `.env` file configures a production HTTPS setup, but `start-mem.js` overrides those settings. Registered users are lost when the server restarts.

Open **`http://localhost:3001/fido2.html`** in a browser to register a test user:

- Use the root path `/fido2.html` directly.
- Set **rpId** to `localhost`.
- Set **User name** to `poc_user` and click **Reg FIDO2**. Authenticate with Touch ID or Face ID.
- Re-register the user after each restart of `node start-mem.js`.

> **Note:** `fido2.html` originally had `fidoServerURL` hardcoded to `https://local.example.com`. This has been changed to a relative URL (`''`) so it always talks to whatever host serves the page. If you see `Failed to fetch` on `/attestation/options`, check this variable at the top of `views/fido2.html`.

---

## Demos

Run all demos from the `MCPkey/` directory:

```bash
cd MCPkey
python3 -m demo.run [--tamper-args | --replay | --reject]
```

### Normal flow

This demo requires fido2-node. It exercises the full two-round interception protocol.

```bash
python3 -m demo.run
```

1. The gateway fetches a FIDO2 challenge from fido2-node.
2. Open `http://localhost:3001/fido2.html`, enter rpId `localhost` and username `poc_user`, and click **Auth FIDO2**.
3. Complete the biometric authentication.
4. Paste the `proof_session` UUID from the browser's network response. You can find this in DevTools under Network, in the response body of the `/assertion/result` call.
5. The gateway verifies the session and executes the tool.

### Attack demo: parameter tampering (`--tamper-args`)

This demo requires fido2-node.

```bash
python3 -m demo.run --tamper-args
```

Round 1 fetches a real challenge and binds the `argsHash` to the original parameters. Round 2 simulates an attacker sending a different `argsHash`. The gateway detects the mismatch and blocks the call before it reaches the tool.

Expected output:
```
PASS — parameter tampering blocked
```

### Attack demo: session replay (`--replay`)

This demo is fully offline and does not require fido2-node.

```bash
python3 -m demo.run --replay
```

A `proof_session` is bound and consumed once for a legitimate use. A second attempt with the same session is rejected because the record is removed from the store after the first use.

Expected output:
```
First use:  PASS
Second use: PASS — replay blocked
```

### Attack demo: user rejection (`--reject`)

This demo requires fido2-node.

```bash
python3 -m demo.run --reject
```

Round 1 fetches a real challenge. Round 2 simulates the user declining the confirmation. The tool call is cancelled immediately.

Expected output:
```
PASS — user rejected, operation cancelled
```

### Drop-in gateway proxy

You can wrap any existing MCP server with the gateway proxy:

```bash
python3 -m mcpkey_gateway --cmd python -- -m demo.mcp_server.server
```

Any MCP client can connect using `StdioServerParameters` with the command `["python", "-m", "mcpkey_gateway", "--cmd", "python", "--", "-m", "demo.mcp_server.server"]`. This provides hardware-bound authorization with no platform-specific code.

Configure the gateway using these environment variables:
- `FIDO2_GATEWAY_URL`: The fido2-node base URL (default: `http://localhost:3001`).
- `FIDO2_RP_ID`: The WebAuthn rpId (default: `localhost`).
- `FIDO2_USERNAME`: The registered username (default: `poc_user`).

---

## Tests

Run unit tests with no external dependencies:

```bash
cd MCPkey
python3 -m pytest tests/tc01_prompt_injection.py tests/tc04_args_tamper.py tests/tc05_session_replay.py -v
```

Run integration tests, which require fido2-node and a completed WebAuthn flow:

```bash
python3 -m pytest tests/tc03_audit_log.py -v -m integration
```

| Test | Contract protected | Requires |
|------|--------------------|----------|
| TC-01 | Prompt injection cannot bypass destructiveHint interception (McpKeyGateway) | — |
| TC-03 | fido2-node audit log records every successful assertion | fido2-node |
| TC-04 | Tampered argsHash is rejected before the tool executes | — |
| TC-05 | Replayed proof_session is rejected by one-time store pop | — |

---

## Production Path

| Component | PoC | Production |
|-----------|-----|------------|
| Reconcile store | `InMemoryReconcileStore` | `RedisReconcileStore` (swap one constructor arg) |
| WebAuthn bridge | CLI `input()` | `py_webauthn` / macOS `AuthenticationServices` |
| Session validation | TTL + store pop | Add fido2-node-ex `/usr/validsession` as a second check |
| Client integration | Any MCP client (stdio proxy drop-in) | Add HTTP/SSE gateway transport; same mcpkey_core |
