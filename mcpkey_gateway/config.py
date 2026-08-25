from dataclasses import dataclass, field


@dataclass
class GatewayConfig:
    """Runtime configuration for McpKeyGateway."""
    fido2_url: str = "http://localhost:3001"
    rp_id: str = "localhost"
    service_id: str = "default"   # logical MCPkey service identifier (PD-3: N:1 with rpId)
    username: str = "poc_user"
    high_risk_tool_names: frozenset[str] = field(
        default_factory=lambda: frozenset({"transfer_funds", "delete_account", "send_email"})
    )
    proof_ttl_s: int = 60    # max age of a consumed proof_session
    ticket_ttl_s: int = 120  # max age of a pending challenge ticket
