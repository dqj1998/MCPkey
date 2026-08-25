"""
McpKeyGateway: transport-agnostic two-round FIDO2 intercept layer.

Reuses mcpkey_core.Fido2Gateway and mcpkey_core.ReconcileStore
without any ADK dependency.
"""
import time
from uuid import uuid4

from mcp.types import Tool

from mcpkey_core.gateway import ChallengeTicket, Fido2Gateway
from mcpkey_core.reconcile_store import ReconcileStore
from mcpkey_core.reconcile_store_memory import InMemoryReconcileStore
from .config import GatewayConfig

PROOF_ARG = "_mcpkey_proof"


class McpKeyGateway:
    """
    Wraps Fido2Gateway with the MCP two-round challenge protocol.

    Call intercept(tool, arguments) before forwarding a tool call to upstream:
      returns None  → safe to forward (no auth required, or Round 2 passed)
      returns dict  → return this JSON as the tool result (challenge or error)

    The caller must pop(PROOF_ARG) from arguments before forwarding to upstream;
    intercept() does this automatically.
    """

    def __init__(
        self,
        config: GatewayConfig,
        store: ReconcileStore | None = None,
    ) -> None:
        self._config = config
        self._fido2 = Fido2Gateway(
            base_url=config.fido2_url,
            rp_id=config.rp_id,
            service_id=config.service_id,
            username=config.username,
            store=store or InMemoryReconcileStore(),
        )
        self._pending: dict[str, ChallengeTicket] = {}

    # ── tool risk classification ──────────────────────────────────────────

    def _is_high_risk(self, tool: Tool) -> bool:
        if tool.name in self._config.high_risk_tool_names:
            return True
        ann = getattr(tool, "annotations", None)
        return bool(ann and getattr(ann, "destructiveHint", False))

    # ── ticket lifecycle ──────────────────────────────────────────────────

    def _evict_expired(self) -> None:
        cutoff = time.time() - self._config.ticket_ttl_s
        for k in [k for k, v in self._pending.items() if v.issued_at < cutoff]:
            self._pending.pop(k, None)

    # ── public entry point ────────────────────────────────────────────────

    async def intercept(
        self,
        tool: Tool,
        arguments: dict,
    ) -> dict | None:
        """
        Main intercept hook.  Arguments are mutated in-place:
        _mcpkey_proof is popped before Round 2 forwarding.
        """
        if not self._is_high_risk(tool):
            return None

        proof = arguments.pop(PROOF_ARG, None)
        return await (self._round2(proof, arguments) if proof else self._round1(tool.name, arguments))

    # ── Round 1: issue FIDO2 challenge ────────────────────────────────────

    async def _round1(self, tool_name: str, args: dict) -> dict:
        self._evict_expired()
        request_key = str(uuid4())
        ticket = await self._fido2.get_challenge(tool_name, args, request_key=request_key)
        self._pending[request_key] = ticket
        return {
            "mcpkey_status": "challenge_required",
            "requestKey": request_key,
            "challenge": ticket.challenge,
            "rpId": ticket.rp_id,
            "allowCredentials": ticket.allow_credentials,
            "argsHash": ticket.args_hash,
            "hint": (
                f"Operation '{tool_name}' requires hardware verification. "
                f"Open {self._config.fido2_url}/fido2.html, complete the biometric "
                f"authentication, then retry the tool call with the original arguments "
                f"plus: _mcpkey_proof={{\"proof_session\":\"<UUID>\","
                f"\"requestKey\":\"{request_key}\","
                f"\"argsHash\":\"{ticket.args_hash}\"}}"
            ),
        }

    # ── Round 2: verify proof ─────────────────────────────────────────────

    async def _round2(self, proof: dict, args: dict) -> dict | None:
        request_key = proof.get("requestKey")
        proof_session = proof.get("proof_session")
        returned_hash = proof.get("argsHash")

        if not proof_session:
            return {"error": "Missing proof_session; verification failed."}

        ticket = self._pending.pop(request_key, None)
        if not ticket:
            return {"error": "Challenge ticket not found or expired."}
        if returned_hash != ticket.args_hash:
            return {"error": "Args hash mismatch; possible parameter tampering, request blocked."}

        await self._fido2.bind_proof_session(
            request_key=request_key,
            proof_session=proof_session,
            args_hash=ticket.args_hash,
            issued_at=ticket.issued_at,
        )
        valid = await self._fido2.verify_proof_session(
            request_key=request_key,
            max_age_s=self._config.proof_ttl_s,
        )
        if not valid:
            return {"error": "FIDO2 session verification failed."}

        return None  # verified — caller should forward to upstream
