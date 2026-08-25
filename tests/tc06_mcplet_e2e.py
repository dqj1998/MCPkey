"""
TC-06: MCPlet end-to-end dual-round FIDO2 authorization.

Tests the full MCPkey path-A verification flow as seen by an MCPlet:
  1. MCPlet intercepts MCP tool call
  2. GET /auth/challenge → receives challenge + argsHash
  3. Browser / authenticator creates FIDO2 assertion (mocked)
  4. POST /auth/verify-assertion → receives proof_session
  5. MCPlet passes proof_session to MCP server as authorization proof
  6. Additional: ACL_DENIED returned when credential not authorized for tool

All network calls are mocked; no live server required.
"""

import asyncio
import json
import unittest
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

# ── Minimal stubs to avoid heavy imports ──────────────────────────────────────

class MockResponse:
    def __init__(self, data: dict, status_code: int = 200):
        self._data = data
        self.status_code = status_code

    def json(self) -> dict:
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise ValueError(f"HTTP {self.status_code}")


def _mock_httpx_client(responses: dict):
    """Build a mock AsyncClient whose .post() returns configured responses."""
    client = AsyncMock()

    async def _post(url, json=None, timeout=None, **kwargs):
        path = url.split("localhost:3001", 1)[-1] if "localhost" in url else url
        data = responses.get(path, {"status": "failed", "errorMessage": "unknown"})
        return MockResponse(data)

    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=None)
    client.post = AsyncMock(side_effect=_post)
    return client


# ── Simulated MCPlet gateway ──────────────────────────────────────────────────

class MCPletGateway:
    """Minimal inline MCPlet that exercises the two-round FIDO2 protocol."""

    def __init__(self, base_url: str, service_id: str, rp_id: str):
        self._base = base_url
        self._service_id = service_id
        self._rp_id = rp_id

    async def get_challenge(self, tool_name: str, arguments: dict, http_client) -> dict:
        resp = await http_client.post(
            f"{self._base}/auth/challenge",
            json={"serviceId": self._service_id, "toolName": tool_name, "arguments": arguments},
            timeout=10,
        )
        data = resp.json()
        if data.get("status") != "ok":
            raise ValueError(data.get("errorMessage", "challenge failed"))
        return data

    async def verify_assertion(self, assertion: dict, args_hash: str, http_client) -> str:
        resp = await http_client.post(
            f"{self._base}/auth/verify-assertion",
            json={**assertion, "argsHash": args_hash},
            timeout=10,
        )
        data = resp.json()
        if data.get("status") != "ok":
            err = data.get("errorMessage", "verify failed")
            raise PermissionError(err)
        return data["proof_session"]

    async def authorize_tool(self, tool_name: str, arguments: dict, mock_assertion: dict, http_client) -> str:
        """Full two-round flow."""
        challenge_data = await self.get_challenge(tool_name, arguments, http_client)
        args_hash = challenge_data["argsHash"]
        return await self.verify_assertion(mock_assertion, args_hash, http_client)


# ── Mock assertion factory ────────────────────────────────────────────────────

MOCK_ASSERTION = {
    "id":   "Y2VkLWFsaWNl",
    "rawId": "Y2VkLWFsaWNl",
    "type": "public-key",
    "response": {
        "clientDataJSON":    "eyJ0eXBlIjoid2ViYXV0aG4uZ2V0IiwiY2hhbGxlbmdlIjoiYWJjIiwib3JpZ2luIjoiaHR0cHM6Ly9sb2NhbGhvc3QifQ",
        "authenticatorData": "SZYN5YgOjGh0NBcPZHZgW4_krrmihjLHmVzzuoMdl2MFAAAAAA",
        "signature":         "MEUCIQDmok_XaGLr",
        "userHandle":        None,
    },
}

CHALLENGE_OK = {
    "status": "ok",
    "challenge": "abc123challenge",
    "argsHash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "nonce": "550e8400-e29b-41d4-a716-446655440000",
    "rpId": "localhost",
    "timeout": 60000,
    "allowCredentials": [],
}

VERIFY_OK = {
    "status": "ok",
    "verified": True,
    "proof_session": "d4e8f2a1-7c3b-4f56-9e1d-0b8a2c5f7e89",
    "username": "alice",
    "serviceId": "svc-uuid",
    "toolName": "transfer_funds",
    "signCount": 6,
}


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestMCPletE2E(unittest.IsolatedAsyncioTestCase):

    def _make_gateway(self) -> MCPletGateway:
        return MCPletGateway("http://localhost:3001", "svc-uuid", "localhost")

    async def test_tc06a_happy_path_full_two_round_flow(self):
        """TC-06a: Full two-round flow returns proof_session."""
        responses = {
            "/auth/challenge": CHALLENGE_OK,
            "/auth/verify-assertion": VERIFY_OK,
        }
        gw = self._make_gateway()
        client = _mock_httpx_client(responses)
        proof_session = await gw.authorize_tool("transfer_funds", {"amount": 100, "recipient": "bob"}, MOCK_ASSERTION, client)
        self.assertEqual(proof_session, "d4e8f2a1-7c3b-4f56-9e1d-0b8a2c5f7e89")

    async def test_tc06b_acl_denied_raises_permission_error(self):
        """TC-06b: ACL_DENIED from verify-assertion raises PermissionError."""
        responses = {
            "/auth/challenge": CHALLENGE_OK,
            "/auth/verify-assertion": {
                "status": "failed",
                "errorMessage": "ACL_DENIED:Tool not authorized for this credential/service",
                "serviceId": "svc-uuid",
                "toolName": "transfer_funds",
            },
        }
        gw = self._make_gateway()
        client = _mock_httpx_client(responses)
        with self.assertRaises(PermissionError) as cm:
            await gw.authorize_tool("transfer_funds", {"amount": 100}, MOCK_ASSERTION, client)
        self.assertIn("ACL_DENIED", str(cm.exception))

    async def test_tc06c_unknown_service_raises_at_challenge(self):
        """TC-06c: Unknown serviceId causes failure at challenge step."""
        responses = {
            "/auth/challenge": {"status": "failed", "errorMessage": "MCPErr003:Unknown serviceId"},
        }
        gw = MCPletGateway("http://localhost:3001", "no-such-service", "localhost")
        client = _mock_httpx_client(responses)
        with self.assertRaises(ValueError) as cm:
            await gw.get_challenge("any_tool", {}, client)
        self.assertIn("MCPErr003", str(cm.exception))

    async def test_tc06d_args_hash_passed_to_verify(self):
        """TC-06d: argsHash from challenge is forwarded to verify-assertion."""
        received_payloads = []

        async def spy_post(url, json=None, timeout=None, **kwargs):
            received_payloads.append({"url": url, "json": json})
            path = url.split("localhost:3001", 1)[-1]
            if path == "/auth/challenge":
                return MockResponse(CHALLENGE_OK)
            return MockResponse(VERIFY_OK)

        gw = self._make_gateway()
        client = AsyncMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(side_effect=spy_post)

        await gw.authorize_tool("transfer_funds", {"amount": 50}, MOCK_ASSERTION, client)

        verify_payload = next(p for p in received_payloads if "/verify-assertion" in p["url"])
        self.assertEqual(
            verify_payload["json"]["argsHash"],
            CHALLENGE_OK["argsHash"],
            "argsHash from challenge must be forwarded to verify-assertion",
        )

    async def test_tc06e_replay_detected_raises_permission_error(self):
        """TC-06e: SvrErr108 (replay / clone) is surfaced as PermissionError."""
        responses = {
            "/auth/challenge": CHALLENGE_OK,
            "/auth/verify-assertion": {
                "status": "failed",
                "errorMessage": "SvrErr108:Replay attack or concurrent auth detected",
            },
        }
        gw = self._make_gateway()
        client = _mock_httpx_client(responses)
        with self.assertRaises(PermissionError) as cm:
            await gw.authorize_tool("any_tool", {}, MOCK_ASSERTION, client)
        self.assertIn("SvrErr108", str(cm.exception))

    async def test_tc06f_challenge_called_with_correct_service_and_tool(self):
        """TC-06f: /auth/challenge request body contains serviceId and toolName."""
        received = {}

        async def spy_post(url, json=None, timeout=None, **kwargs):
            path = url.split("localhost:3001", 1)[-1]
            if path == "/auth/challenge":
                received.update(json or {})
                return MockResponse(CHALLENGE_OK)
            return MockResponse(VERIFY_OK)

        gw = MCPletGateway("http://localhost:3001", "my-service-id", "localhost")
        client = AsyncMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(side_effect=spy_post)

        await gw.authorize_tool("delete_record", {"id": 99}, MOCK_ASSERTION, client)
        self.assertEqual(received["serviceId"], "my-service-id")
        self.assertEqual(received["toolName"], "delete_record")
        self.assertEqual(received["arguments"], {"id": 99})


if __name__ == "__main__":
    unittest.main(verbosity=2)
